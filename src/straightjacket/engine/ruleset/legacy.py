from __future__ import annotations

from typing import TYPE_CHECKING

from straightjacket.engine.logging_util import log
from straightjacket.engine.models import CampaignState
from straightjacket.engine.ruleset.assets import asset_data, enable_next_ability, enabled_abilities, held_assets
from straightjacket.engine.ruleset.config import rules
from straightjacket.engine.ruleset.datasworn import load_ruleset
from straightjacket.engine.ruleset.meters import cap_momentum
from straightjacket.engine.ruleset.progress import filled_boxes, new_track, ranks
from straightjacket.engine.serialization import read_key, read_optional_key
from straightjacket.i18n import t

if TYPE_CHECKING:
    from straightjacket.engine.models import GameState, ProgressTrack, ThreatData
    from straightjacket.engine.ruleset.datasworn import Asset


def _legacy_tracks_earning_experience(setting_id: str) -> dict[str, bool]:
    experience_tag = rules().legacy.experience_tag
    tracks: dict[str, bool] = {}
    for rules_file in load_ruleset(setting_id).files:
        for key, raw in rules_file.rule("special_tracks").items():
            where = f"{rules_file.datasworn_id}.rules.special_tracks.{key}"
            label = read_key(raw, "label", str, where)
            if not read_key(raw, "optional", bool, where) and label not in tracks:
                tags = read_optional_key(raw, "tags", dict, where) or {}
                tracks[label] = any(
                    read_optional_key(package_tags, experience_tag, bool, where) is True
                    for package_tags in tags.values()
                )
    return tracks


def _legacy_track(name: str) -> ProgressTrack:
    return new_track(
        track_id=f"legacy_{name}",
        name=t(f"status.legacy_name_{name}"),
        track_type="legacy",
        rank=rules().legacy.starting_rank,
    )


def new_campaign(setting_id: str) -> CampaignState:
    return CampaignState(
        chapter_number=1,
        epilogue_dismissed=False,
        pending_succession=False,
        xp=0,
        xp_spent=0,
        legacy={name: _legacy_track(name) for name in _legacy_tracks_earning_experience(setting_id)},
    )


def shifted_rank(rank: str, shift: int) -> str | None:
    ordered = ranks()
    index = ordered.index(rank) + shift
    return ordered[index] if 0 <= index < len(ordered) else None


def mark_legacy(game: GameState, track_name: str, source_rank: str) -> None:
    mark_legacy_ticks(game, track_name, rules().legacy.ticks_by_rank[source_rank])


def mark_legacy_ticks(game: GameState, track_name: str, ticks: int) -> None:
    track = game.campaign.legacy[track_name]
    cfg = rules().legacy
    earns = _legacy_tracks_earning_experience(game.setting_id)[track_name]
    xp_gained = 0
    for _ in range(ticks):
        boxes_before = filled_boxes(track)
        track.ticks += 1
        if earns and filled_boxes(track) > boxes_before:
            xp_gained += cfg.xp_per_box if track.completions == 0 else cfg.xp_per_box_after_clear
        if track.ticks >= track.max_ticks:
            track.ticks = 0
            track.completions += 1
            log(f"[Legacy] {track_name} filled and cleared (completion {track.completions})")
    if xp_gained > 0:
        game.campaign.xp += xp_gained
    log(
        f"[Legacy] {track_name} +{ticks} ticks ({filled_boxes(track)} boxes, completions {track.completions}), "
        f"+{xp_gained} XP (total {game.campaign.xp})"
    )


def apply_threat_overcome_bonus(game: GameState, threat: ThreatData) -> None:
    cfg = rules().legacy
    ratio = threat.menace_ticks / threat.max_menace_ticks
    if ratio < cfg.threat_overcome_threshold:
        return
    game.campaign.xp += cfg.threat_overcome_bonus
    log(
        f"[Legacy] Threat '{threat.name}' overcome at menace {ratio:.0%} "
        f"→ +{cfg.threat_overcome_bonus} XP (total {game.campaign.xp})"
    )


def advance_cost(kind: str) -> int:
    cfg = rules().legacy
    if kind == "upgrade":
        return cfg.asset_upgrade_cost
    if kind == "new":
        return cfg.new_asset_cost
    msg = f"Unknown advance: {kind!r}. Valid: 'upgrade', 'new'"
    raise ValueError(msg)


def _held_id(game: GameState, data: Asset) -> str | None:
    return next((asset_id for asset_id, held in held_assets(game) if held.id == data.id), None)


def _refused_advance(game: GameState, data: Asset, held_id: str | None, kind: str) -> str | None:
    if data.id in game.discarded_assets:
        return "discarded"
    if kind == "new":
        return None if held_id is None else "held"
    if held_id is None:
        return "not_held"
    return "fully_upgraded" if all(enabled_abilities(game, held_id)) else None


def advance_asset(game: GameState, asset_id: str, kind: str) -> str | None:
    cost = advance_cost(kind)
    data = asset_data(game, asset_id)
    if data is None:
        return "unknown"
    held_id = _held_id(game, data)
    refusal = _refused_advance(game, data, held_id, kind)
    if refusal is not None:
        return refusal
    if game.campaign.xp_available < cost:
        return "insufficient"
    if held_id is None:
        game.assets.append(asset_id)
        cap_momentum(game)
    else:
        enable_next_ability(game, held_id)
    game.campaign.xp_spent += cost
    log(f"[Legacy] {kind} '{asset_id}' for {cost} XP (available {game.campaign.xp_available})")
    return None


def may_raise_a_stat(game: GameState) -> bool:
    return game.stat_raises > game.stat_raises_spent


def raise_stat(game: GameState, stat: str) -> str | None:
    if stat not in game.stats:
        return "unknown_stat"
    if not may_raise_a_stat(game):
        return "no_raise"
    game.stats[stat] += 1
    game.stat_raises_spent += 1
    log(f"[Legacy] {stat} raised to {game.stats[stat]}")
    return None
