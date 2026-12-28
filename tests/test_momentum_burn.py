import asyncio
import copy
from pathlib import Path

import pytest
from starlette.testclient import TestClient
from typing_extensions import override

from straightjacket.engine.ai.provider_base import AICallSpec, AIResponse, AIUnavailableError
from straightjacket.engine.engine_loader import eng
from straightjacket.engine.game import DirectorCall, process_momentum_burn, process_turn
from straightjacket.engine.gamemaster.config import gm
from straightjacket.engine.models import (
    GameState,
    NarrationEntry,
    labels_of,
)
from straightjacket.engine.persistence import load_game
from straightjacket.engine.ruleset import move_outcome
from straightjacket.engine.ruleset.config import rules
from straightjacket.engine.ruleset.suffer import start_dying_clock
from straightjacket.web import handlers, server
from straightjacket.web.messages import AdvanceMessage, AnswerMessage, EmptyMessage, NameMessage, TextMessage
from straightjacket.web.session import Session, new_session
from tests._creation import (
    OPENING_TEXT,
    TurnProvider,
    brain_answer,
    drift_station_game,
    fixed_roll,
    force_result,
    library_game,
)
from tests._helpers import make_progress_track, use_users_dir
from tests._mocks import RecordingWebSocket
from tests.elvira.elvira_bot.invariants import check_turn_replacement


@pytest.fixture
def forced_miss(monkeypatch: pytest.MonkeyPatch) -> None:
    force_result(monkeypatch, "MISS")


def _turn_then_burn(provider: TurnProvider, game: GameState) -> tuple[GameState, str, DirectorCall | None]:
    played = process_turn(provider, game, "I slip past Mira into the archive vault", stream=None)
    roll, offer = played.roll, played.question
    assert roll is not None
    assert roll.result == "MISS"
    assert offer is not None
    assert offer.new_result == "STRONG_HIT"
    played = process_momentum_burn(provider, game, offer)
    narration, director = played.narration, played.director_call
    return game, narration, director


@pytest.mark.usefixtures("forced_miss")
def test_burn_keeps_the_location_and_scene_count_of_the_turn() -> None:
    game, _narration, _director = _turn_then_burn(TurnProvider(brain_answer()), library_game())

    assert game.world.current_location == "Archive Vault"
    assert game.narrative.scene_count == 2


@pytest.mark.usefixtures("forced_miss")
def test_burn_writes_its_own_log_entries_and_leaves_the_previous_turn() -> None:
    provider = TurnProvider(brain_answer())
    game, narration, _director = _turn_then_burn(provider, library_game())

    history = game.narrative.narration_history
    assert [h.narration for h in history] == [OPENING_TEXT, narration]
    log = game.narrative.session_log
    assert [entry.result for entry in log] == ["opening", "STRONG_HIT"]
    assert log[-1].scene == 2
    assert narration == provider.narrations[-1]
    assert "<momentum_burn>" in provider.prompts[-1]


@pytest.mark.usefixtures("forced_miss")
def test_burn_keeps_the_track_the_turn_created() -> None:
    brain = brain_answer(move="quest/swear_an_iron_vow", stat="heart", track_name="Recover the codex")
    game, _narration, _director = _turn_then_burn(TurnProvider(brain), library_game())

    vows = [t for t in game.progress_tracks if t.track_type == "vow"]
    assert [t.name for t in vows] == ["Keep the archive whole", "Recover the codex"]


@pytest.mark.usefixtures("forced_miss")
def test_a_burned_miss_takes_the_momentum_a_bonus_gives_on_a_hit() -> None:
    game = drift_station_game()
    game.resources.meters["momentum"] = 6
    game.progress_tracks.append(make_progress_track(id="connection_npc_1", name="Kira Vance", track_type="connection"))
    aided, _narration, _director = _turn_then_burn(TurnProvider(brain_answer(bonus_ids=["connection:npc_1"])), game)

    labels = labels_of(aided.narrative.session_log[-1].consequences)
    assert labels == ["momentum +2"]
    assert aided.resources.meters["momentum"] == rules().momentum.start + 2


@pytest.mark.usefixtures("forced_miss")
def test_burn_updates_the_turn_snapshot() -> None:
    game, narration, _director = _turn_then_burn(TurnProvider(brain_answer()), library_game())

    snap = game.last_turn_snapshot
    assert snap is not None
    assert snap.roll is not None
    assert snap.roll.result == "STRONG_HIT"
    assert snap.narration == narration
    assert snap.player_input == "I slip past Mira into the archive vault"
    assert game.resources.meters["momentum"] == rules().momentum.start + 1


@pytest.mark.usefixtures("forced_miss")
def test_burn_runs_scene_end_bookkeeping_exactly_once() -> None:
    reference = library_game()
    process_turn(TurnProvider(brain_answer()), reference, "I slip past Mira into the archive vault", stream=None)
    game, _narration, _director = _turn_then_burn(TurnProvider(brain_answer()), library_game())

    assert len(game.narrative.scene_intensity_history) == len(reference.narrative.scene_intensity_history)
    assert [c.weight for c in game.narrative.characters_list] == [c.weight for c in reference.narrative.characters_list]
    assert [t.weight for t in game.narrative.threads] == [t.weight for t in reference.narrative.threads]


def test_restore_reverts_changes_inside_the_story_lists() -> None:
    game = library_game()
    snap = game.snapshot()
    game.narrative.threads[0].weight = 3
    game.narrative.threads[0].active = False
    game.narrative.characters_list[0].weight = 3

    game.restore(snap)

    assert game.narrative.threads[0].weight == 2
    assert game.narrative.threads[0].active is True
    assert game.narrative.characters_list[0].weight == 1


@pytest.mark.usefixtures("forced_miss")
def test_a_burn_at_the_history_cap_keeps_the_earlier_entries() -> None:
    game = library_game()
    cap = gm().pacing.max_narration_history
    game.narrative.narration_history = [
        NarrationEntry(scene=n, prompt_summary=f"Scene {n}", narration=f"Earlier scene {n}.") for n in range(1, cap + 1)
    ]
    provider = TurnProvider(brain_answer())
    offer = process_turn(provider, game, "I slip past Mira into the archive vault", stream=None).question
    assert offer is not None
    before = copy.deepcopy(game)

    narration = process_momentum_burn(provider, game, offer).narration

    assert not check_turn_replacement(before, game, narration, 2, "momentum burn", keeps_location=True)


@pytest.mark.usefixtures("forced_miss")
def test_new_player_input_withdraws_a_question_offer(monkeypatch: pytest.MonkeyPatch) -> None:
    game = library_game()
    offer = process_turn(TurnProvider(brain_answer()), game, "I slip into the vault", stream=None).question
    session = new_session()
    session.game = game
    session.question = offer

    def failing_turn(*_args: object) -> None:
        msg = "narrator: test"
        raise AIUnavailableError(msg)

    monkeypatch.setattr(handlers, "process_turn", failing_turn)
    monkeypatch.setattr(handlers, "get_provider", lambda: None)

    asyncio.run(handlers.handle_player_input(session, RecordingWebSocket(), TextMessage(text="I walk away")))

    assert session.question is None


class _FlakyNarrator(TurnProvider):
    def __init__(self, *brains: dict[str, object]) -> None:
        super().__init__(*brains)
        self.narrator_down = False

    @override
    def create_message(self, spec: AICallSpec) -> AIResponse:
        if self.narrator_down and spec.log_role == "narrator":
            msg = "narrator unreachable"
            raise ConnectionError(msg)
        return super().create_message(spec)


def _session(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, provider: TurnProvider) -> Session:
    use_users_dir(monkeypatch, tmp_path)
    monkeypatch.setattr(move_outcome, "roll_action", fixed_roll("MISS"))
    monkeypatch.setattr(handlers, "get_provider", lambda: provider)
    session = new_session()
    session.player = "Kael"
    session.take_game(library_game(), [])
    return session


def _play(session: Session, text: str) -> RecordingWebSocket:
    ws = RecordingWebSocket()
    asyncio.run(handlers.handle_player_input(session, ws, TextMessage(text=text)))
    return ws


def _game_of(session: Session) -> GameState:
    assert session.game is not None
    return session.game


def _dying(session: Session) -> None:
    game = _game_of(session)
    game.resources.meters["health"] = 0
    start_dying_clock(game)
    game.world.clocks[-1].filled = 1


def _dying_on_a_miss(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, provider: TurnProvider
) -> tuple[Session, RecordingWebSocket, TurnProvider]:
    session = _session(monkeypatch, tmp_path, provider)
    _dying(session)
    ws = _play(session, "I press on")
    assert _game_of(session).end_reason == "death"
    return session, ws, provider


_HEAL = brain_answer(move="adventure/heal", stat="wits", player_intent="I bind my wounds", location_change=None)
_PRESS_ON = brain_answer(location_change=None)


def _types(ws: RecordingWebSocket) -> list[object]:
    return [m["type"] for m in ws.sent]


@pytest.mark.usefixtures("forced_miss")
def test_a_game_over_turn_offers_the_burn_before_it_announces_the_end(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    session, ws, _provider = _dying_on_a_miss(monkeypatch, tmp_path, TurnProvider(_HEAL))

    assert [t for t in _types(ws) if t in {"burn_offer", "game_over"}] == ["burn_offer"]
    assert len(_game_of(session).campaign.predecessors) == 1

    asyncio.run(handlers.handle_answer(session, ws, AnswerMessage(accept=False)))

    assert _types(ws)[-2:] == ["game_over", "turn_complete"]
    assert (len(_game_of(session).campaign.predecessors), _game_of(session).campaign.pending_succession) == (1, True)


@pytest.mark.usefixtures("forced_miss")
def test_a_burn_that_saves_the_character_leaves_no_predecessor(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    session, ws, _provider = _dying_on_a_miss(monkeypatch, tmp_path, TurnProvider(_HEAL))

    asyncio.run(handlers.handle_answer(session, ws, AnswerMessage(accept=True)))

    game = _game_of(session)
    assert (game.game_over, game.campaign.predecessors, game.campaign.pending_succession) == (False, [], False)
    assert "game_over" not in _types(ws)
    saved, _messages = load_game("Kael", eng().persistence.default_save_name)
    assert saved is not None
    assert saved.to_dict() == game.to_dict()


@pytest.mark.usefixtures("forced_miss")
def test_a_burn_that_does_not_save_the_character_archives_them_once(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    session, ws, _provider = _dying_on_a_miss(monkeypatch, tmp_path, TurnProvider(_PRESS_ON))

    asyncio.run(handlers.handle_answer(session, ws, AnswerMessage(accept=True)))

    game = _game_of(session)
    assert game.end_reason == "death"
    [record] = game.campaign.predecessors
    assert record.player_name == "Kael"
    assert game.campaign.pending_succession
    assert _types(ws)[-2:] == ["game_over", "turn_complete"]


@pytest.mark.usefixtures("forced_miss")
def test_a_failed_burn_is_rolled_back_and_offered_again(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    provider = _FlakyNarrator(_HEAL)
    session, _ws, _provider = _dying_on_a_miss(monkeypatch, tmp_path, provider)
    offer = session.question
    before = _game_of(session).to_dict()
    provider.narrator_down = True
    ws = RecordingWebSocket()

    asyncio.run(handlers.handle_answer(session, ws, AnswerMessage(accept=True)))

    assert _types(ws)[-2:] == ["error", "burn_offer"]
    assert session.question is offer
    assert _game_of(session).to_dict() == before


@pytest.mark.usefixtures("forced_miss")
def test_a_game_that_is_over_answers_input_and_corrections_with_what_stands(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    session, _ws, provider = _dying_on_a_miss(monkeypatch, tmp_path, TurnProvider(_HEAL))
    before, calls = _game_of(session).to_dict(), len(provider.calls)

    standing = RecordingWebSocket()
    asyncio.run(handlers.handle_player_input(session, standing, TextMessage(text="I stand up")))
    asyncio.run(handlers.handle_correction(session, standing, TextMessage(text="I meant to run")))
    assert _types(standing) == ["burn_offer", "burn_offer"]

    asyncio.run(handlers.handle_answer(session, standing, AnswerMessage(accept=False)))
    ended = RecordingWebSocket()
    asyncio.run(handlers.handle_player_input(session, ended, TextMessage(text="I stand up")))
    asyncio.run(handlers.handle_correction(session, ended, TextMessage(text="I meant to run")))
    assert _types(ended) == ["game_over", "game_over"]
    assert (_game_of(session).to_dict(), len(provider.calls)) == (before, calls)


@pytest.mark.usefixtures("forced_miss")
def test_a_reload_drops_a_standing_burn_and_shows_the_end_while_a_reconnect_offers_it_again(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    session, _ws, _provider = _dying_on_a_miss(monkeypatch, tmp_path, TurnProvider(_HEAL))
    monkeypatch.setattr(server, "active_session", session)

    with TestClient(server.app).websocket_connect("/ws") as reconnected:
        reconnected.send_json({"type": "list_saves"})
        initial_state = list(iter(lambda: reconnected.receive_json()["type"], "saves_list"))
    assert initial_state == ["ui_strings", "players_list", "player_selected", "burn_offer"]

    reloaded = RecordingWebSocket()
    asyncio.run(handlers.handle_select_player(session, reloaded, NameMessage(name="Kael")))
    assert _types(reloaded) == ["player_selected", "game_over"]
    assert session.question is None


def test_a_correction_that_replays_the_turn_into_death_prepares_the_succession_once(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    force_result(monkeypatch, "STRONG_HIT")
    session = _session(monkeypatch, tmp_path, TurnProvider(_HEAL, _PRESS_ON))
    _dying(session)
    _play(session, "I bind my wounds")
    assert not _game_of(session).game_over
    ws = RecordingWebSocket()

    asyncio.run(handlers.handle_correction(session, ws, TextMessage(text="I meant to press on")))

    assert _game_of(session).end_reason == "death"
    assert (len(_game_of(session).campaign.predecessors), _game_of(session).campaign.pending_succession) == (1, True)
    assert _types(ws)[-2:] == ["burn_offer", "turn_complete"]

    asyncio.run(handlers.handle_answer(session, ws, AnswerMessage(accept=False)))

    assert _types(ws)[-2:] == ["game_over", "turn_complete"]
    assert len(_game_of(session).campaign.predecessors) == 1


@pytest.mark.usefixtures("forced_miss")
def test_a_failed_correction_leaves_the_burn_offer_standing(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    provider = _FlakyNarrator(_PRESS_ON)
    session = _session(monkeypatch, tmp_path, provider)
    _play(session, "I slip into the vault")
    offer = session.question
    assert offer is not None
    provider.narrator_down = True
    ws = RecordingWebSocket()

    asyncio.run(handlers.handle_correction(session, ws, TextMessage(text="I meant to climb")))

    assert _types(ws)[-2:] == ["error", "burn_offer"]
    assert session.question is offer


@pytest.mark.usefixtures("forced_miss")
def test_retiring_withdraws_a_standing_burn_offer(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    session = _session(monkeypatch, tmp_path, TurnProvider(_PRESS_ON))
    _play(session, "I slip into the vault")
    offer = session.question
    assert offer is not None
    ws = RecordingWebSocket()

    asyncio.run(handlers.handle_retire(session, ws, EmptyMessage()))

    assert (session.question, _types(ws)) == (None, ["game_over"])


@pytest.mark.usefixtures("forced_miss")
def test_deleting_the_player_withdraws_a_standing_burn_offer(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    session = _session(monkeypatch, tmp_path, TurnProvider(_PRESS_ON))
    _play(session, "I slip into the vault")
    ws = RecordingWebSocket()

    asyncio.run(handlers.handle_delete_player(session, ws, NameMessage(name="Kael")))

    assert (session.game, session.question) == (None, None)


@pytest.mark.usefixtures("forced_miss")
def test_what_the_player_chose_between_a_turn_and_its_burn_or_correction_stays(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    session = _session(monkeypatch, tmp_path, TurnProvider(_PRESS_ON))
    _game_of(session).campaign.xp = 10
    _play(session, "I slip into the vault")
    ws = RecordingWebSocket()
    asyncio.run(handlers.handle_advance_asset(session, ws, AdvanceMessage(kind="new", name="cave_lion")))
    asyncio.run(handlers.handle_dismiss_epilogue(session, ws, EmptyMessage()))

    asyncio.run(handlers.handle_answer(session, ws, AnswerMessage(accept=True)))
    asyncio.run(handlers.handle_correction(session, ws, TextMessage(text="I meant to climb")))

    campaign = _game_of(session).campaign
    assert "cave_lion" in _game_of(session).assets
    assert (campaign.xp_spent, campaign.epilogue_dismissed) == (3, True)
