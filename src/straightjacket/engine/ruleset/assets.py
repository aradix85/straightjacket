from __future__ import annotations

from typing import TYPE_CHECKING

from straightjacket.engine.ruleset.datasworn import load_ruleset

if TYPE_CHECKING:
    from straightjacket.engine.models import GameState
    from straightjacket.engine.ruleset.datasworn import Asset


def asset_data(game: GameState, asset_id: str) -> Asset | None:
    parts = asset_id.split("/")
    key = parts[-1]
    for rules_file in reversed(load_ruleset(game.setting_id).files):
        categories = [parts[-2]] if len(parts) > 1 else sorted(rules_file.assets)
        for category in categories:
            found = rules_file.asset(category, key)
            if found is not None:
                return found
    return None


def _held_asset(game: GameState, asset_id: str) -> Asset:
    data = asset_data(game, asset_id)
    if data is None:
        msg = f"Held asset {asset_id!r} is not in setting {game.setting_id!r}"
        raise ValueError(msg)
    return data


def held_assets(game: GameState) -> list[tuple[str, Asset]]:
    return [(asset_id, _held_asset(game, asset_id)) for asset_id in (*game.paths, *game.assets)]


def enabled_abilities(game: GameState, asset_id: str) -> list[bool]:
    if asset_id in game.asset_abilities:
        return list(game.asset_abilities[asset_id])
    return [ability.enabled for ability in _held_asset(game, asset_id).abilities]


def enable_next_ability(game: GameState, asset_id: str) -> None:
    flags = enabled_abilities(game, asset_id)
    flags[flags.index(False)] = True
    game.asset_abilities[asset_id] = flags
