from __future__ import annotations

import dataclasses
from typing import TYPE_CHECKING

import pytest

from straightjacket.engine.ruleset.assets import asset_data, enable_next_ability
from straightjacket.engine.ruleset.bonuses import adds_of, roll_bonuses
from straightjacket.engine.ruleset.make_move import resolve_move, roll_move
from tests._helpers import make_brain_result, make_game_state, make_progress_track

if TYPE_CHECKING:
    from straightjacket.engine.models import GameState


def _game_with(*assets: str) -> GameState:
    game = make_game_state(setting_id="starforged")
    game.assets = list(assets)
    return game


def test_an_enabled_ability_with_an_add_becomes_an_option() -> None:
    options = {o.id: o for o in roll_bonuses(_game_with("companion/combat_bot"))}
    assert options["companion/combat_bot#0"].add == 1


def test_a_disabled_ability_is_offered_only_after_an_upgrade() -> None:
    game = _game_with("companion/banshee")
    assert "companion/banshee#1" not in {o.id for o in roll_bonuses(game)}
    enable_next_ability(game, "companion/banshee")
    option = next(o for o in roll_bonuses(game) if o.id == "companion/banshee#1")
    assert (option.add, option.momentum_on_hit) == (1, 1)


def test_a_connection_offers_its_aid() -> None:
    game = _game_with()
    game.progress_tracks.append(
        make_progress_track(id="connection_npc_1", name="Mira", track_type="connection", rank="dangerous", ticks=0)
    )
    option = next(o for o in roll_bonuses(game) if o.id == "connection:npc_1")
    assert (option.add, option.momentum_on_hit) == (1, 1)


def test_a_bonded_connection_aids_with_more() -> None:
    game = _game_with()
    game.progress_tracks.append(
        make_progress_track(id="connection_npc_1", name="Mira", track_type="connection", ticks=40, status="bonded")
    )
    option = next(o for o in roll_bonuses(game) if o.id == "connection:npc_1")
    assert (option.add, option.momentum_on_hit) == (2, 1)


def test_an_asset_that_replaces_its_own_add_counts_the_higher_one() -> None:
    game = make_game_state(setting_id="classic")
    game.paths = ["masked"]
    enable_next_ability(game, "masked")
    assert [o.add for o in roll_bonuses(game)] == [1, 2]
    assert adds_of(game, ["masked#0", "masked#1"]) == 2


def test_one_connection_aids_a_roll_however_many_are_named() -> None:
    game = make_game_state(setting_id="classic")
    game.progress_tracks += [
        make_progress_track(id=f"connection_npc_{n}", name=f"Friend {n}", track_type="connection", status="bonded")
        for n in (1, 2, 3)
    ]
    assert adds_of(game, [o.id for o in roll_bonuses(game)]) == 1


def test_a_held_asset_the_setting_does_not_know_raises() -> None:
    with pytest.raises(ValueError, match="no_such_asset"):
        roll_bonuses(_game_with("no_such_asset"))


def test_a_bonus_gives_no_momentum_on_a_progress_roll() -> None:
    game = _game_with()
    game.progress_tracks += [
        make_progress_track(id="connection_npc_1", name="Mira", track_type="connection"),
        make_progress_track(id="vow_x", name="Find her", track_type="vow", ticks=40),
    ]
    momentum = game.resources.meters["momentum"]
    brain = make_brain_result(move="quest/fulfill_your_vow", target_track="vow_x")
    brain.bonus_ids = ["connection:npc_1"]
    roll = dataclasses.replace(roll_move(game, brain, None).roll, result="STRONG_HIT")
    resolve_move(game, brain, roll)
    assert game.resources.meters["momentum"] == momentum


@pytest.mark.parametrize(("dice", "momentum_after"), [([3, 9, 10], 2), ([6, 1, 2], 4)])
def test_every_chosen_bonus_adds_to_the_roll_and_its_momentum_comes_on_a_hit(
    monkeypatch: pytest.MonkeyPatch, dice: list[int], momentum_after: int
) -> None:
    game = _game_with("companion/combat_bot")
    game.progress_tracks.append(
        make_progress_track(id="connection_npc_1", name="Mira", track_type="connection", rank="dangerous", ticks=0)
    )
    game.resources.meters["momentum"] = 2
    sequence = list(dice)
    monkeypatch.setattr("straightjacket.engine.ruleset.rolls.random.randint", lambda _low, _high: sequence.pop(0))
    brain = make_brain_result(move="adventure/face_danger", stat="wits")
    brain.bonus_ids = ["connection:npc_1", "companion/combat_bot#0", "connection:npc_1"]
    game.last_turn_snapshot = game.snapshot()
    roll = roll_move(game, brain, None).roll
    assert roll.action_score == min(dice[0] + game.stats["wits"] + 2, 10)
    assert game.resources.meters["momentum"] == 2
    monkeypatch.setattr("straightjacket.engine.ruleset.move_effects.pay_the_price", lambda _game, _result: None)
    resolve_move(game, brain, roll)
    assert game.resources.meters["momentum"] == momentum_after


def test_momentum_tied_to_another_move_is_not_granted_with_the_add() -> None:
    option = next(o for o in roll_bonuses(_game_with("companion/combat_bot")) if o.id == "companion/combat_bot#0")
    assert (option.add, option.momentum_on_hit) == (1, 0)


def test_bare_ids_and_paths_as_the_creation_stores_them_are_found() -> None:
    game = make_game_state(setting_id="starforged")
    game.paths = ["ace"]
    game.assets = ["combat_bot"]
    assert asset_data(game, "combat_bot") is not None
    offered = {o.id for o in roll_bonuses(game)}
    assert {"ace#0", "combat_bot#0"} <= offered
