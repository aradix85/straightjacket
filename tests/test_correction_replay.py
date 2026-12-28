import copy

import pytest

from straightjacket.engine.correction import process_correction
from straightjacket.engine.game import BurnOffer, RerollOffer, process_turn, take_up, turn
from straightjacket.engine.gamemaster.scene import check_scene
from straightjacket.engine.models import GameState, RollResult, SceneSetup
from straightjacket.engine.ruleset import make_move
from straightjacket.engine.ruleset.rolls import score_action_roll
from tests._creation import TurnProvider, brain_answer, library_game, told_turn
from tests._helpers import fix_dice
from tests.elvira.elvira_bot.invariants import check_turn_replacement


@pytest.fixture(name="dice")
def fixture_dice(monkeypatch: pytest.MonkeyPatch) -> dict[str, int]:
    counts = {"rolls": 0, "scenes": 0, "scene_roll": 10}
    real_scene = check_scene

    def _roll(stat_name: str, stat_value: int, move: str, momentum: int, adds: int) -> RollResult:
        counts["rolls"] += 1
        return score_action_roll(
            3, 4, 6, stat_name=stat_name, stat_value=stat_value, move=move, held_momentum=momentum, adds=adds
        )

    def _scene(game: GameState) -> SceneSetup:
        counts["scenes"] += 1
        fix_dice(monkeypatch, counts["scene_roll"])
        return real_scene(game)

    monkeypatch.setattr(make_move, "roll_action", _roll)
    monkeypatch.setattr(turn, "check_scene", _scene)
    return counts


def _turn_then_correct(provider: TurnProvider) -> tuple[GameState, GameState, str, BurnOffer | None]:
    game = library_game()
    process_turn(provider, game, "I slip into the vault", stream=None)
    before = copy.deepcopy(game)
    played = told_turn(process_correction(provider, game, "I meant I use force"))
    assert not isinstance(played.question, RerollOffer)
    return before, game, played.narration, played.question


def test_a_misread_correction_keeps_the_dice_and_scores_the_new_stat(dice: dict[str, int]) -> None:
    before, game, _narration, _offer = _turn_then_correct(TurnProvider(brain_answer(), brain_answer(stat="iron")))

    assert before.narrative.session_log[-1].result == "WEAK_HIT"
    assert game.narrative.session_log[-1].result == "MISS"
    snap = game.last_turn_snapshot
    assert snap is not None
    assert snap.roll is not None
    assert (snap.roll.d1, snap.roll.c1, snap.roll.c2, snap.roll.stat_name) == (3, 4, 6, "iron")
    assert dice["rolls"] == 1


@pytest.mark.usefixtures("dice")
def test_a_misread_correction_with_the_same_stat_keeps_its_result() -> None:
    _before, game, _narration, _offer = _turn_then_correct(TurnProvider(brain_answer(), brain_answer()))

    last = game.narrative.session_log[-1]
    assert (last.move, last.result) == ("adventure/face_danger", "WEAK_HIT")


def test_a_misread_correction_keeps_the_scene_and_carries_the_correction_to_the_narrator(dice: dict[str, int]) -> None:
    dice["scene_roll"] = 2
    provider = TurnProvider(brain_answer(), brain_answer(stat="iron"))
    _turn_then_correct(provider)

    assert dice["scenes"] == 1
    assert "<interrupt_scene" in provider.prompts[-1]
    assert "<correction_context>" in provider.prompts[-1]


@pytest.mark.usefixtures("dice")
def test_a_corrected_miss_can_offer_a_burn() -> None:
    _before, _game_after, _narration, offer = _turn_then_correct(
        TurnProvider(brain_answer(), brain_answer(stat="iron"))
    )

    assert offer is not None
    assert offer.new_result == "WEAK_HIT"


@pytest.mark.usefixtures("dice")
def test_elvira_accepts_a_replayed_turn_and_a_burn() -> None:
    before, game, narration, offer = _turn_then_correct(TurnProvider(brain_answer(), brain_answer(stat="iron")))
    assert not check_turn_replacement(before, game, narration, 1, "correction", keeps_location=False)

    assert offer is not None
    before_burn = copy.deepcopy(game)
    narration = take_up(TurnProvider(brain_answer(stat="iron")), game, offer, None).narration
    assert not check_turn_replacement(before_burn, game, narration, 1, "momentum burn", keeps_location=True)
