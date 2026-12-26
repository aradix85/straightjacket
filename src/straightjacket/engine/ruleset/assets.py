from __future__ import annotations

import re
from typing import TYPE_CHECKING

from straightjacket.engine.ruleset.config import rules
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


def _letters(text: str) -> str:
    return re.sub(r"[^a-z0-9]", "", text.lower())


def asset_id_of(game: GameState, name: str) -> str:
    for rules_file in reversed(load_ruleset(game.setting_id).files):
        for category in rules_file.assets.values():
            for key, asset in category.contents.items():
                if _letters(name) in {_letters(key), _letters(asset.name)}:
                    return key
    return name


def known_asset(game: GameState, asset_id: str) -> Asset:
    data = asset_data(game, asset_id)
    if data is None:
        msg = f"Asset {asset_id!r} is not in setting {game.setting_id!r}"
        raise ValueError(msg)
    return data


def held_assets(game: GameState) -> list[tuple[str, Asset]]:
    taken = [(asset_id, known_asset(game, asset_id)) for asset_id in (*game.paths, *game.assets)]
    return [(asset_id, asset) for asset_id, asset in taken if asset.id not in game.discarded_assets]


def concept(game: GameState) -> str:
    return ", ".join(asset.name for asset_id, asset in held_assets(game) if asset_id in game.paths)


def marked_impacts(game: GameState) -> list[str]:
    of_assets = [asset.id.rsplit("/", 1)[-1] for _asset_id, asset in held_assets(game) if asset.count_as_impact]
    return [*game.impacts, *of_assets]


def enabled_abilities(game: GameState, asset_id: str) -> list[bool]:
    if asset_id in game.asset_abilities:
        return list(game.asset_abilities[asset_id])
    free = rules().abilities_gained_free
    return [ability.enabled or ability.id in free for ability in known_asset(game, asset_id).abilities]


def enable_next_ability(game: GameState, asset_id: str) -> None:
    flags = enabled_abilities(game, asset_id)
    flags[flags.index(False)] = True
    game.asset_abilities[asset_id] = flags
