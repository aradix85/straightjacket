from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from straightjacket.engine.ruleset.config import rules
from straightjacket.engine.ruleset.datasworn import load_ruleset
from straightjacket.engine.ruleset.progress import ranks
from straightjacket.engine.ruleset.stats import stat_descriptions, validate_stats
from straightjacket.engine.ruleset.tracks import swear_background_vow

if TYPE_CHECKING:
    from straightjacket.engine.models import GameState
    from straightjacket.engine.ruleset.datasworn import RulesFile
    from straightjacket.engine.setting.packages import SettingPackage


@dataclass(frozen=True)
class CreationData:
    setting_id: str
    tone: str
    player_name: str
    pronouns: str
    paths: list[str]
    backstory: str
    background_vow: str
    background_vow_rank: str
    vow_subject: str
    stats: dict[str, int]
    assets: list[str]
    truths: dict[str, str]
    wishes: str
    content_lines: str


@dataclass(frozen=True)
class Character:
    stats: dict[str, int]
    paths: list[str]
    concept: str
    assets: list[str]
    background_vow: str
    background_vow_rank: str


def _path_names(paths: list[str], own: RulesFile) -> list[str]:
    names: list[str] = []
    for pid in paths:
        path = own.asset("path", pid)
        if path is None:
            msg = f"Path '{pid}' is not among the paths of '{own.datasworn_id}'"
            raise ValueError(msg)
        names.append(path.name)
    return names


def _validate_assets(assets: list[str], pkg: SettingPackage, own: RulesFile) -> None:
    allowed_cats = set(pkg.creation_flow.starting_asset_categories)
    for asset_id in assets:
        if not any(own.asset(cat, asset_id) for cat in allowed_cats):
            msg = f"Asset '{asset_id}' not in allowed categories: {allowed_cats}"
            raise ValueError(msg)


def _check_choices(paths: list[str], assets: list[str], ruleset_id: str) -> None:
    creation = rules().creation
    for kind, picks, limit in (
        ("paths", paths, creation.max_paths[ruleset_id]),
        ("starting assets", assets, creation.max_starting_assets[ruleset_id]),
    ):
        if len(picks) > limit:
            msg = f"Too many {kind}: {len(picks)} (max {limit})"
            raise ValueError(msg)
    chosen = paths + assets
    if len(set(chosen)) < len(chosen):
        msg = f"An asset is chosen twice: {chosen}"
        raise ValueError(msg)


def make_character(creation: CreationData, pkg: SettingPackage) -> Character:
    validate_stats(creation.stats, pkg.id)
    ruleset = load_ruleset(pkg.id)
    own = ruleset.setting_file
    _check_choices(creation.paths, creation.assets, ruleset.id)
    _validate_assets(creation.assets, pkg, own)
    paths = creation.paths + [asset_id for asset_id in creation.assets if own.asset("path", asset_id) is not None]
    assets = [asset_id for asset_id in creation.assets if asset_id not in paths]
    path_names = _path_names(paths, own)
    if not creation.background_vow:
        msg = "The creation data's background_vow is empty. The background vow becomes the first vow track."
        raise ValueError(msg)
    vow_rank = creation.background_vow_rank
    if vow_rank and vow_rank not in ranks():
        msg = f"Invalid vow rank: '{vow_rank}' (valid: {ranks()})"
        raise ValueError(msg)
    return Character(
        stats={n: creation.stats[n] for n in stat_descriptions(pkg.id)},
        paths=paths,
        concept=", ".join(path_names),
        assets=assets,
        background_vow=creation.background_vow,
        background_vow_rank=vow_rank,
    )


def give_character(game: GameState, character: Character) -> None:
    game.stats = dict(character.stats)
    game.paths = list(character.paths)
    game.character_concept = character.concept
    game.assets = list(character.assets)
    game.background_vow = character.background_vow
    swear_background_vow(game, character.background_vow, character.background_vow_rank)
