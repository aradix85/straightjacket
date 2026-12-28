from __future__ import annotations

import asyncio
import copy
import dataclasses
from types import SimpleNamespace
from typing import TYPE_CHECKING

import pytest
from starlette.testclient import TestClient
from typing_extensions import override

from straightjacket.engine.engine_loader import eng
from straightjacket.engine.game import start_new_chapter, start_new_game, start_succession_with_character, turn
from straightjacket.engine.persistence import load_game
from straightjacket.engine.ruleset import move_outcome, rolls
from straightjacket.engine.ruleset.assets import enable_next_ability
from straightjacket.web import handlers, server
from straightjacket.web.messages import AdvanceMessage, AnswerMessage, EmptyMessage, NameMessage, TextMessage
from straightjacket.web.session import new_session
from tests._creation import (
    OPENING_TEXT,
    OpeningProvider,
    TurnProvider,
    brain_answer,
    correction_answer,
    creation_data,
    fixed_roll,
)
from tests._helpers import make_progress_track, make_scene_setup, use_users_dir
from tests._mocks import RecordingWebSocket

if TYPE_CHECKING:
    from pathlib import Path

    from straightjacket.engine.ai.provider_base import AICallSpec, AIResponse
    from straightjacket.engine.models import GameState, ProgressTrack, SceneSetup
    from straightjacket.web.session import Session

FULFIL = brain_answer(move="quest/fulfill_your_vow", stat="none", target_track="vow_background", location_change=None)
TALK = brain_answer(move="dialog", stat="none", location_change=None)
DEED = "I lay myself down on the altar"


class _Narrator(TurnProvider):
    def __init__(self, *brains: dict[str, object]) -> None:
        super().__init__(*brains)
        self.down = False

    @override
    def create_message(self, spec: AICallSpec) -> AIResponse:
        if self.down and spec.log_role == "narrator":
            msg = "narrator unreachable"
            raise ConnectionError(msg)
        return super().create_message(spec)

    def readings(self) -> int:
        return sum(1 for call in self.calls if call.log_role == "brain")


class _Table:
    def __init__(self, session: Session, provider: _Narrator, scenes: list[SceneSetup]) -> None:
        self.session = session
        self.provider = provider
        self.scenes = scenes

    @property
    def game(self) -> GameState:
        assert self.session.game is not None
        return self.session.game

    @property
    def vow(self) -> ProgressTrack:
        return next(t for t in self.game.progress_tracks if t.id == "vow_background")

    def chat(self) -> list[tuple[str, str]]:
        return [(m.role, m.content) for m in self.session.chat_messages]

    def say(self, text: str) -> RecordingWebSocket:
        ws = RecordingWebSocket()
        asyncio.run(handlers.handle_player_input(self.session, ws, TextMessage(text=text)))
        return ws

    def correct(self, text: str) -> RecordingWebSocket:
        ws = RecordingWebSocket()
        asyncio.run(handlers.handle_correction(self.session, ws, TextMessage(text=text)))
        return ws

    def answer(self, *, accept: bool) -> RecordingWebSocket:
        ws = RecordingWebSocket()
        asyncio.run(handlers.handle_answer(self.session, ws, AnswerMessage(accept=accept)))
        return ws


def _types(ws: RecordingWebSocket) -> list[object]:
    return [m["type"] for m in ws.sent if m["type"] not in {"status", "narration_sentence"}]


def _table(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, setting_id: str, path: str, *brains: dict[str, object]
) -> _Table:
    use_users_dir(monkeypatch, tmp_path)
    classic = setting_id == "classic"
    creation = dataclasses.replace(
        creation_data(setting_id, stats=(2, 2, 1, 1, 3), player_name="Kael", background_vow="Break the curse"),
        paths=[] if classic else [path],
        assets=[path] if classic else [],
        background_vow_rank="epic",
    )
    game, narration = start_new_game(OpeningProvider([("Mira", "An archivist.", "friendly")], "Old Mill"), creation)
    game.threats = []
    provider = _Narrator(*brains)
    monkeypatch.setattr(handlers, "get_provider", lambda: provider)
    scenes: list[SceneSetup] = []

    def check_scene(_game: GameState) -> SceneSetup:
        scenes.append(make_scene_setup(scene_type="keyed", narrative_hint=f"Bell {len(scenes) + 1} tolls"))
        return scenes[-1]

    monkeypatch.setattr(turn, "check_scene", check_scene)
    session = new_session()
    session.player = "Kael"
    session.begin_game(game, narration)
    return _Table(session, provider, scenes)


def _fated(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, *brains: dict[str, object]) -> _Table:
    return _table(monkeypatch, tmp_path, "starforged", "fated", *brains)


def _saved(table: _Table) -> dict[str, object]:
    saved, messages = load_game("Kael", eng().persistence.default_save_name)
    assert saved is not None
    assert [(m.role, m.content) for m in messages] == table.chat()
    return saved.to_dict()


@pytest.mark.parametrize(("setting_id", "upgrades"), [("classic", 2), ("starforged", 0)])
def test_the_vow_that_ends_the_story_waits_for_the_player_before_a_die_falls(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, setting_id: str, upgrades: int
) -> None:
    table = _table(monkeypatch, tmp_path, setting_id, "fated", FULFIL)
    for _ in range(upgrades):
        enable_next_ability(table.game, "fated")
    thrown: list[int] = []

    def throw(_low: int, _high: int) -> int:
        thrown.append(1)
        return 1

    monkeypatch.setattr(rolls, "random", SimpleNamespace(randint=throw))
    before = table.game.to_dict()

    ws = table.say(DEED)

    assert _types(ws) == ["ending_question", "turn_complete"]
    assert next(m for m in ws.sent if m["type"] == "ending_question")["vow"] == "Break the curse"
    assert (thrown, table.provider.narrations, table.game.end_reason) == ([], [], "")
    after = table.game.to_dict()
    assert {key for key in before if before[key] != after[key]} == {"narrative"}
    assert table.game.narrative.waiting_scene == table.scenes[0]
    assert table.chat() == [("assistant", OPENING_TEXT)]
    assert _saved(table) == after


def test_a_no_leaves_the_vow_and_the_next_words_play_in_the_scene_already_tested(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    table = _fated(monkeypatch, tmp_path, FULFIL, TALK)
    table.say(DEED)

    assert _types(table.answer(accept=False)) == ["turn_complete"]
    assert (table.session.standing, table.vow.status, table.game.last_turn_snapshot) == (None, "active", None)

    assert _types(table.say("I step back")) == ["scene_marker", "narration", "turn_complete"]
    assert len(table.scenes) == 1
    assert "Bell 1 tolls" in table.provider.prompts[-1]
    table.say("I go on")
    assert "Bell 2 tolls" in table.provider.prompts[-1]
    assert [role for role, _text in table.chat()] == ["assistant", "user", "assistant", "user", "assistant"]


def test_a_yes_tells_the_turn_as_it_was_read_and_the_story_ends(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    table = _fated(monkeypatch, tmp_path, FULFIL)
    table.say(DEED)

    ws = table.answer(accept=True)

    assert _types(ws) == ["scene_marker", "narration", "game_over", "turn_complete"]
    assert any(m["type"] == "narration_sentence" for m in ws.sent)
    assert (table.provider.readings(), len(table.scenes)) == (1, 1)
    assert "Bell 1 tolls" in table.provider.prompts[-1]
    assert (table.vow.status, table.game.end_reason, table.game.narrative.scene_count) == ("completed", "sacrifice", 2)
    assert table.game.narrative.waiting_scene is None
    assert table.chat()[1:] == [("user", DEED), ("assistant", table.provider.narrations[-1])]
    assert _saved(table) == table.game.to_dict()


def test_a_yes_that_cannot_be_told_changes_nothing_and_asks_again(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    table = _fated(monkeypatch, tmp_path, FULFIL)
    table.say(DEED)
    before, chat = table.game.to_dict(), table.chat()
    table.provider.down = True

    assert _types(table.answer(accept=True)) == ["error", "ending_question"]
    assert (table.game.to_dict(), table.chat()) == (before, chat)

    table.provider.down = False
    assert "game_over" in _types(table.answer(accept=True))
    assert table.game.end_reason == "sacrifice"


def test_a_reconnect_asks_again_and_a_reload_drops_the_question_but_not_the_scene_test(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    table = _fated(monkeypatch, tmp_path, FULFIL, TALK)
    table.say(DEED)
    monkeypatch.setattr(server, "active_session", table.session)

    with TestClient(server.app).websocket_connect("/ws") as reconnected:
        reconnected.send_json({"type": "list_saves"})
        initial_state = list(iter(lambda: reconnected.receive_json()["type"], "saves_list"))
    assert initial_state == ["ui_strings", "players_list", "player_selected", "ending_question"]

    reloaded = RecordingWebSocket()
    asyncio.run(handlers.handle_select_player(table.session, reloaded, NameMessage(name="Kael")))
    assert (_types(reloaded), table.session.standing) == (["player_selected"], None)
    table.say("I step back")
    assert (len(table.scenes), "Bell 1 tolls" in table.provider.prompts[-1]) == (1, True)


def test_new_words_that_cannot_be_told_leave_the_scene_waiting(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    table = _fated(monkeypatch, tmp_path, FULFIL, TALK)
    table.say(DEED)
    before = table.game.to_dict()
    table.provider.down = True

    assert _types(table.say("I step back")) == ["error"]
    assert (table.session.standing, table.game.to_dict()) == (None, before)

    table.provider.down = False
    table.say("I step back")
    assert (len(table.scenes), "Bell 1 tolls" in table.provider.prompts[-1]) == (1, True)


def test_an_answer_while_the_last_turn_is_still_finishing_is_asked_again(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    table = _fated(monkeypatch, tmp_path, FULFIL)
    table.say(DEED)
    before = table.game.to_dict()
    table.session.processing = True

    assert _types(table.answer(accept=True)) == ["error", "ending_question"]
    assert (table.game.to_dict(), table.session.processing) == (before, True)


def test_new_words_withdraw_the_question(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    table = _fated(monkeypatch, tmp_path, FULFIL, TALK)
    table.say(DEED)

    table.say("I step back")

    assert (table.session.standing, table.vow.status, len(table.scenes)) == (None, "active", 1)
    assert not table.answer(accept=True).sent


def test_a_correction_withdraws_the_question_and_corrects_the_last_turn_told(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    table = _fated(monkeypatch, tmp_path, TALK, FULFIL, TALK)
    table.say("I greet Mira")
    table.say(DEED)
    before = table.game.to_dict()

    table.provider.down = True
    assert _types(table.correct("I meant to ask her name")) == ["error", "ending_question"]
    assert table.game.to_dict() == before

    table.provider.down = False
    table.provider.brains = [TALK]
    assert _types(table.correct("I meant to ask her name")) == ["replace_narration", "turn_complete"]
    assert (table.session.standing, table.game.narrative.scene_count) == (None, 2)
    assert (table.game.narrative.waiting_scene, table.vow.status) == (None, "active")


def test_a_correction_of_the_state_keeps_the_scene_waiting(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    table = _fated(monkeypatch, tmp_path, TALK, FULFIL)
    table.provider.correction = correction_answer(correction_source="state_error", corrected_input="")
    table.say("I greet Mira")
    table.say(DEED)

    assert _types(table.correct("Mira is my sister")) == ["replace_narration", "turn_complete"]
    assert (table.session.standing, table.game.narrative.waiting_scene) == (None, table.scenes[1])


@pytest.mark.parametrize("accept", [False, True])
def test_a_correction_that_would_end_the_story_asks_and_a_no_leaves_the_turn_as_told(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, *, accept: bool
) -> None:
    table = _fated(monkeypatch, tmp_path, TALK, FULFIL)
    table.provider.correction = correction_answer(corrected_input=DEED)
    table.say("I speak of the altar")
    before, chat = table.game.to_dict(), table.chat()

    assert _types(table.correct("I did it, I did not speak of it")) == ["ending_question", "turn_complete"]
    assert (table.game.to_dict(), table.chat()) == (before, chat)

    ws = table.answer(accept=accept)

    if not accept:
        assert (_types(ws), table.game.to_dict()) == (["turn_complete"], before)
        return
    assert _types(ws) == ["replace_narration", "game_over", "turn_complete"]
    assert (table.game.end_reason, table.game.narrative.scene_count, len(table.scenes)) == ("sacrifice", 2, 1)
    told = [("user", "## I did it, I did not speak of it"), ("assistant", table.provider.narrations[-1])]
    assert table.chat() == [*chat, *told]
    assert "The player used force, not finesse." in table.provider.prompts[-1]


def test_an_asset_taken_while_the_question_stands_counts_in_the_ending(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    table = _fated(monkeypatch, tmp_path, FULFIL)
    table.game.resources.meters["momentum"] = 10
    table.game.campaign.xp = 3
    table.say(DEED)
    advance = RecordingWebSocket()
    asyncio.run(handlers.handle_advance_asset(table.session, advance, AdvanceMessage(kind="new", name="oathbreaker")))

    table.answer(accept=True)

    assert "oathbreaker" in table.game.assets
    assert table.game.resources.meters["momentum"] <= 9


def test_a_new_chapter_and_a_successor_start_without_the_scene_that_waited(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    table = _fated(monkeypatch, tmp_path, FULFIL)
    table.say(DEED)
    chapter = copy.deepcopy(table.game)
    start_new_chapter(OpeningProvider([], "Old Mill"), chapter)
    assert chapter.narrative.waiting_scene is None

    asyncio.run(handlers.handle_retire(table.session, RecordingWebSocket(), EmptyMessage()))
    assert (table.session.standing, table.game.end_reason) == (None, "retire")
    successor = creation_data("starforged", stats=(2, 2, 1, 1, 3), player_name="Ayla", background_vow="Go on")
    start_succession_with_character(OpeningProvider([], "Old Mill"), table.game, successor)
    assert table.game.narrative.waiting_scene is None


def _ritual(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> _Table:
    enact = brain_answer(move="quest/fulfill_your_vow", stat="none", target_track="vow_ritual", location_change=None)
    table = _table(monkeypatch, tmp_path, "sundered_isles", "sorcerer", enact)
    for _ in range(2):
        enable_next_ability(table.game, "sorcerer")
    ritual = make_progress_track(id="vow_ritual", name="Raise the drowned", rank="extreme", ticks=24)
    ritual.marked_by = ["asset:sundered_isles/path/sorcerer"]
    table.game.progress_tracks.append(ritual)
    dice = [(9, 9)]
    monkeypatch.setattr(rolls, "_roll_challenge_dice", lambda: dice.pop(0) if dice else (1, 2))
    return table


def test_the_ritual_is_told_as_it_fell_and_then_offers_the_reroll(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    table = _ritual(monkeypatch, tmp_path)

    ws = table.say("I raise the drowned")

    assert _types(ws)[:3] == ["scene_marker", "narration", "reroll_offer"]
    offer = next(m for m in ws.sent if m["type"] == "reroll_offer")
    assert (offer["current"], offer["asset"]) == ("MISS", "Sorcerer")
    assert str(offer["terms"]).endswith("If you do, Face Desolation.")
    told = table.game.to_dict()
    assert _types(table.answer(accept=False)) == ["turn_complete"]
    assert (table.game.to_dict(), table.game.narrative.session_log[-1].result) == (told, "MISS")


def test_a_taken_reroll_tells_the_turn_again_and_a_miss_on_its_price_ends_the_story(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    table = _ritual(monkeypatch, tmp_path)
    table.say("I raise the drowned")
    monkeypatch.setattr(move_outcome, "roll_action", fixed_roll("MISS"))
    chat = table.chat()

    ws = table.answer(accept=True)

    assert _types(ws) == ["replace_narration", "game_over", "turn_complete"]
    assert (table.game.narrative.session_log[-1].result, table.game.end_reason) == ("STRONG_HIT", "despair")
    assert table.chat() == [*chat[:-1], ("assistant", table.provider.narrations[-1])]


def test_a_reroll_that_cannot_be_told_changes_nothing_and_is_offered_again(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    table = _ritual(monkeypatch, tmp_path)
    table.say("I raise the drowned")
    before, chat = table.game.to_dict(), table.chat()
    table.provider.down = True

    assert _types(table.answer(accept=True)) == ["error", "reroll_offer"]
    assert (table.game.to_dict(), table.chat()) == (before, chat)


def test_a_reroll_after_a_correction_keeps_what_the_correction_told_the_narrator(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    table = _ritual(monkeypatch, tmp_path)
    monkeypatch.setattr(move_outcome, "roll_action", fixed_roll("STRONG_HIT"))
    table.say("I raise the drowned")
    assert "reroll_offer" in _types(table.correct("I raised them by force"))

    table.answer(accept=True)

    assert "The player used force, not finesse." in table.provider.prompts[-1]
    assert table.game.narrative.narration_history[-1].prompt_summary.startswith("Corrected action")


def test_an_impact_taken_while_the_reroll_stands_caps_the_momentum_it_goes_back_to(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    table = _ritual(monkeypatch, tmp_path)
    monkeypatch.setattr(move_outcome, "roll_action", fixed_roll("STRONG_HIT"))
    table.game.resources.meters["momentum"] = 10
    table.game.campaign.xp = 3
    table.say("I raise the drowned")
    advance = RecordingWebSocket()
    asyncio.run(handlers.handle_advance_asset(table.session, advance, AdvanceMessage(kind="new", name="oathbreaker")))
    assert "oathbreaker" in table.game.assets

    table.answer(accept=True)

    assert table.game.resources.meters["momentum"] == 9
