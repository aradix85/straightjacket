from __future__ import annotations

import asyncio
import html
import json
import logging
import random as _random
import re
import time
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, Protocol
from unittest import mock

import uvicorn
import websockets

from straightjacket.engine.ai.api_client import get_provider
from straightjacket.engine.config_loader import VERSION
from straightjacket.engine.game import check_startup
from straightjacket.engine.models import GameState
from straightjacket.engine.persistence import ChatMessage
from straightjacket.engine.serialization import read_key, read_optional_key, serialize, shaped
from straightjacket.web import handlers
from straightjacket.web.server import app
from tests.elvira.elvira_bot.ai_helpers import (
    ask_bot,
    build_turn_context,
    configure_bot,
    get_persona,
)
from tests.elvira.elvira_bot.console import say
from tests.elvira.elvira_bot.coverage import Coverage
from tests.elvira.elvira_bot.creation import roll_character
from tests.elvira.elvira_bot.display import print_narration, print_state, print_summary
from tests.elvira.elvira_bot.models import ChapterRecord, CorrectionTest, TurnRecord
from tests.elvira.elvira_bot.recorder import record_turn
from tests.elvira.elvira_bot.runner import (
    SEPARATOR,
    SESSION_ENDINGS,
    RunState,
    _EventCapture,
    _norm,
    burn_stats,
    check_turn,
    decide_burn,
    is_correction_turn,
    new_session_log,
    session_settings,
    story_complete,
    write_logs,
)
from tests.elvira.elvira_bot.tokens import TokenMeter, aggregate_token_stats

if TYPE_CHECKING:
    from tests.elvira.elvira_bot.config import ElviraConfig
    from tests.elvira.elvira_bot.models import SessionLog
    from tests.elvira.elvira_bot.runner import SessionSettings


class Socket(Protocol):
    async def send(self, message: str) -> None: ...

    async def recv(self) -> str | bytes: ...

    async def close(self) -> None: ...


@dataclass(frozen=True)
class _BurnOffer:
    current: str
    upgrade: str
    cost: int


@dataclass
class _TurnMessages:
    narration: str | None
    stream_complete: bool | None
    replace_narration: str | None
    burn_offer: _BurnOffer | None
    error: str | None
    epilogue: str | None
    chapter_narration: str | None
    sentences: list[tuple[float, str]]


class WsClient:
    def __init__(self, socket: Socket) -> None:
        self.ws = socket
        self._buffer: list[dict[str, object]] = []

    async def close(self) -> None:
        await self.ws.close()

    async def send(self, msg: dict[str, object]) -> None:
        await self.ws.send(json.dumps(msg))

    async def _read(self) -> dict[str, object]:
        return shaped(json.loads(await self.ws.recv()), dict, "server message: expected a JSON object")

    async def recv(self) -> dict[str, object]:
        if self._buffer:
            return self._buffer.pop(0)
        return await self._read()

    async def recv_until(self, msg_type: str) -> dict[str, object]:
        for i, buffered in enumerate(self._buffer):
            if buffered["type"] == msg_type:
                return self._buffer.pop(i)
        while True:
            msg = await self._read()
            if msg["type"] == msg_type:
                return msg
            self._buffer.append(msg)

    async def drain(self, quiet: float) -> None:
        self._buffer.clear()
        try:
            while True:
                async with asyncio.timeout(quiet):
                    await self.ws.recv()
        except TimeoutError:
            pass

    async def collect_turn(self, until: str) -> _TurnMessages:
        turn = _TurnMessages(
            narration=None,
            stream_complete=None,
            replace_narration=None,
            burn_offer=None,
            error=None,
            epilogue=None,
            chapter_narration=None,
            sentences=[],
        )
        started = time.monotonic()
        deadline = asyncio.get_running_loop().time() + _TURN_SECONDS
        while True:
            try:
                async with asyncio.timeout_at(deadline):
                    msg = await self.recv()
            except TimeoutError:
                break
            msg_type = msg["type"]
            if msg_type == "error":
                turn.error = read_key(msg, "text", str, "error")
                break
            _file_message(turn, msg, started)
            if msg_type == until:
                break
        return turn

    async def get_debug_state(self) -> GameState | None:
        await self.send({"type": "debug_state"})
        async with asyncio.timeout(10):
            msg = await self.recv_until("debug_state")
        data = msg["data"]
        if data is None:
            return None
        return GameState.from_dict(data)


_TURN_SECONDS = 180
_BACKGROUND_TASKS: set[asyncio.Task[None]] = set()


def _file_message(turn: _TurnMessages, msg: dict[str, object], started: float) -> None:
    where = f"server message {msg['type']}"
    match msg["type"]:
        case "narration_sentence":
            turn.sentences.append((time.monotonic() - started, read_key(msg, "text", str, where)))
        case "narration":
            turn.narration = read_key(msg, "text", str, where)
            turn.stream_complete = read_optional_key(msg, "stream_complete", bool, where)
        case "replace_narration":
            turn.replace_narration = read_key(msg, "text", str, where)
        case "burn_offer":
            turn.burn_offer = _BurnOffer(
                current=read_key(msg, "current", str, where),
                upgrade=read_key(msg, "upgrade", str, where),
                cost=read_key(msg, "cost", int, where),
            )
        case "epilogue":
            turn.epilogue = read_key(msg, "text", str, where)
        case "chapter_started":
            turn.chapter_narration = read_key(msg, "narration", str, where)
        case _:
            pass


@dataclass
class _WsRun(RunState):
    client: WsClient


async def _start_server(port: int) -> uvicorn.Server:
    config = uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning")
    server = uvicorn.Server(config)
    serve_task = asyncio.create_task(server.serve())
    _BACKGROUND_TASKS.add(serve_task)
    serve_task.add_done_callback(_BACKGROUND_TASKS.discard)

    for _ in range(100):
        await asyncio.sleep(0.05)
        if server.started:
            return server
        if serve_task.done():
            msg = f"Server on port {port} stopped during startup: {serve_task.exception()}"
            raise RuntimeError(msg)
    msg = f"Server failed to start on port {port} within 5s"
    raise RuntimeError(msg)


async def run_ws_session(
    bot_cfg: ElviraConfig, *, auto_override: bool, turns_override: int | None, port: int
) -> SessionLog:
    without_scenario = replace(bot_cfg, session=replace(bot_cfg.session, scenario=""))
    settings = session_settings(without_scenario, auto_override=auto_override, turns_override=turns_override)

    check_startup()
    configure_bot(bot_cfg.ai)
    provider = TokenMeter(get_provider())
    mock.patch.object(handlers, "get_provider", return_value=provider).start()
    persona = get_persona(settings.style)

    url = f"ws://127.0.0.1:{port}/ws"

    slog = new_session_log(bot_cfg, settings)
    events = _EventCapture(bot_cfg.logging.event_prefixes)
    logging.getLogger("rpg_engine").addHandler(events)

    say(f"\n{SEPARATOR}")
    say(f"  Straightjacket — Elvira WebSocket Bot — {settings.style.upper()} mode")
    auto = "YES" if settings.auto_mode else "NO"
    say(f"  Auto: {auto} | Turns/ch: {settings.max_turns} | Chapters: {settings.max_chapters}")
    say(f"  Engine: v{VERSION} | Server: {url}")
    say(SEPARATOR)

    server = await _start_server(port)
    say(f"[SETUP] Server started on port {port}")
    client = await _connect(url)
    game, narration = await _open_game(client, settings)
    run = _WsRun(
        settings=settings,
        client=client,
        provider=provider,
        persona=persona,
        slog=slog,
        coverage=Coverage(),
        events=events,
        game=game,
        narration=narration,
        total_turns=0,
        prev_npcs=None,
    )
    await _play_chapters(run)
    await _finish(run)

    await client.close()
    server.should_exit = True
    await asyncio.sleep(0.5)
    return slog


async def _connect(url: str) -> WsClient:
    try:
        client = WsClient(await websockets.connect(url))
    except OSError as e:
        say(f"[ERROR] Cannot connect to {url}: {e}")
        raise SystemExit(1) from e
    await client.drain(quiet=3)
    return client


async def _open_game(client: WsClient, settings: SessionSettings) -> tuple[GameState, str]:
    msg = await _select_player(client, settings)
    if not read_key(msg, "has_game", bool, "player_selected"):
        narration = await _start_game(client, settings)
    else:
        chat = [ChatMessage.from_dict(m) for m in read_key(msg, "messages", list, "player_selected")]
        narration = next((m.content for m in reversed(chat) if m.role == "assistant"), "")
        say("[SETUP] Loaded game, fetching state via debug endpoint")
    game = await client.get_debug_state()
    if not game:
        say("[ERROR] Could not get game state")
        raise SystemExit(1)
    return game, narration


async def _select_player(client: WsClient, settings: SessionSettings) -> dict[str, object]:
    await client.send({"type": "create_player", "name": settings.username})
    async with asyncio.timeout(10):
        msg = await client.recv_until("player_selected")
    say(f"[SETUP] Player: {settings.username}, has_game: {msg['has_game']}")
    if not settings.clean_before or settings.game_cfg.load_existing:
        return msg
    if read_key(msg, "has_game", bool, "player_selected"):
        await client.send({"type": "delete_save", "name": "autosave"})
        await client.drain(quiet=2)
    await client.send({"type": "delete_save", "name": settings.save_out})
    await client.drain(quiet=2)
    await client.send({"type": "select_player", "name": settings.username})
    async with asyncio.timeout(10):
        msg = await client.recv_until("player_selected")
    say(f"[CLEAN] Deleted previous saves, has_game: {msg['has_game']}")
    return msg


async def _start_game(client: WsClient, settings: SessionSettings) -> str:
    creation = roll_character(settings.game_cfg.setting_id, settings.game_cfg)
    await client.send({"type": "start_game", "creation_data": serialize(creation)})
    turn_data = await client.collect_turn("narration")
    narration = turn_data.narration
    if narration is None:
        say(f"[ERROR] start_game: {'no narration' if turn_data.error is None else turn_data.error}")
        raise SystemExit(1)
    say("[SETUP] Game started")
    print_narration(narration, full=settings.print_full)
    return narration


async def _play_chapters(run: _WsRun) -> None:
    for chapter_idx in range(run.settings.max_chapters):
        ch_rec = await _play_chapter(run, chapter_idx)
        run.slog.chapters.append(ch_rec)
        if ch_rec.ended_reason in SESSION_ENDINGS or not story_complete(run.game):
            return
        if await _chapter_transition(run, chapter_idx):
            return


async def _play_chapter(run: _WsRun, chapter_idx: int) -> ChapterRecord:
    ch_rec = ChapterRecord(chapter=run.game.campaign.chapter_number)
    chapter_start = run.total_turns
    if chapter_idx > 0:
        say(f"\n{SEPARATOR}\n  CHAPTER {ch_rec.chapter}\n{SEPARATOR}")
    ch_rec.ended_reason = await _play_chapter_turns(run)
    ch_rec.turns_played = run.total_turns - chapter_start
    return ch_rec


async def _play_chapter_turns(run: _WsRun) -> str:
    for _ in range(run.settings.max_turns):
        rec = await _play_next_turn(run)
        if rec.stream_complete:
            run.coverage.hit("stream_complete")
            if not rec.stream_matches:
                run.slog.stream_issues.append(f"Turn {run.total_turns}: streamed text differs from the final narration")
        if run.total_turns == 1 and not rec.error:
            await _probe_queries(run.client, run.slog)
        if not await _fetch_state(run, rec):
            return "engine_error"
        await _keep_turn(run, rec)
        if run.game.game_over:
            return "game_over"
        if story_complete(run.game):
            return "story_complete"
    return "max_turns_reached"


async def _play_next_turn(run: _WsRun) -> TurnRecord:
    run.total_turns += 1
    turn = run.total_turns
    say(f"\n{SEPARATOR}\n  TURN {turn}/{run.settings.planned_turns}\n{SEPARATOR}")
    if is_correction_turn(turn, run.game):
        run.narration, rec = await _play_correction(run.client, run.game, turn, run.slog)
    else:
        run.narration, rec = await _play_turn(run, turn)
    return rec


async def _fetch_state(run: _WsRun, rec: TurnRecord) -> bool:
    if rec.error:
        run.slog.turns.append(rec)
        return False
    game = await run.client.get_debug_state()
    if not game:
        say("[ERROR] Lost game state")
        rec.error = "debug_state returned None"
        run.slog.turns.append(rec)
        return False
    run.game = game
    return True


async def _keep_turn(run: _WsRun, rec: TurnRecord) -> None:
    s, game, turn = run.settings, run.game, run.total_turns
    full_rec = replace(
        record_turn(game, turn, rec.action, run.narration, None),
        token_usage=run.provider.drain(),
        is_correction=rec.is_correction,
        burn_offered=rec.burn_offered,
        burn_taken=rec.burn_taken,
        burn_error=rec.burn_error,
        turn_secs=rec.turn_secs,
        stream_sentences=rec.stream_sentences,
        stream_first_sentence_secs=rec.stream_first_sentence_secs,
        stream_complete=rec.stream_complete,
        stream_matches=rec.stream_matches,
    )
    check_turn(game, run.narration, turn, run.prev_npcs, do_invariants=s.do_invariants, slog=run.slog, rec=full_rec)
    run.prev_npcs = list(full_rec.npcs)
    run.slog.turns.append(full_rec)
    print_state(game)
    if turn % s.save_every == 0:
        await run.client.send({"type": "save", "name": s.save_out})
        await run.client.drain(quiet=2)
        say(f"  [SAVE] Saved to '{s.save_out}'")


async def _finish(run: _WsRun) -> None:
    slog, coverage, s = run.slog, run.coverage, run.settings
    slog.total_turns = run.total_turns
    if slog.ended_reason == "unknown":
        slog.ended_reason = slog.chapters[-1].ended_reason if slog.chapters else "complete"
    burns = slog.burn_stats = burn_stats(slog)
    slog.token_summary = aggregate_token_stats(slog.turns)

    print_summary(slog, run.game)

    await run.client.send({"type": "save", "name": s.save_out})
    await run.client.drain(quiet=2)

    coverage.hit("burn_offered", burns.offered)
    coverage.hit("burn_taken", burns.taken)
    coverage.hit("correction", len(slog.correction_tests))
    logging.getLogger("rpg_engine").removeHandler(run.events)
    slog.engine_warnings = list(run.events.warnings)
    slog.coverage = coverage.summary()
    write_logs(slog, coverage, s)


async def _play_turn(run: _WsRun, turn: int) -> tuple[str, TurnRecord]:
    client, game, narration = run.client, run.game, run.narration
    context = build_turn_context(game, narration, turn)
    try:
        action = ask_bot(run.persona, context, max_tokens=500)
    except Exception as e:
        say(f"[ERROR] Bot decision failed: {e}")
        return narration, TurnRecord(turn=turn, error=str(e))

    say(f"\n  [PLAYER] {action}")
    started = time.monotonic()
    await client.send({"type": "player_input", "text": action})
    td = await client.collect_turn("turn_complete")

    new_narration = td.narration
    if new_narration is None:
        failure = "the turn ended without narration" if td.error is None else td.error
        say(f"  [ERROR] {failure}")
        return narration, TurnRecord(turn=turn, action=action, error=failure)
    print_narration(new_narration, full=run.settings.print_full)

    rec = TurnRecord(turn=turn, chapter=game.campaign.chapter_number, action=action)
    rec.turn_secs = round(time.monotonic() - started, 1)
    sentences = td.sentences
    rec.stream_sentences = len(sentences)
    rec.stream_first_sentence_secs = round(sentences[0][0], 1) if sentences else None
    rec.stream_complete = td.stream_complete
    rec.stream_matches = _norm(" ".join(text for _, text in sentences)) == _norm(_plain(new_narration))

    if td.burn_offer:
        await _handle_burn(run, td.burn_offer, rec)

    return new_narration, rec


async def _play_correction(client: WsClient, game: GameState, turn: int, slog: SessionLog) -> tuple[str, TurnRecord]:
    corrections = [
        "I didn't mean to do that — I wanted to just observe, not act",
        "That's not what I said — I was asking a question, not making a statement",
        "I wanted to talk to them, not confront them",
        "I was being cautious, not aggressive",
    ]
    text = _random.choice(corrections)
    say(f"  [CORRECTION TEST] ## {text}")

    await client.send({"type": "correction", "text": text})
    td = await client.collect_turn("turn_complete")

    rec = TurnRecord(turn=turn, chapter=game.campaign.chapter_number, action=f"## {text}", is_correction=True)

    narration = td.replace_narration
    if narration is None:
        failure = "the correction ended without narration" if td.error is None else td.error
        rec.error = f"correction: {failure}"
        say(f"  [CORRECTION] Failed: {failure}")
        slog.correction_tests.append(
            CorrectionTest(turn=turn, correction=text, success=False, error=failure, violations=[], quality_issues=[])
        )
        return "", rec

    print_narration(narration, full=False)
    slog.correction_tests.append(
        CorrectionTest(turn=turn, correction=text, success=True, error="", violations=[], quality_issues=[])
    )
    say("  [CORRECTION TEST] Completed")
    return narration, rec


async def _handle_burn(run: _WsRun, burn_offer: _BurnOffer, rec: TurnRecord) -> None:
    client = run.client
    current, upgrade, cost = burn_offer.current, burn_offer.upgrade, burn_offer.cost

    should_burn = decide_burn(run.settings, run.game, current, upgrade)

    rec.burn_offered = upgrade
    rec.burn_taken = should_burn
    say(f"  [BURN] {current} → {upgrade} (cost {cost}) | {'BURN' if should_burn else 'skip'}")

    await client.send({"type": "burn_momentum", "accept": should_burn})
    td = await client.collect_turn("turn_complete")
    if td.error is not None:
        rec.burn_error = td.error
        say(f"  [BURN] Failed: {td.error}")
        async with asyncio.timeout(120):
            await client.recv_until("burn_offer")
        await client.send({"type": "burn_momentum", "accept": False})
        await client.collect_turn("turn_complete")
    elif td.replace_narration is not None:
        say("  [BURN] Re-narrated")


async def _chapter_transition(run: _WsRun, chapter_idx: int) -> bool:
    client, slog = run.client, run.slog
    say(f"\n{SEPARATOR}\n  GENERATING EPILOGUE\n{SEPARATOR}")
    await client.send({"type": "generate_epilogue"})
    td = await client.collect_turn("epilogue")
    if td.epilogue is None:
        failure = "no epilogue" if td.error is None else td.error
        say(f"  [EPILOGUE] Failed: {failure}")
        slog.ended_reason = f"epilogue_error: {failure}"
        return True
    print_narration(td.epilogue, full=True)

    if chapter_idx + 1 >= run.settings.max_chapters:
        slog.ended_reason = "max_chapters_reached"
        return True

    say(f"\n{SEPARATOR}\n  STARTING NEW CHAPTER\n{SEPARATOR}")
    await client.send({"type": "new_chapter"})
    td = await client.collect_turn("chapter_started")
    if td.chapter_narration is None:
        failure = "no chapter started" if td.error is None else td.error
        say(f"  [CHAPTER] Failed: {failure}")
        slog.ended_reason = f"chapter_error: {failure}"
        return True

    run.narration = td.chapter_narration
    print_narration(run.narration, full=run.settings.print_full)

    new_game = await client.get_debug_state()
    if new_game is None:
        return True
    run.game = new_game
    return False


def _plain(fragment: str) -> str:
    return html.unescape(re.sub(r"<[^>]*>", "", fragment))


async def _probe_queries(client: WsClient, slog: SessionLog) -> None:
    for query in ("status_query", "tracks_query", "threats_query"):
        await client.send({"type": query})
        async with asyncio.timeout(30):
            answer = await client.recv_until("status")
        if not read_key(answer, "text", str, "status").strip():
            slog.query_issues.append(f"{query}: empty answer")
    await client.send({"type": "recap"})
    while True:
        async with asyncio.timeout(180):
            msg = await client.recv()
        if msg["type"] == "recap":
            if not read_key(msg, "text", str, "recap").strip():
                slog.query_issues.append("recap: empty answer")
            return
        if msg["type"] == "error":
            slog.query_issues.append(f"recap: {read_key(msg, 'text', str, 'error')}")
            return
