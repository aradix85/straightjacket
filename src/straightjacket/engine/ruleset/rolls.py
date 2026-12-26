from __future__ import annotations

import dataclasses
import random
from statistics import mean
from typing import TYPE_CHECKING

from straightjacket.engine.logging_util import log
from straightjacket.engine.models import RollResult
from straightjacket.engine.ruleset.config import rules
from straightjacket.engine.ruleset.meters import momentum
from straightjacket.engine.ruleset.outcome_result import move_outcome_config

if TYPE_CHECKING:
    from collections.abc import Callable

    from straightjacket.engine.models import GameState


def _roll_challenge_dice() -> tuple[int, int]:
    die = rules().dice.challenge_die
    return random.randint(1, die), random.randint(1, die)


def _result(score: int, c1: int, c2: int) -> str:
    return rules().dice.results_by_dice_beaten[(score > c1) + (score > c2)]


def _rank(result: str) -> int:
    return rules().dice.results_by_dice_beaten.index(result)


def throw_dice() -> list[int]:
    return [random.randint(1, rules().dice.action_die), *_roll_challenge_dice()]


def roll_action(stat_name: str, stat_value: int, move: str, held_momentum: int, adds: int) -> RollResult:
    d1, c1, c2 = throw_dice()
    return score_action_roll(
        d1, c1, c2, stat_name=stat_name, stat_value=stat_value, move=move, held_momentum=held_momentum, adds=adds
    )


def as_first_thrown(earlier: RollResult) -> RollResult:
    d1, c1, c2 = earlier.thrown
    return dataclasses.replace(earlier, d1=d1, c1=c1, c2=c2, rerolled_by=[])


def keep_action_dice(
    earlier: RollResult, *, stat_name: str, stat_value: int, move: str, held_momentum: int, adds: int
) -> RollResult:
    d1 = earlier.d1 or random.randint(1, rules().dice.action_die)
    roll = score_action_roll(
        d1,
        earlier.c1,
        earlier.c2,
        stat_name=stat_name,
        stat_value=stat_value,
        move=move,
        held_momentum=held_momentum,
        adds=adds,
    )
    thrown = [earlier.thrown[0] or d1, *earlier.thrown[1:]]
    return dataclasses.replace(roll, thrown=thrown, rerolls=earlier.rerolls, rerolled_by=earlier.rerolled_by)


def score_action_roll(
    d1: int, c1: int, c2: int, *, stat_name: str, stat_value: int, move: str, held_momentum: int, adds: int
) -> RollResult:
    action_die = 0 if held_momentum < 0 and -held_momentum == d1 else d1
    score = min(action_die + stat_value + adds, rules().dice.action_score_max)
    return RollResult(
        d1=d1,
        c1=c1,
        c2=c2,
        stat_name=stat_name,
        stat_value=stat_value,
        action_score=score,
        result=_result(score, c1, c2),
        move=move,
        match=c1 == c2,
        thrown=[d1, c1, c2],
        rerolls={},
        rerolled_by=[],
    )


def downgrade_in_position(game: GameState, roll: RollResult) -> RollResult:
    cfg = move_outcome_config(game, roll.move)
    if game.world.combat_position != cfg.downgrade_in:
        return roll
    rank = _rank(roll.result)
    if rank == 0 or (rank == len(rules().dice.results_by_dice_beaten) - 1 and roll.match):
        return roll
    lower = rules().dice.results_by_dice_beaten[rank - 1]
    log(f"[Roll] {roll.move} in {game.world.combat_position}: {roll.result} counts as {lower}")
    return dataclasses.replace(roll, result=lower)


def roll_progress(track_name: str, filled_boxes: int, move: str) -> RollResult:
    c1, c2 = _roll_challenge_dice()
    return score_progress_roll(c1, c2, track_name, filled_boxes, move)


def keep_progress_dice(earlier: RollResult, track_name: str, filled_boxes: int, move: str) -> RollResult:
    roll = score_progress_roll(earlier.c1, earlier.c2, track_name, filled_boxes, move)
    return dataclasses.replace(roll, thrown=earlier.thrown, rerolls=earlier.rerolls, rerolled_by=earlier.rerolled_by)


def score_progress_roll(c1: int, c2: int, track_name: str, filled_boxes: int, move: str) -> RollResult:
    score = min(filled_boxes, rules().progress.boxes)
    return RollResult(
        d1=0,
        c1=c1,
        c2=c2,
        stat_name=track_name,
        stat_value=filled_boxes,
        action_score=score,
        result=_result(score, c1, c2),
        move=move,
        match=(c1 == c2),
        thrown=[0, c1, c2],
        rerolls={},
        rerolled_by=[],
    )


def _action_die_can_gain(roll: RollResult, scores: list[int]) -> bool:
    risks_a_hit = any(min(scores) <= die < roll.action_score for die in (roll.c1, roll.c2))
    return mean(scores) > roll.action_score and not risks_a_hit


def _new_throw_is_likelier_beaten(die: int, scores: list[int]) -> bool:
    beaten_as_it_lies = mean(score > die for score in scores)
    beaten_anew = mean(max(score - 1, 0) for score in scores) / rules().dice.challenge_die
    return beaten_anew > beaten_as_it_lies


def dice_to_reroll(
    roll: RollResult, allowed: str, rescore: Callable[[RollResult], RollResult]
) -> tuple[bool, bool, bool]:
    cfg = rules().dice
    if roll.result == cfg.results_by_dice_beaten[-1]:
        return False, False, False
    scores = [
        rescore(dataclasses.replace(roll, d1=face)).action_score for face in range(1, cfg.action_die + 1) if roll.d1
    ]
    action_die = allowed == "any" and bool(scores) and _action_die_can_gain(roll, scores)
    possible = scores if action_die else [roll.action_score]
    c1, c2 = (
        _new_throw_is_likelier_beaten(die, possible) and (allowed != "tens" or die == cfg.challenge_die)
        for die in (roll.c1, roll.c2)
    )
    return action_die, c1, c2


def can_burn_momentum(game: GameState, roll: RollResult) -> str | None:
    burned = _result(momentum(game), roll.c1, roll.c2)
    return burned if _rank(burned) > _rank(roll.result) else None
