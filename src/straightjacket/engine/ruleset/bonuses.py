from __future__ import annotations

import re
from dataclasses import dataclass
from typing import TYPE_CHECKING

from straightjacket.engine.logging_util import log
from straightjacket.engine.prompt_loader import get_prompt
from straightjacket.engine.ruleset.abilities import held_abilities, named_condition
from straightjacket.engine.ruleset.bond import connection_track, is_bonded
from straightjacket.engine.ruleset.config import rules
from straightjacket.engine.ruleset.datasworn import load_ruleset
from straightjacket.engine.setting.oracle_rolls import plain_text
from straightjacket.engine.xml_utils import xe as _xe

if TYPE_CHECKING:
    from collections.abc import Sequence

    from straightjacket.engine.models import GameState
    from straightjacket.engine.ruleset.abilities import HeldAbility

_CONNECTION = "connection:"
_ADD = re.compile(r"\badd \+(\d)", re.IGNORECASE)
_MOMENTUM_ON_HIT = re.compile(r"add \+\d and take \+(\d) momentum on a hit", re.IGNORECASE)


@dataclass(frozen=True)
class RollBonus:
    id: str
    giver: str
    source: str
    condition: str
    add: int
    momentum_on_hit: int


def _bonus_of_ability(game: GameState, held: HeldAbility) -> RollBonus | None:
    text = plain_text(held.ability.text)
    add = None if held.clauses else _ADD.search(text)
    momentum = _MOMENTUM_ON_HIT.search(text)
    condition = named_condition(game, held) if held.clauses else text[: rules().roll_bonuses.condition_chars]
    if not condition or (add is None and not held.clauses):
        return None
    return RollBonus(
        id=held.option_id,
        giver=held.asset.id,
        source=held.asset.name,
        condition=condition,
        add=int(add.group(1)) if add else 0,
        momentum_on_hit=int(momentum.group(1)) if add and momentum else 0,
    )


def roll_bonuses(game: GameState) -> list[RollBonus]:
    options = [bonus for held in held_abilities(game) if (bonus := _bonus_of_ability(game, held)) is not None]
    aid = rules().roll_bonuses.connection_aid[load_ruleset(game.setting_id).id]
    options.extend(
        RollBonus(
            id=f"{_CONNECTION}{track.id.removeprefix('connection_')}",
            giver=_CONNECTION,
            source=track.name,
            condition=aid.condition.format(name=track.name),
            add=aid.bonded_add if track.status == "bonded" else aid.add,
            momentum_on_hit=aid.momentum_on_hit,
        )
        for track in game.progress_tracks
        if track.track_type == "connection" and track.status in {"active", "bonded"}
    )
    return options


def chosen_bonuses(game: GameState, bonus_ids: Sequence[str]) -> list[RollBonus]:
    best: dict[str, RollBonus] = {}
    for option in roll_bonuses(game):
        if option.id in bonus_ids and (option.giver not in best or option.add > best[option.giver].add):
            best[option.giver] = option
    return list(best.values())


def adds_of(game: GameState, bonus_ids: Sequence[str]) -> int:
    chosen = chosen_bonuses(game, bonus_ids)
    for option in (one for one in chosen if one.add):
        log(f"[Bonus] {option.source}: +{option.add}")
    return sum(option.add for option in chosen)


def bond_of_bonuses(game: GameState, bonus_ids: Sequence[str]) -> str | None:
    for bonus_id in bonus_ids:
        npc_id = bonus_id.removeprefix(_CONNECTION)
        track = connection_track(game, npc_id) if bonus_id.startswith(_CONNECTION) else None
        if track is not None and is_bonded(track):
            return npc_id
    return None


def bonus_block(game: GameState) -> str:
    options = roll_bonuses(game)
    if not options:
        return ""
    lines = "\n".join(
        get_prompt("brain_bonus_line", id=option.id, source=_xe(option.source), condition=_xe(option.condition))
        for option in options
    )
    return get_prompt("brain_bonuses_wrapper", lines=lines)
