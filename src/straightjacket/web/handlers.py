import asyncio
import copy
from collections.abc import Callable
from concurrent.futures import Future
from dataclasses import dataclass

from starlette.websockets import WebSocket, WebSocketDisconnect

from straightjacket.engine.ai.api_client import get_provider
from straightjacket.engine.ai.provider_base import AIProvider, AIUnavailableError
from straightjacket.engine.ai.recap import call_recap
from straightjacket.engine.ai.sentence_stream import SentenceStream
from straightjacket.engine.config_loader import cfg
from straightjacket.engine.correction import process_correction
from straightjacket.engine.director import reset_stale_reflection_flags
from straightjacket.engine.engine_loader import eng
from straightjacket.engine.game import (
    BurnOffer,
    EndingQuestion,
    PlayedTurn,
    RerollOffer,
    generate_epilogue,
    prepare_succession,
    process_turn,
    run_deferred_director,
    start_new_chapter,
    start_new_game,
    start_succession_with_character,
    take_up,
)
from straightjacket.engine.logging_util import log
from straightjacket.engine.models import GameState, TurnSnapshot
from straightjacket.engine.persistence import (
    IncompatibleSaveError,
    delete_save,
    list_saves_with_info,
    load_game,
    save_game,
)
from straightjacket.engine.ruleset.assets import asset_id_of
from straightjacket.engine.ruleset.legacy import advance_asset, advance_cost, may_raise_a_stat, raise_stat
from straightjacket.engine.serialization import serialize
from straightjacket.engine.user_management import InvalidNameError, create_user, delete_user, list_users
from straightjacket.i18n import t
from straightjacket.web.messages import (
    AdvanceMessage,
    AnswerMessage,
    CreationMessage,
    EmptyMessage,
    NameMessage,
    TextMessage,
)
from straightjacket.web.serializers import (
    build_creation_options,
    build_narrative_status,
    build_succession_summary,
    build_threats_status,
    build_tracks_status,
    highlight_dialog,
    question_message,
)
from straightjacket.web.session import Session, StandingQuestion


async def _send(ws: WebSocket, msg: dict[str, object]) -> None:
    try:
        await ws.send_json(msg)
    except (WebSocketDisconnect, RuntimeError, OSError) as e:
        log(f"[Web] _send on dead ws ({msg['type']}): {e}", level="debug")


async def _required(ws: WebSocket, value: str, error_key: str) -> str | None:
    if stripped := value.strip():
        return stripped
    await _send(ws, {"type": "error", "text": t(error_key)})
    return None


def _player_selected_message(session: Session) -> dict[str, object]:
    if session.game is None:
        return {
            "type": "player_selected",
            "name": session.player,
            "has_game": False,
            "creation_options": serialize(build_creation_options()),
        }
    messages = [m.to_dict() for m in session.chat_messages]
    return {"type": "player_selected", "name": session.player, "has_game": True, "messages": messages}


async def send_player_selected(session: Session, ws: WebSocket) -> None:
    await _send(ws, _player_selected_message(session))
    await _send_what_stands(session, ws)


async def _send_what_stands(session: Session, ws: WebSocket) -> None:
    if session.standing is not None:
        await _put_question(session, ws, session.standing)
    elif session.game is not None and session.game.campaign.pending_succession:
        await _send_game_over(ws, session.game)


async def _autosave(session: Session, game: GameState) -> None:
    await asyncio.to_thread(
        save_game, game, session.player, list(session.chat_messages), eng().persistence.default_save_name
    )


def _narration_stream(ws: WebSocket, game: GameState) -> tuple[SentenceStream, list[Future[None]]]:
    loop = asyncio.get_running_loop()
    pending: list[Future[None]] = []

    def on_sentence(text: str) -> None:
        msg = {
            "type": "narration_sentence",
            "text": text,
            "scene": game.narrative.scene_count,
            "location": game.world.current_location,
        }
        pending.append(asyncio.run_coroutine_threadsafe(_send(ws, msg), loop))

    return SentenceStream(on_sentence), pending


async def handle_list_players(_session: Session, ws: WebSocket, _msg: EmptyMessage) -> None:
    players = [u["name"] for u in list_users()]
    await _send(ws, {"type": "players_list", "players": players})


async def handle_create_player(session: Session, ws: WebSocket, msg: NameMessage) -> None:
    name = await _required(ws, msg.name, "error.empty_player_name")
    if name is None:
        return
    try:
        create_user(name)
    except InvalidNameError as e:
        log(f"[User] {e}", level="warning")
        await _send(ws, {"type": "error", "text": t("error.invalid_name")})
        return
    await handle_select_player(session, ws, NameMessage(name=name))


async def handle_select_player(session: Session, ws: WebSocket, msg: NameMessage) -> None:
    name = await _required(ws, msg.name, "error.no_player_name")
    if name is None:
        return

    try:
        game, messages = await asyncio.to_thread(load_game, name, eng().persistence.default_save_name)
    except IncompatibleSaveError as e:
        log(f"[Load] {e}", level="warning")
        await _send(ws, {"type": "error", "text": t("actions.save_incompatible")})
        game, messages = None, []
    session.player = name
    if game is None:
        session.clear_game()
    else:
        session.take_game(game, messages)
    await send_player_selected(session, ws)


async def handle_delete_player(session: Session, ws: WebSocket, msg: NameMessage) -> None:
    name = await _required(ws, msg.name, "error.no_player_name")
    if name is None:
        return
    delete_user(name)
    if session.player == name:
        session.player = ""
        session.clear_game()
    await handle_list_players(session, ws, EmptyMessage())


def _error_text(e: Exception) -> str:
    return t("error.ai_unavailable") if isinstance(e, AIUnavailableError) else t("error.unexpected")


async def _report_failure(ws: WebSocket, what: str, e: Exception) -> None:
    log(f"[Web] {what} not applied: {type(e).__name__}: {e}", level="error")
    await _send(ws, {"type": "error", "text": f"{_error_text(e)} {t('error.nothing_changed')}"})


async def handle_start_game(session: Session, ws: WebSocket, msg: CreationMessage) -> None:
    if session.processing:
        await _send(ws, {"type": "error", "text": t("game.still_processing")})
        return
    session.processing = True
    try:
        await _send(ws, {"type": "status", "text": t("creation.world_awakens")})
        try:
            game, narration = await asyncio.to_thread(start_new_game, get_provider(), msg.creation_data)
        except Exception as e:
            await _report_failure(ws, "start_game", e)
            return

        session.begin_game(game, narration)
        await _autosave(session, game)
        await _send(
            ws,
            {
                "type": "narration",
                "text": highlight_dialog(narration),
                "scene": game.narrative.scene_count,
                "location": game.world.current_location,
            },
        )
    finally:
        session.processing = False


def _restore_after_failed_turn(
    game: GameState, snapshot: TurnSnapshot, last_turn_snapshot: TurnSnapshot | None
) -> None:
    game.restore(snapshot)
    game.last_turn_snapshot = last_turn_snapshot


async def _put_question(session: Session, ws: WebSocket, standing: StandingQuestion) -> None:
    session.standing = standing
    await _send(ws, question_message(standing.question))


async def _send_game_over(ws: WebSocket, game: GameState) -> None:
    await _send(ws, {"type": "game_over", "succession": serialize(build_succession_summary(game))})


async def _announce_turn_end(ws: WebSocket, game: GameState) -> None:
    if game.game_over:
        await _send_game_over(ws, game)
    elif (
        game.narrative.story_blueprint
        and game.narrative.story_blueprint.story_complete
        and not game.campaign.epilogue_dismissed
    ):
        await _send(ws, {"type": "story_complete"})


async def _settle_turn_end(
    session: Session, ws: WebSocket, game: GameState, question: BurnOffer | RerollOffer | None
) -> None:
    if game.game_over:
        await asyncio.to_thread(prepare_succession, game)
    snapshot = game.last_turn_snapshot
    if snapshot is not None and game.stat_raises > snapshot.stat_raises and may_raise_a_stat(game):
        await _send(ws, {"type": "status", "text": t("advance.stat_earned")})
    if question is None:
        await _announce_turn_end(ws, game)
    else:
        await _put_question(session, ws, StandingQuestion(question=question, new_words=None, correction=None))


@dataclass(frozen=True)
class _Telling:
    what: str
    status: str
    new_words: str | None
    correction: str | None
    play: Callable[[AIProvider, SentenceStream | None], PlayedTurn | EndingQuestion]


async def _tell_turn(session: Session, ws: WebSocket, game: GameState, telling: _Telling) -> None:
    session.processing = True
    standing, session.standing = session.standing, None
    try:
        if telling.new_words is not None:
            session.append_chat("user", telling.new_words)
        await _send(ws, {"type": "status", "text": t(telling.status)})
        provider = get_provider()
        streams = cfg().server.stream_narration and telling.new_words is not None
        stream, pending_sentences = _narration_stream(ws, game) if streams else (None, [])
        before, last_before = game.snapshot(), copy.deepcopy(game.last_turn_snapshot)
        try:
            result = await asyncio.to_thread(telling.play, provider, stream)
        except Exception as e:
            _restore_after_failed_turn(game, before, last_before)
            if telling.new_words is not None:
                session.pop_last_user_message()
            await _report_failure(ws, telling.what, e)
            if standing is not None:
                await _put_question(session, ws, standing)
            return
        if isinstance(result, EndingQuestion):
            if telling.new_words is not None:
                session.pop_last_user_message()
            waiting = StandingQuestion(question=result, new_words=telling.new_words, correction=telling.correction)
            await _put_question(session, ws, waiting)
            await _autosave(session, game)
            await _send(ws, {"type": "turn_complete"})
            return
        for sent in pending_sentences:
            await asyncio.wrap_future(sent)
        stream_complete = stream is not None and stream.complete
        await _show_narration(session, ws, game, telling, narration=result.narration, stream_complete=stream_complete)
        await _settle_turn_end(session, ws, game, result.question)
        await _autosave(session, game)

        if result.director_call:
            await asyncio.to_thread(run_deferred_director, provider, game, result.director_call)
            await _autosave(session, game)
        elif any(n.needs_reflection for n in game.npcs):
            reset_stale_reflection_flags(game)

        await _send(ws, {"type": "turn_complete"})
    finally:
        session.processing = False


async def _show_narration(
    session: Session, ws: WebSocket, game: GameState, telling: _Telling, *, narration: str, stream_complete: bool
) -> None:
    if telling.new_words is None:
        await _send(ws, {"type": "replace_narration", "text": highlight_dialog(narration)})
        if telling.correction is None:
            session.replace_last_assistant(narration)
        else:
            session.append_chat("user", telling.correction)
            session.append_chat("assistant", narration)
        return
    session.append_chat("assistant", narration)
    scene = {"scene": game.narrative.scene_count, "location": game.world.current_location}
    await _send(ws, {"type": "scene_marker", **scene})
    await _send(
        ws,
        {
            "type": "narration",
            "text": highlight_dialog(narration),
            **scene,
            "stream_complete": stream_complete,
        },
    )


async def handle_player_input(session: Session, ws: WebSocket, msg: TextMessage) -> None:
    if session.processing:
        await _send(ws, {"type": "error", "text": t("game.still_processing")})
        return
    game = session.game
    if not game:
        await _send(ws, {"type": "error", "text": t("error.no_active_game")})
        return
    if game.game_over:
        await _send_what_stands(session, ws)
        return
    text = msg.text.strip()
    if not text:
        return

    session.standing = None
    telling = _Telling(
        what="turn",
        status="game.processing",
        new_words=text,
        correction=None,
        play=lambda provider, stream: process_turn(provider, game, text, stream),
    )
    await _tell_turn(session, ws, game, telling)


async def handle_correction(session: Session, ws: WebSocket, msg: TextMessage) -> None:
    if session.processing:
        await _send(ws, {"type": "error", "text": t("game.still_processing")})
        return
    game = session.game
    if not game:
        return
    text = msg.text.strip()
    if not text:
        return
    if game.game_over:
        await _send_what_stands(session, ws)
        return
    if game.last_turn_snapshot is None:
        await _send(ws, {"type": "error", "text": t("correction.no_snapshot")})
        return

    telling = _Telling(
        what="correction",
        status="game.processing",
        new_words=None,
        correction=f"## {text}",
        play=lambda provider, _stream: process_correction(provider, game, text),
    )
    await _tell_turn(session, ws, game, telling)


async def handle_answer(session: Session, ws: WebSocket, msg: AnswerMessage) -> None:
    game, standing = session.game, session.standing
    if not game or standing is None:
        return
    if session.processing:
        await _send(ws, {"type": "error", "text": t("game.still_processing")})
        await _put_question(session, ws, standing)
        return
    if not msg.accept:
        session.standing = None
        await _announce_turn_end(ws, game)
        await _send(ws, {"type": "turn_complete"})
        return

    question = standing.question
    telling = _Telling(
        what="answer",
        status="game.processing" if isinstance(question, EndingQuestion) else "momentum.gathering",
        new_words=standing.new_words,
        correction=standing.correction,
        play=lambda provider, stream: take_up(provider, game, question, stream),
    )
    await _tell_turn(session, ws, game, telling)


async def handle_list_saves(session: Session, ws: WebSocket, _msg: EmptyMessage) -> None:
    if not session.player:
        return
    saves = [info.to_dict() for info in list_saves_with_info(session.player)]
    await _send(ws, {"type": "saves_list", "saves": saves, "default_save": eng().persistence.default_save_name})


async def handle_save(session: Session, ws: WebSocket, msg: NameMessage) -> None:
    if not session.game or not session.player:
        return

    name = await _required(ws, msg.name, "error.invalid_name")
    if name is None:
        return
    try:
        await asyncio.to_thread(save_game, session.game, session.player, list(session.chat_messages), name)
    except InvalidNameError as e:
        log(f"[Save] {e}", level="warning")
        await _send(ws, {"type": "error", "text": t("error.invalid_name")})
        return
    await _send(ws, {"type": "status", "text": t("actions.saved")})


async def handle_load(session: Session, ws: WebSocket, msg: NameMessage) -> None:
    if not session.player:
        return

    name = msg.name.strip() or eng().persistence.default_save_name
    try:
        game, messages = await asyncio.to_thread(load_game, session.player, name)
    except IncompatibleSaveError as e:
        log(f"[Load] {e}", level="warning")
        await _send(ws, {"type": "error", "text": t("actions.save_incompatible")})
        return
    if game is None:
        await _send(ws, {"type": "error", "text": t("actions.load_failed")})
        return
    session.take_game(game, messages)
    await send_player_selected(session, ws)


async def handle_delete_save(session: Session, ws: WebSocket, msg: NameMessage) -> None:
    if not session.player:
        return
    name = await _required(ws, msg.name, "error.no_player_name")
    if name is None:
        return
    delete_save(session.player, name)
    await handle_list_saves(session, ws, EmptyMessage())


async def handle_recap(session: Session, ws: WebSocket, _msg: EmptyMessage) -> None:
    if not session.game or session.processing:
        return
    session.processing = True
    try:
        await _send(ws, {"type": "status", "text": t("actions.recap_loading")})
        recap_text = await asyncio.to_thread(call_recap, get_provider(), session.game)
        await _send(ws, {"type": "recap", "text": recap_text})
    finally:
        session.processing = False


async def handle_status_query(session: Session, ws: WebSocket, _msg: EmptyMessage) -> None:
    if not session.game:
        await _send(ws, {"type": "status", "text": t("status.no_game")})
        return
    text = build_narrative_status(session.game)
    await _send(ws, {"type": "status", "text": text})


async def handle_tracks_query(session: Session, ws: WebSocket, _msg: EmptyMessage) -> None:
    if not session.game:
        await _send(ws, {"type": "status", "text": t("status.no_game")})
        return
    text = build_tracks_status(session.game)
    await _send(ws, {"type": "status", "text": text})


async def handle_threats_query(session: Session, ws: WebSocket, _msg: EmptyMessage) -> None:
    if not session.game:
        await _send(ws, {"type": "status", "text": t("status.no_game")})
        return
    text = build_threats_status(session.game)
    await _send(ws, {"type": "status", "text": text})


async def handle_advance_asset(session: Session, ws: WebSocket, msg: AdvanceMessage) -> None:
    if not session.game:
        await _send(ws, {"type": "status", "text": t("status.no_game")})
        return

    kind = await _required(ws, msg.kind, "advance.usage")
    if kind is None:
        return
    name = await _required(ws, msg.name, "advance.usage")
    if name is None:
        return
    if kind not in {"upgrade", "new", "stat"}:
        await _send(ws, {"type": "status", "text": t("advance.usage")})
        return
    if kind == "stat":
        refusal = raise_stat(session.game, name.lower())
    else:
        refusal = advance_asset(session.game, asset_id_of(session.game, name), kind)
    if refusal is not None:
        await _send(
            ws, {"type": "status", "text": t(f"advance.{refusal}", name=name, stats=", ".join(session.game.stats))}
        )
        return

    await _autosave(session, session.game)
    if kind == "stat":
        await _send(
            ws, {"type": "status", "text": t("advance.raised", name=name, value=session.game.stats[name.lower()])}
        )
        return
    msg_key = "advance.upgraded" if kind == "upgrade" else "advance.acquired"
    await _send(ws, {"type": "status", "text": t(msg_key, name=name, cost=advance_cost(kind))})


async def handle_generate_epilogue(session: Session, ws: WebSocket, _msg: EmptyMessage) -> None:
    if not session.game or session.processing:
        return
    session.processing = True
    try:
        await _send(ws, {"type": "status", "text": t("epilogue.generating")})
        try:
            epilogue = await asyncio.to_thread(generate_epilogue, get_provider(), session.game)
        except Exception as e:
            await _report_failure(ws, "epilogue", e)
            return
        session.append_chat("assistant", epilogue, epilogue=True)
        await _autosave(session, session.game)
        await _send(ws, {"type": "epilogue", "text": highlight_dialog(epilogue)})
    finally:
        session.processing = False


async def handle_dismiss_epilogue(session: Session, _ws: WebSocket, _msg: EmptyMessage) -> None:
    if not session.game:
        return
    session.game.campaign.epilogue_dismissed = True
    await _autosave(session, session.game)


async def handle_new_chapter(session: Session, ws: WebSocket, _msg: EmptyMessage) -> None:
    if not session.game or session.processing:
        return
    session.processing = True
    try:
        await _send(
            ws, {"type": "status", "text": t("epilogue.chapter_msg", n=session.game.campaign.chapter_number + 1)}
        )
        game = copy.deepcopy(session.game)
        try:
            narration = await asyncio.to_thread(start_new_chapter, get_provider(), game)
        except Exception as e:
            await _report_failure(ws, "new chapter", e)
            return
        session.begin_game(game, narration)
        await _autosave(session, game)
        await _send(
            ws,
            {
                "type": "chapter_started",
                "chapter": game.campaign.chapter_number,
                "narration": highlight_dialog(narration),
            },
        )
    finally:
        session.processing = False


async def handle_retire(session: Session, ws: WebSocket, _msg: EmptyMessage) -> None:
    if not session.game or session.processing:
        return
    session.processing = True
    try:
        game = session.game
        if game.campaign.pending_succession:
            await _send(ws, {"type": "error", "text": t("succession.error_already_pending")})
            return
        session.standing = None
        game.end_reason = "retire"
        await asyncio.to_thread(prepare_succession, game)
        await _autosave(session, game)
        await _send_game_over(ws, game)
    finally:
        session.processing = False


async def handle_start_succession(session: Session, ws: WebSocket, msg: CreationMessage) -> None:
    if not session.game or session.processing:
        return
    if not session.game.campaign.pending_succession:
        await _send(ws, {"type": "error", "text": t("succession.error_no_pending")})
        return

    session.processing = True
    try:
        await _send(ws, {"type": "status", "text": t("succession.starting")})
        game = copy.deepcopy(session.game)
        try:
            narration = await asyncio.to_thread(
                start_succession_with_character, get_provider(), game, msg.creation_data
            )
        except Exception as e:
            await _report_failure(ws, "succession", e)
            return
        session.begin_game(game, narration)
        await _autosave(session, game)
        await _send(
            ws,
            {
                "type": "succession_started",
                "chapter": game.campaign.chapter_number,
                "narration": highlight_dialog(narration),
            },
        )
    finally:
        session.processing = False


async def handle_request_succession_creation(session: Session, ws: WebSocket, _msg: EmptyMessage) -> None:
    if not session.game:
        await _send(ws, {"type": "error", "text": t("error.no_active_game")})
        return
    if not session.game.campaign.pending_succession:
        await _send(ws, {"type": "error", "text": t("succession.error_no_pending")})
        return
    await _send(
        ws,
        {
            "type": "succession_creation_options",
            "creation_options": serialize(build_creation_options()),
            "current_setting_id": session.game.setting_id,
        },
    )


async def handle_debug_state(session: Session, ws: WebSocket, _msg: EmptyMessage) -> None:
    if not session.game:
        await _send(ws, {"type": "debug_state", "data": None})
        return
    await _send(ws, {"type": "debug_state", "data": session.game.to_dict()})
