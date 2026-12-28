from __future__ import annotations

import dataclasses
import re
from dataclasses import dataclass
from typing import TYPE_CHECKING

from straightjacket.engine.logging_util import log
from straightjacket.engine.ruleset.assets import enabled_abilities, held_assets, known_asset
from straightjacket.engine.ruleset.config import rules
from straightjacket.engine.ruleset.move_effects import apply_effects, parse_effects
from straightjacket.engine.ruleset.moves import get_moves
from straightjacket.engine.ruleset.outcome_result import add_consequences
from straightjacket.engine.ruleset.progress import BACKGROUND_VOW, filled_boxes, ranks
from straightjacket.engine.ruleset.rolls import dice_to_reroll, throw_dice
from straightjacket.engine.setting.oracle_rolls import plain_text

if TYPE_CHECKING:
    from collections.abc import Callable, Sequence

    from straightjacket.engine.models import GameState, ProgressTrack, RollResult
    from straightjacket.engine.ruleset.config_types import AbilityClause
    from straightjacket.engine.ruleset.datasworn import Asset, AssetAbility
    from straightjacket.engine.ruleset.outcome_result import OutcomeResult

_SENTENCE_END = re.compile(r"(?<=\.)\s+")


@dataclass(frozen=True)
class HeldAbility:
    option_id: str
    asset: Asset
    ability: AssetAbility

    @property
    def clauses(self) -> list[AbilityClause]:
        clauses = rules().asset_abilities
        return clauses[self.ability.id] if self.ability.id in clauses else []


@dataclass(frozen=True)
class MoveMade:
    move: str
    named: Sequence[str]
    vow: ProgressTrack | None
    sworn_rank: str | None


@dataclass(frozen=True)
class HeldClause:
    held: HeldAbility
    clause: AbilityClause


def held_abilities(game: GameState) -> list[HeldAbility]:
    return [
        HeldAbility(option_id=f"{asset_id}#{index}", asset=asset, ability=ability)
        for asset_id, asset in held_assets(game)
        for index, (ability, enabled) in enumerate(zip(asset.abilities, enabled_abilities(game, asset_id), strict=True))
        if enabled
    ]


def _reaches(rank: str | None, from_rank: str | None) -> bool:
    return from_rank is None or (rank is not None and ranks().index(rank) >= ranks().index(from_rank))


def _is_the_vow(vow: ProgressTrack, reference: str, met: HeldClause) -> bool:
    if not _reaches(vow.rank, met.clause.from_rank):
        return False
    return vow.id == BACKGROUND_VOW if reference == "background" else met.held.asset.id in vow.marked_by


def _is_sworn(game: GameState, reference: str | None, met: HeldClause) -> bool:
    return reference is None or any(
        track.status == "active" and _is_the_vow(track, reference, met) for track in game.progress_tracks
    )


def _is_spent(game: GameState, met: HeldClause) -> bool:
    marked = any(met.held.asset.id in track.marked_by for track in game.progress_tracks)
    return met.clause.unless_impact in game.impacts or (met.clause.marks_vow == "once" and marked)


def _is_met(game: GameState, met: HeldClause, made: MoveMade) -> bool:
    clause = met.clause
    if made.move not in clause.moves or _is_spent(game, met):
        return False
    if clause.named and met.held.option_id not in made.named:
        return False
    if clause.marks_vow is not None and not _reaches(made.sworn_rank, clause.from_rank):
        return False
    if clause.on_vow is not None and (made.vow is None or not _is_the_vow(made.vow, clause.on_vow, met)):
        return False
    return _is_sworn(game, clause.while_vow, met)


def _held_clauses(game: GameState) -> list[HeldClause]:
    return [HeldClause(held=held, clause=clause) for held in held_abilities(game) for clause in held.clauses]


def clauses_met(game: GameState, made: MoveMade) -> list[HeldClause]:
    return [met for met in _held_clauses(game) if _is_met(game, met, made)]


def _sentences(held: HeldAbility) -> list[str]:
    return _SENTENCE_END.split(plain_text(held.ability.text))


def _terms(game: GameState, met: HeldClause, move: str) -> str:
    sentences = _sentences(met.held)
    name = get_moves(game.setting_id)[move].name
    first = next(i for i, sentence in enumerate(sentences) if name in sentence)
    return " ".join(sentences[first:])


def named_condition(game: GameState, held: HeldAbility) -> str:
    sentences = _sentences(held)
    conditions: list[str] = []
    for clause in held.clauses:
        met = HeldClause(held=held, clause=clause)
        if clause.named and not _is_spent(game, met) and _is_sworn(game, clause.on_vow or clause.while_vow, met):
            names = [get_moves(game.setting_id)[move].name for move in clause.moves]
            conditions.append(next((s for s in sentences if any(name in s for name in names)), sentences[0]))
    return " ".join(conditions)


def marks_of(met_clauses: Sequence[HeldClause]) -> list[str]:
    return [met.held.asset.id for met in met_clauses if met.clause.marks_vow is not None]


def _ends_a_story(clause: AbilityClause) -> bool:
    return any(effect.startswith("end_story") for effects in clause.effects.values() for effect in effects)


def ends_the_story(game: GameState, vow: ProgressTrack) -> bool:
    return any(
        met.clause.on_vow is not None and _is_the_vow(vow, met.clause.on_vow, met) and _ends_a_story(met.clause)
        for met in _held_clauses(game)
    )


def vow_that_would_end_the_story(game: GameState, made: MoveMade) -> ProgressTrack | None:
    return made.vow if any(_ends_a_story(met.clause) for met in clauses_met(game, made)) else None


def marks_on(game: GameState, vow: ProgressTrack) -> list[str]:
    return [known_asset(game, mark).name for mark in vow.marked_by]


def adds_by_abilities(met_clauses: Sequence[HeldClause]) -> int:
    for met in (one for one in met_clauses if one.clause.add):
        log(f"[Ability] {met.held.asset.name}: +{met.clause.add}")
    return sum(met.clause.add for met in met_clauses)


def _has_a_price(met: HeldClause) -> bool:
    return "rerolled" in met.clause.effects


def _shown(roll: RollResult) -> str:
    return f"{roll.d1} vs [{roll.c1},{roll.c2}]"


def _rerolled(roll: RollResult, met: HeldClause, rescore: Callable[[RollResult], RollResult]) -> RollResult | None:
    if met.clause.reroll is None:
        return None
    again = dice_to_reroll(roll, met.clause.reroll, rescore)
    if not any(again):
        return None
    ability = met.held.ability.id
    dice = roll.rerolls[ability] if ability in roll.rerolls else throw_dice()
    d1, c1, c2 = (
        new if rerolled else old for new, old, rerolled in zip(dice, (roll.d1, roll.c1, roll.c2), again, strict=True)
    )
    shown = dataclasses.replace(roll, d1=d1, c1=c1, c2=c2, rerolls={**roll.rerolls, ability: dice})
    return rescore(dataclasses.replace(shown, rerolled_by=[*roll.rerolled_by, ability]))


def dice_by_abilities(
    roll: RollResult,
    met_clauses: Sequence[HeldClause],
    rescore: Callable[[RollResult], RollResult],
) -> RollResult:
    for met in met_clauses:
        if met.clause.automatic is not None:
            log(f"[Ability] {met.held.asset.name}: {roll.move} is an automatic {met.clause.automatic}")
            return dataclasses.replace(roll, result=met.clause.automatic.upper(), match=False)
    for met in met_clauses:
        rerolled = None if _has_a_price(met) else _rerolled(roll, met, rescore)
        if rerolled is not None:
            log(f"[Ability] {met.held.asset.name} rerolls {roll.move}: {_shown(roll)} → {_shown(rerolled)}")
            roll = rerolled
    return roll


@dataclass(frozen=True)
class PricedReroll:
    asset: str
    terms: str
    roll: RollResult


def reroll_at_a_price(
    game: GameState,
    roll: RollResult,
    met_clauses: Sequence[HeldClause],
    rescore: Callable[[RollResult], RollResult],
) -> PricedReroll | None:
    for met in (one for one in met_clauses if _has_a_price(one)):
        rerolled = _rerolled(roll, met, rescore)
        if rerolled is not None:
            log(f"[Ability] {met.held.asset.name} can reroll {roll.move} at a price: {_shown(roll)}")
            return PricedReroll(asset=met.held.asset.name, terms=_terms(game, met, roll.move), roll=rerolled)
    return None


def _apply(game: GameState, met: HeldClause, event: str, outcome: OutcomeResult) -> None:
    effects = met.clause.effects
    if event not in effects:
        return
    log(f"[Ability] {met.held.asset.name} ({event}): {', '.join(effects[event])}")
    applied = apply_effects(game, parse_effects(effects[event]))
    add_consequences(outcome, applied.consequences)
    outcome.follow_up_moves.extend(applied.follow_up_moves)


def apply_roll_effects(
    game: GameState, met_clauses: Sequence[HeldClause], roll: RollResult, outcome: OutcomeResult
) -> None:
    for met in met_clauses:
        _apply(game, met, roll.result.lower(), outcome)
        if met.held.ability.id in roll.rerolled_by:
            _apply(game, met, "rerolled", outcome)


def apply_unrolled_effects(game: GameState, met_clauses: Sequence[HeldClause], outcome: OutcomeResult) -> None:
    for met in met_clauses:
        _apply(game, met, "no_roll", outcome)


def reward_filled_boxes(game: GameState, vow: ProgressTrack, boxes_before: int, outcome: OutcomeResult) -> None:
    for met in _held_clauses(game):
        clause = met.clause
        if clause.boxes is None or clause.on_vow is None or not _is_the_vow(vow, clause.on_vow, met):
            continue
        for _ in range(filled_boxes(vow) // clause.boxes - boxes_before // clause.boxes):
            _apply(game, met, "boxes_filled", outcome)
