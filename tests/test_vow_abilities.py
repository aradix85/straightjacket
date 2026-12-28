from __future__ import annotations

import asyncio
import dataclasses
from functools import partial
from types import SimpleNamespace
from typing import TYPE_CHECKING

import pytest

from straightjacket.engine.config_loader import PROJECT_ROOT
from straightjacket.engine.correction import process_correction
from straightjacket.engine.engine_loader import eng
from straightjacket.engine.game import EndingQuestion, RerollOffer, process_turn, start_new_game, take_up, turn
from straightjacket.engine.models import labels_of
from straightjacket.engine.ruleset import move_outcome, rolls
from straightjacket.engine.ruleset.assets import enable_next_ability, enabled_abilities, held_assets, marked_impacts
from straightjacket.engine.ruleset.bonuses import roll_bonuses
from straightjacket.engine.ruleset.config import parse_ruleset_yaml, rules
from straightjacket.engine.ruleset.datasworn import rules_file
from straightjacket.engine.ruleset.legacy import advance_asset
from straightjacket.engine.ruleset.meters import max_momentum
from straightjacket.engine.ruleset.move_effects import parse_effects
from straightjacket.engine.ruleset.moves import get_moves
from straightjacket.engine.ruleset.progress import ranks
from straightjacket.engine.ruleset.succession import build_predecessor_record
from straightjacket.engine.ruleset.suffer import start_dying_clock
from straightjacket.engine.yaml_merge import load_yaml_dir
from straightjacket.web import handlers
from straightjacket.web.messages import AdvanceMessage, EmptyMessage, TextMessage
from straightjacket.web.serializers import build_tracks_status
from straightjacket.web.session import new_session
from tests._creation import (
    OpeningProvider,
    TurnProvider,
    brain_answer,
    creation_data,
    fixed_roll,
    force_result,
    told_turn,
)
from tests._helpers import make_scene_setup, make_threat, use_users_dir
from tests._mocks import RecordingWebSocket

if TYPE_CHECKING:
    from pathlib import Path

    from straightjacket.engine.game import BurnOffer
    from straightjacket.engine.models import GameState, ProgressTrack
    from straightjacket.web.session import Session

_Enacted = tuple[TurnProvider, "BurnOffer | RerollOffer | None"]
SWEAR, MILESTONE, FULFILL = "quest/swear_an_iron_vow", "quest/reach_a_milestone", "quest/fulfill_your_vow"


def _game(setting_id: str, *chosen: str, vow_rank: str = "epic") -> GameState:
    classic = setting_id == "classic"
    creation = dataclasses.replace(
        creation_data(setting_id, stats=(2, 2, 1, 1, 3), player_name="Kael", background_vow="Break the curse"),
        paths=[] if classic else list(chosen),
        assets=list(chosen) if classic else [],
        background_vow_rank=vow_rank,
    )
    game, _narration = start_new_game(OpeningProvider([("Mira", "An archivist.", "friendly")], "Old Mill"), creation)
    game.threats = []
    return game


def _background(game: GameState) -> ProgressTrack:
    return next(t for t in game.progress_tracks if t.id == "vow_background")


def _turn(game: GameState, move: str, **answer: object) -> TurnProvider:
    provider = TurnProvider(brain_answer(move=move, location_change=None, **answer))
    result = process_turn(provider, game, "I do what must be done", None)
    if isinstance(result, EndingQuestion):
        take_up(provider, game, result, None)
    return provider


def _labels(game: GameState) -> list[str]:
    return labels_of(game.narrative.session_log[-1].consequences)


def _dice(monkeypatch: pytest.MonkeyPatch, *challenge: tuple[int, int], action: int = 1) -> None:
    monkeypatch.setattr(turn, "check_scene", lambda _game: make_scene_setup(scene_type="expected"))
    thrown = list(challenge)
    monkeypatch.setattr(rolls, "_roll_challenge_dice", lambda: thrown.pop(0))
    monkeypatch.setattr(rolls, "random", SimpleNamespace(randint=lambda _low, _high: action))


def _told(event: str) -> str:
    [sentence] = eng().consequence_templates[event]
    return sentence.format(player="Kael")


def _facing_death(monkeypatch: pytest.MonkeyPatch, game: GameState) -> TurnProvider:
    monkeypatch.setattr(move_outcome, "roll_action", fixed_roll("MISS"))
    game.resources.meters["health"] = 0
    start_dying_clock(game)
    game.world.clocks[-1].filled = game.world.clocks[-1].segments - 1
    return _turn(game, "dialog")


@pytest.mark.parametrize(("setting_id", "upgrades"), [("classic", 0), ("starforged", 1)])
def test_fated_brings_the_character_back_from_death_once_until_a_milestone(
    monkeypatch: pytest.MonkeyPatch, setting_id: str, upgrades: int
) -> None:
    game = _game(setting_id, "fated")
    for _ in range(upgrades):
        enable_next_ability(game, "fated")

    provider = _facing_death(monkeypatch, game)
    assert (game.game_over, game.impacts, max_momentum(game)) == (False, ["fated"], 9)
    assert f"<consequence>{_told('impact_mark_fated')}</consequence>" in provider.prompts[-1]
    assert "follow-up move Face Death: STRONG_HIT" in _labels(game)

    game.resources.meters["health"] = 3
    provider = _turn(game, MILESTONE, target_track="vow_background")
    assert (game.impacts, max_momentum(game)) == ([], 10)
    assert f"<consequence>{_told('impact_clear_fated')}</consequence>" in provider.prompts[-1]

    _facing_death(monkeypatch, game)
    assert game.impacts == ["fated"]
    _facing_death(monkeypatch, game)
    assert game.end_reason == "death"


def test_fated_protects_no_one_without_an_epic_vow_or_after_it_is_forsaken(monkeypatch: pytest.MonkeyPatch) -> None:
    lesser = _game("classic", "fated", vow_rank="extreme")
    _facing_death(monkeypatch, lesser)
    assert lesser.end_reason == "death"

    forsaken = _game("classic", "fated")
    _background(forsaken).status = "failed"
    _facing_death(monkeypatch, forsaken)
    assert forsaken.end_reason == "death"


def test_classic_fated_rewards_the_background_vow_alone(monkeypatch: pytest.MonkeyPatch) -> None:
    game = _game("classic", "fated")
    enable_next_ability(game, "fated")
    enable_next_ability(game, "fated")
    force_result(monkeypatch, "STRONG_HIT")
    _turn(game, SWEAR, stat="heart", track_name="Find Mira's brother", track_rank="dangerous")
    game.resources.meters["momentum"] = 0

    _turn(game, MILESTONE, target_track="vow_find_mira_s_brother")
    assert (game.resources.meters["momentum"], game.campaign.xp) == (0, 0)

    vow = _background(game)
    for ticks, experience in ((3, 0), (7, 1), (11, 1), (15, 2)):
        vow.ticks = ticks
        _turn(game, MILESTONE, target_track="vow_background")
        assert game.campaign.xp == experience
    assert game.resources.meters["momentum"] == 8


def test_classic_fated_rerolls_a_failing_end_and_a_hit_ends_the_story(monkeypatch: pytest.MonkeyPatch) -> None:
    game = _game("classic", "fated")
    enable_next_ability(game, "fated")
    enable_next_ability(game, "fated")
    _background(game).ticks = 24
    _dice(monkeypatch, (8, 3), (2, 9))

    provider = _turn(game, FULFILL, stat="none", target_track="vow_background")

    entry = game.narrative.session_log[-1]
    snapshot = game.last_turn_snapshot
    assert snapshot is not None
    assert snapshot.roll is not None
    assert (snapshot.roll.c1, snapshot.roll.c2, entry.result) == (2, 3, "STRONG_HIT")
    assert snapshot.roll.rerolled_by == ["asset.ability:classic/path/fated.2"]
    assert (game.end_reason, _background(game).status) == ("sacrifice", "completed")
    assert f"<consequence>{_told('end_story_sacrifice')}</consequence>" in provider.prompts[-1]
    assert "FINAL_SCENE" in provider.prompts[-1]


def test_classic_fated_goes_on_when_the_reroll_fails_too(monkeypatch: pytest.MonkeyPatch) -> None:
    game = _game("classic", "fated")
    enable_next_ability(game, "fated")
    enable_next_ability(game, "fated")
    _background(game).ticks = 24
    _dice(monkeypatch, (8, 9), (10, 7))

    _turn(game, FULFILL, stat="none", target_track="vow_background")

    assert (game.game_over, _background(game).status, _background(game).ticks) == (False, "active", 4)


def test_starforged_fated_marks_the_quests_legacy_with_every_box_of_the_background_vow() -> None:
    game = _game("starforged", "fated")
    vow = _background(game)
    for ticks, legacy in ((2, 0), (3, 1), (7, 2)):
        vow.ticks = ticks
        provider = _turn(game, MILESTONE, target_track="vow_background")
        assert game.campaign.legacy["quests"].ticks == legacy
        assert "legacy reward" not in provider.prompts[-1]


def test_starforged_fated_fulfils_the_background_vow_whatever_the_dice(monkeypatch: pytest.MonkeyPatch) -> None:
    game = _game("starforged", "fated")
    _dice(monkeypatch, (10, 10))

    _turn(game, FULFILL, stat="none", target_track="vow_background")

    entry = game.narrative.session_log[-1]
    assert (entry.result, _background(game).status, game.end_reason) == ("STRONG_HIT", "completed", "sacrifice")
    assert game.campaign.legacy["quests"].ticks == rules().legacy.ticks_by_rank["epic"]


@pytest.mark.parametrize(("named", "result", "momentum"), [(["fated#2"], "STRONG_HIT", 2), ([], "WEAK_HIT", 0)])
def test_starforged_fated_rerolls_a_ten_on_a_progress_move_toward_the_vow(
    monkeypatch: pytest.MonkeyPatch, named: list[str], result: str, momentum: int
) -> None:
    game = _game("starforged", "fated")
    enable_next_ability(game, "fated")
    enable_next_ability(game, "fated")
    force_result(monkeypatch, "STRONG_HIT")
    _turn(game, SWEAR, stat="heart", track_name="Find the relic", track_rank="dangerous")
    game.progress_tracks[-1].ticks = 24
    game.resources.meters["momentum"] = 0
    _dice(monkeypatch, (4, 10), (9, 5))

    _turn(game, FULFILL, stat="none", target_track="vow_find_the_relic", bonus_ids=named)

    assert game.narrative.session_log[-1].result == result
    assert game.resources.meters["momentum"] == momentum


def _oathbreaker(setting_id: str) -> GameState:
    if setting_id == "classic":
        return _game("classic", "oathbreaker")
    game = _game("starforged")
    game.campaign.xp = 3
    assert advance_asset(game, "oathbreaker", "new") is None
    return game


def _swear_to_redeem(game: GameState, rank: str) -> ProgressTrack:
    _turn(game, SWEAR, stat="heart", track_name="Restore the shrine", track_rank=rank, bonus_ids=["oathbreaker#0"])
    return next(t for t in game.progress_tracks if t.name == "Restore the shrine")


@pytest.mark.parametrize("setting_id", ["classic", "starforged"])
def test_an_oathbreaker_carries_it_as_an_impact_until_the_marked_vow_redeems_them(
    monkeypatch: pytest.MonkeyPatch, setting_id: str
) -> None:
    game = _oathbreaker(setting_id)
    assert (marked_impacts(game), max_momentum(game)) == (["oathbreaker"], 9)
    force_result(monkeypatch, "WEAK_HIT")
    vow = _swear_to_redeem(game, "extreme")
    asset = vow.marked_by[0]
    assert asset.endswith("/oathbreaker")
    assert "oathbreaker#0" not in {bonus.id for bonus in roll_bonuses(game)}

    game.resources.meters["momentum"] = 0
    provider = _turn(game, MILESTONE, target_track=vow.id)
    assert game.resources.meters["momentum"] == 2
    assert f'<impact name="oathbreaker">{rules().asset_impacts["oathbreaker"]}</impact>' in provider.prompts[-1]
    brain_prompt = next(str(c.messages[-1]["content"]) for c in provider.calls if c.log_role == "brain")
    assert "marked by Oathbreaker" in brain_prompt

    vow.ticks = 40
    _dice(monkeypatch, (1, 10))
    provider = _turn(game, FULFILL, stat="none", target_track=vow.id)
    assert (marked_impacts(game), max_momentum(game), game.discarded_assets) == ([], 10, [asset])
    assert (game.stat_raises, game.stat_raises_spent) == (1, 0)
    assert f"<consequence>{_told('redemption')}</consequence>" in provider.prompts[-1]
    game.campaign.xp = 20
    assert advance_asset(game, "oathbreaker", "new") == "discarded"


def test_a_vow_of_too_low_a_rank_redeems_no_one(monkeypatch: pytest.MonkeyPatch) -> None:
    game = _oathbreaker("classic")
    force_result(monkeypatch, "STRONG_HIT")
    assert _swear_to_redeem(game, "formidable").marked_by == []


def test_an_oathbreaker_reaffirming_the_marked_vow_adds_one_and_takes_momentum(monkeypatch: pytest.MonkeyPatch) -> None:
    game = _oathbreaker("classic")
    enable_next_ability(game, "oathbreaker")
    assert "oathbreaker#1" not in {bonus.id for bonus in roll_bonuses(game)}
    force_result(monkeypatch, "STRONG_HIT")
    _swear_to_redeem(game, "extreme")
    condition = next(bonus.condition for bonus in roll_bonuses(game) if bonus.id == "oathbreaker#1")
    assert condition.startswith("When you Secure an Advantage or Compel by reaffirming")
    monkeypatch.undo()
    game.resources.meters["momentum"] = 0
    _dice(monkeypatch, (4, 10), action=2)

    _turn(game, "adventure/secure_an_advantage", stat="heart", bonus_ids=["oathbreaker#1"])

    assert game.narrative.session_log[-1].result == "WEAK_HIT"
    assert _labels(game) == ["momentum +2"]


@pytest.mark.parametrize(("setting_id", "discarded"), [("classic", False), ("starforged", True)])
def test_a_forsaken_marked_vow_leaves_the_oathbreakers_impact(
    monkeypatch: pytest.MonkeyPatch, setting_id: str, *, discarded: bool
) -> None:
    game = _oathbreaker(setting_id)
    force_result(monkeypatch, "STRONG_HIT")
    monkeypatch.setattr(move_outcome, "roll_action", fixed_roll("STRONG_HIT"))
    vow = _swear_to_redeem(game, "extreme")
    threat = make_threat(id="threat_x", name="The old debt", linked_vow_id=vow.id)
    threat.menace_ticks = threat.max_menace_ticks
    game.threats = [threat]

    _turn(game, "dialog")

    assert vow.status == "failed"
    assert (bool(game.discarded_assets), marked_impacts(game)) == (discarded, ["oathbreaker"])
    assert max_momentum(game) == 9


def test_a_lore_hunters_quest_rerolls_its_oath_and_marks_discoveries(monkeypatch: pytest.MonkeyPatch) -> None:
    game = _game("starforged", "lore_hunter")
    _dice(monkeypatch, (9, 9), (1, 2), action=5)
    _turn(game, SWEAR, stat="heart", track_name="The lost index", track_rank="formidable", bonus_ids=["lore_hunter#0"])
    assert game.narrative.session_log[-1].result == "STRONG_HIT"
    vow = game.progress_tracks[-1]
    assert vow.marked_by == ["asset:starforged/path/lore_hunter"]
    assert "lore_hunter#0" in {bonus.id for bonus in roll_bonuses(game)}

    game.resources.meters["momentum"] = 0
    _turn(game, MILESTONE, target_track=vow.id)
    assert game.resources.meters["momentum"] == 2

    vow.ticks = 40
    _dice(monkeypatch, (1, 2))
    _turn(game, FULFILL, stat="none", target_track=vow.id)
    assert game.campaign.legacy["discoveries"].ticks == 2
    assert game.campaign.legacy["quests"].ticks == rules().legacy.ticks_by_rank["formidable"]


def _ritual(monkeypatch: pytest.MonkeyPatch) -> tuple[GameState, ProgressTrack]:
    game = _game("sundered_isles", "sorcerer")
    enable_next_ability(game, "sorcerer")
    enable_next_ability(game, "sorcerer")
    force_result(monkeypatch, "STRONG_HIT")
    _turn(game, SWEAR, stat="heart", track_name="Raise the drowned", track_rank="extreme", bonus_ids=["sorcerer#2"])
    vow = game.progress_tracks[-1]
    vow.ticks = 24
    return game, vow


def _enact(monkeypatch: pytest.MonkeyPatch, game: GameState, vow: ProgressTrack, *dice: tuple[int, int]) -> _Enacted:
    monkeypatch.setattr(move_outcome, "roll_action", fixed_roll("STRONG_HIT"))
    _dice(monkeypatch, *dice)
    provider = TurnProvider(brain_answer(move=FULFILL, stat="none", target_track=vow.id, location_change=None))
    return provider, told_turn(process_turn(provider, game, "I raise the drowned", None)).question


def test_a_ritual_that_fails_stands_as_rolled_until_the_player_takes_the_reroll(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    game, vow = _ritual(monkeypatch)
    provider, offer = _enact(monkeypatch, game, vow, (9, 9), (1, 2))

    assert game.narrative.session_log[-1].result == "MISS"
    assert not any("Face Desolation" in label for label in _labels(game))
    assert isinstance(offer, RerollOffer)
    assert offer.reroll.asset == "Sorcerer"
    assert offer.reroll.terms.startswith("When you enact the ritual to Fulfill Your Vow, you may reroll")
    assert offer.reroll.terms.endswith("If you do, Face Desolation.")

    retold = take_up(provider, game, offer, None)

    assert (retold.question, game.narrative.session_log[-1].result) == (None, "STRONG_HIT")
    assert "follow-up move Face Desolation: STRONG_HIT" in _labels(game)
    assert [(t.id, t.status) for t in game.progress_tracks if t.id == vow.id] == [(vow.id, "completed")]
    assert game.last_turn_snapshot is not None
    assert game.last_turn_snapshot.roll == offer.reroll.roll


def test_a_ritual_the_dice_cannot_better_offers_no_reroll(monkeypatch: pytest.MonkeyPatch) -> None:
    game, vow = _ritual(monkeypatch)
    _provider, offer = _enact(monkeypatch, game, vow, (1, 1))
    assert (offer, game.narrative.session_log[-1].result) == (None, "STRONG_HIT")


def test_the_brain_names_the_ritual_only_for_the_vow_it_swears(monkeypatch: pytest.MonkeyPatch) -> None:
    game, _vow = _ritual(monkeypatch)
    condition = next(bonus.condition for bonus in roll_bonuses(game) if bonus.id == "sorcerer#2")
    assert condition.startswith("When you Swear an Iron Vow")
    assert "at the risk of your soul" not in condition


def test_a_corrected_turn_keeps_its_rerolled_dice_and_rolls_them_no_further(monkeypatch: pytest.MonkeyPatch) -> None:
    game = _game("starforged", "lore_hunter")
    _dice(monkeypatch, (9, 9), (1, 9), action=5)
    answer = brain_answer(
        move=SWEAR,
        stat="heart",
        track_name="The lost index",
        track_rank="formidable",
        bonus_ids=["lore_hunter#0"],
        location_change=None,
    )
    provider = TurnProvider(answer)
    process_turn(provider, game, "I swear to find the index", None)
    assert game.narrative.session_log[-1].result == "WEAK_HIT"

    process_correction(provider, game, "I swear it to Mira")

    assert game.narrative.session_log[-1].result == "WEAK_HIT"
    assert game.progress_tracks[-1].marked_by == ["asset:starforged/path/lore_hunter"]


def test_a_vow_sworn_on_a_burned_miss_keeps_its_mark(monkeypatch: pytest.MonkeyPatch) -> None:
    game = _oathbreaker("classic")
    game.resources.meters["momentum"] = 8
    force_result(monkeypatch, "MISS")
    provider = TurnProvider(
        brain_answer(
            move=SWEAR,
            stat="heart",
            track_name="Restore the shrine",
            track_rank="epic",
            bonus_ids=["oathbreaker#0"],
            location_change=None,
        )
    )
    offer = told_turn(process_turn(provider, game, "I swear to restore it", None)).question
    assert offer is not None
    take_up(provider, game, offer, None)
    assert game.progress_tracks[-1].marked_by == ["asset:classic/path/oathbreaker"]


@pytest.mark.parametrize(
    ("allowed", "stat", "held_momentum", "dice", "rerolled"),
    [
        ("any", 2, 0, (2, 8, 9), (True, True, True)),
        ("any", 3, 0, (1, 4, 9), (True, False, True)),
        ("any", 2, 0, (5, 8, 9), (False, True, True)),
        ("any", 2, 0, (2, 3, 9), (False, False, True)),
        ("any", 3, 0, (2, 1, 9), (True, False, True)),
        ("any", 2, 0, (2, 3, 2), (False, False, False)),
        ("any", 1, -5, (5, 8, 9), (True, True, True)),
        ("any", 3, -5, (5, 2, 9), (True, False, True)),
        ("challenge", 2, 0, (2, 8, 9), (False, True, True)),
        ("tens", 2, 0, (2, 10, 9), (False, True, False)),
    ],
)
def test_a_reroll_takes_only_the_dice_that_can_better_the_result(
    allowed: str, stat: int, held_momentum: int, dice: tuple[int, int, int], rerolled: tuple[bool, bool, bool]
) -> None:
    roll = rolls.score_action_roll(
        *dice, stat_name="heart", stat_value=stat, move="x", held_momentum=held_momentum, adds=0
    )
    rescore = partial(
        rolls.keep_action_dice, stat_name="heart", stat_value=stat, move="x", held_momentum=held_momentum, adds=0
    )
    assert rolls.dice_to_reroll(roll, allowed, rescore) == rerolled


@pytest.mark.parametrize(("boxes", "rerolled"), [(1, (False, False, False)), (4, (False, True, True))])
def test_a_progress_roll_rerolls_only_where_its_boxes_can_beat_a_die(
    boxes: int, rerolled: tuple[bool, bool, bool]
) -> None:
    rescore = partial(rolls.keep_progress_dice, track_name="t", filled_boxes=boxes, move="x")
    assert rolls.dice_to_reroll(rolls.score_progress_roll(8, 9, "t", boxes, "x"), "any", rescore) == rerolled


def test_a_corrected_ritual_goes_back_to_the_dice_first_thrown_and_offers_the_same_reroll(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    game, vow = _ritual(monkeypatch)
    provider, offer = _enact(monkeypatch, game, vow, (9, 9), (1, 2))
    assert offer is not None
    take_up(provider, game, offer, None)
    assert game.narrative.session_log[-1].result == "STRONG_HIT"

    again = told_turn(process_correction(provider, game, "I raise them at dawn")).question

    assert game.narrative.session_log[-1].result == "MISS"
    assert not any("Face Desolation" in label for label in _labels(game))
    assert isinstance(again, RerollOffer)
    assert (again.reroll.roll.c1, again.reroll.roll.c2) == (1, 2)


def test_a_die_thrown_for_a_correction_stays_through_the_next(monkeypatch: pytest.MonkeyPatch) -> None:
    game = _game("starforged")
    _dice(monkeypatch, (3, 9), action=4)
    risk = brain_answer(location_change=None)
    fulfil = brain_answer(move=FULFILL, stat="none", target_track="vow_background", location_change=None)
    provider = TurnProvider(fulfil, risk, fulfil, risk)
    process_turn(provider, game, "I fulfil my vow", None)

    thrown: list[int] = []
    for text in ("I climb", "I fulfil it", "I climb"):
        monkeypatch.setattr(rolls, "random", SimpleNamespace(randint=lambda _low, _high: 4 - len(thrown)))
        process_correction(provider, game, text)
        assert game.last_turn_snapshot is not None
        assert game.last_turn_snapshot.roll is not None
        thrown.append(game.last_turn_snapshot.roll.d1)
    assert thrown == [4, 0, 4]


def test_a_free_reroll_comes_before_one_with_a_price(monkeypatch: pytest.MonkeyPatch) -> None:
    game, vow = _ritual(monkeypatch)
    game.campaign.xp = 3
    assert advance_asset(game, "fated", "new") is None
    enable_next_ability(game, "fated")
    enable_next_ability(game, "fated")
    _dice(monkeypatch, (10, 3), (1, 1))

    fulfil = brain_answer(move=FULFILL, stat="none", target_track=vow.id, bonus_ids=["fated#2"], location_change=None)
    played = told_turn(process_turn(TurnProvider(fulfil), game, "I raise the drowned", None))

    assert (game.narrative.session_log[-1].result, played.question) == ("STRONG_HIT", None)


def test_nothing_more_befalls_a_character_whose_story_ended(monkeypatch: pytest.MonkeyPatch) -> None:
    game = _game("starforged", "fated")
    force_result(monkeypatch, "STRONG_HIT")
    _turn(game, SWEAR, stat="heart", track_name="Find the relic", track_rank="dangerous")
    other = game.progress_tracks[-1]
    threat = make_threat(id="threat_x", name="The rival", linked_vow_id=other.id)
    threat.menace_ticks = threat.max_menace_ticks
    game.threats = [threat]
    game.resources.meters["health"] = 0
    start_dying_clock(game)
    game.world.clocks[-1].filled = game.world.clocks[-1].segments - 1
    _dice(monkeypatch, (9, 9))

    _turn(game, FULFILL, stat="none", target_track="vow_background")

    assert (game.end_reason, other.status) == ("sacrifice", "active")
    assert _labels(game) == ["legacy reward (quests)", "the story ends: sacrifice"]


def test_the_vow_that_ends_the_story_says_so_to_the_player_and_the_brain() -> None:
    game = _game("starforged", "fated")
    warned = "Fulfilling Break the curse is a final sacrifice, and it ends your character's story."
    assert warned in build_tracks_status(game)
    provider = _turn(game, "dialog")
    brain_prompt = next(str(c.messages[-1]["content"]) for c in provider.calls if c.log_role == "brain")
    assert "fulfilling it is a final sacrifice that ends the character's story" in brain_prompt
    assert "final sacrifice" not in build_tracks_status(_game("starforged", "lore_hunter"))


def test_an_asset_that_counts_as_an_impact_caps_momentum_when_taken_and_after_a_correction(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    game = _game("starforged")
    game.resources.meters["momentum"] = 10
    provider = _turn(game, "dialog")
    game.campaign.xp = 3
    assert advance_asset(game, "oathbreaker", "new") is None
    assert game.resources.meters["momentum"] == 9
    monkeypatch.setattr(turn, "check_scene", lambda _game: make_scene_setup(scene_type="expected"))
    process_correction(provider, game, "I say it to Mira")
    assert game.resources.meters["momentum"] == 9


def test_a_correction_that_undoes_the_redemption_gives_the_asset_back(monkeypatch: pytest.MonkeyPatch) -> None:
    game = _oathbreaker("classic")
    force_result(monkeypatch, "STRONG_HIT")
    vow_id = _swear_to_redeem(game, "extreme").id
    game.progress_tracks[-1].ticks = 40
    _dice(monkeypatch, (1, 2))
    fulfil = brain_answer(move=FULFILL, stat="none", target_track=vow_id, location_change=None)
    provider = TurnProvider(fulfil, brain_answer(move="dialog", stat="none", location_change=None))
    process_turn(provider, game, "The shrine stands again", None)
    assert '<character name="Kael"></character>' in provider.prompts[-1]

    process_correction(provider, game, "I only spoke of the shrine")

    assert (game.discarded_assets, game.stat_raises, marked_impacts(game)) == ([], 0, ["oathbreaker"])
    assert '<character name="Kael">Oathbreaker</character>' in provider.prompts[-1]


def _session(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, game: GameState, *brains: dict[str, object]) -> Session:
    use_users_dir(monkeypatch, tmp_path)
    provider = TurnProvider(*brains)
    monkeypatch.setattr(handlers, "get_provider", lambda: provider)
    session = new_session()
    session.player = "Kael"
    session.take_game(game, [])
    return session


def test_the_redeemed_player_raises_one_stat_and_a_correction_leaves_it_raised(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    game = _oathbreaker("classic")
    force_result(monkeypatch, "STRONG_HIT")
    vow = _swear_to_redeem(game, "extreme")
    vow.ticks = 40
    _dice(monkeypatch, (1, 2))
    fulfil = brain_answer(move=FULFILL, stat="none", target_track=vow.id, location_change=None)
    session = _session(monkeypatch, tmp_path, game, fulfil)
    ws = RecordingWebSocket()

    def raise_heart() -> object:
        asyncio.run(handlers.handle_advance_asset(session, ws, AdvanceMessage(kind="stat", name="Heart")))
        return ws.sent[-1]["text"]

    asyncio.run(handlers.handle_tracks_query(session, ws, EmptyMessage()))
    assert "Restore the shrine is marked by Oathbreaker." in str(ws.sent[-1]["text"])
    assert raise_heart() == "You have no stat to raise now."
    asyncio.run(handlers.handle_player_input(session, ws, TextMessage(text="The shrine stands again")))
    earned = "You may raise one of your stats by one, with /advance stat and its name."
    assert [m["text"] for m in ws.sent if m["type"] == "status"].count(earned) == 1
    asyncio.run(handlers.handle_status_query(session, ws, EmptyMessage()))
    assert earned in str(ws.sent[-1]["text"])

    heart = game.stats["heart"]
    assert raise_heart() == f"Heart is now {heart + 1}."
    assert raise_heart() == "You have no stat to raise now."
    asyncio.run(handlers.handle_correction(session, ws, TextMessage(text="It was at dawn")))
    assert (game.stats["heart"], game.discarded_assets) == (heart + 1, ["asset:classic/path/oathbreaker"])
    assert [m["text"] for m in ws.sent if m["type"] == "status"].count(earned) == 1
    assert raise_heart() == "You have no stat to raise now."


def test_an_ability_an_asset_gains_by_itself_is_never_bought() -> None:
    game = _oathbreaker("classic")
    game.campaign.xp = 10
    assert enabled_abilities(game, "oathbreaker") == [True, False, True]
    assert advance_asset(game, "oathbreaker", "upgrade") is None
    assert advance_asset(game, "oathbreaker", "upgrade") == "fully_upgraded"


_EVENTS = {"strong_hit", "weak_hit", "miss", "no_roll", "rerolled", "boxes_filled"}


def test_every_clause_names_an_ability_moves_and_effects_that_exist() -> None:
    abilities: dict[str, str] = {}
    setting_of = {"classic": "classic", "starforged": "starforged", "sundered_isles": "sundered_isles"}
    for file_id in setting_of:
        for category in rules_file(file_id).assets.values():
            for asset in category.contents.values():
                abilities |= {ability.id: file_id for ability in asset.abilities}
    for ability_id, clauses in rules().asset_abilities.items():
        moves = get_moves(setting_of[abilities[ability_id]])
        for clause in clauses:
            assert set(clause.moves) <= set(moves), ability_id
            assert bool(clause.moves) != (clause.boxes is not None), ability_id
            assert clause.from_rank is None or clause.from_rank in ranks()
            assert set(clause.effects) <= _EVENTS
            for effects in clause.effects.values():
                assert parse_effects(effects)
    assert set(rules().abilities_gained_free) <= set(rules().asset_abilities)


def test_a_clause_with_a_word_the_engine_does_not_know_stops_the_start() -> None:
    data = load_yaml_dir(PROJECT_ROOT / "ruleset", missing_dir_hint="")
    data["asset_abilities"] = {"asset.ability:classic/path/fated.0": [{"boxes": 1, "on_vow": "backgroud"}]}
    with pytest.raises(ValueError, match=r"fated\.0\[0\]\.on_vow: 'backgroud' is none of"):
        parse_ruleset_yaml(data)


def test_a_stat_the_character_does_not_have_is_answered_with_those_it_has(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    session = _session(monkeypatch, tmp_path, _oathbreaker("classic"), brain_answer())
    ws = RecordingWebSocket()
    asyncio.run(handlers.handle_advance_asset(session, ws, AdvanceMessage(kind="stat", name="luck")))
    assert ws.sent[-1]["text"] == "There is no stat called luck. Your stats are edge, heart, iron, shadow, wits."


@pytest.mark.parametrize("name", ["Battle-Scarred", "battle scarred", "battle_scarred", "path/battle_scarred"])
def test_an_asset_is_bought_by_any_way_its_name_is_typed(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, name: str
) -> None:
    session = _session(monkeypatch, tmp_path, _oathbreaker("classic"), brain_answer())
    game = session.game
    assert game is not None
    game.campaign.xp = 3
    ws = RecordingWebSocket()
    asyncio.run(handlers.handle_advance_asset(session, ws, AdvanceMessage(kind="new", name=name)))
    assert ws.sent[-1]["text"] == f"Acquired {name} (cost: 3 experience)."
    assert [asset.name for _asset_id, asset in held_assets(game)] == ["Oathbreaker", "Battle-Scarred"]


def test_a_fated_character_is_named_so_to_the_voicing_and_in_the_predecessors_record() -> None:
    creation = dataclasses.replace(
        creation_data("starforged", stats=(2, 2, 1, 1, 3), player_name="Kael", background_vow="Break the curse"),
        paths=["fated"],
    )
    provider = OpeningProvider([], "Old Mill")
    game, _narration = start_new_game(provider, creation)
    voicing = next(c for c in provider.calls if c.log_role == "blueprint_voicing")
    assert "Fated" in str(voicing.messages[-1]["content"])
    assert build_predecessor_record(game, "sacrifice").character_concept == "Fated"
