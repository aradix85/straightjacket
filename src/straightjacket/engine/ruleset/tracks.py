from __future__ import annotations

import random
import re
from typing import TYPE_CHECKING

from straightjacket.engine.gamemaster.config import gm
from straightjacket.engine.ids import unique_id
from straightjacket.engine.logging_util import log
from straightjacket.engine.models import (
    ThreadEntry,
    ThreatEvent,
    consequence,
)
from straightjacket.engine.ruleset.abilities import (
    MoveMade,
    apply_unrolled_effects,
    clauses_met,
    marks_of,
    reward_filled_boxes,
)
from straightjacket.engine.ruleset.bond import connection_track, connection_track_id
from straightjacket.engine.ruleset.bonuses import bond_of_bonuses
from straightjacket.engine.ruleset.config import rules
from straightjacket.engine.ruleset.datasworn import load_ruleset
from straightjacket.engine.ruleset.impacts import clear_impact
from straightjacket.engine.ruleset.legacy import (
    apply_threat_overcome_bonus,
    mark_legacy,
    shifted_rank,
)
from straightjacket.engine.ruleset.moves import get_moves
from straightjacket.engine.ruleset.outcome_result import move_outcome_config
from straightjacket.engine.ruleset.progress import (
    BACKGROUND_VOW,
    filled_boxes,
    mark_progress,
    menace_boxes,
    menace_total_boxes,
    new_track,
)
from straightjacket.engine.ruleset.suffer import suffer

if TYPE_CHECKING:
    from collections.abc import Callable

    from straightjacket.engine.models import (
        BrainResult,
        ClockData,
        GameState,
        ProgressTrack,
        RollResult,
        ThreatData,
    )
    from straightjacket.engine.ruleset.outcome_result import OutcomeResult


def _slug(name: str) -> str:
    return re.sub(r"\W+", "_", name.lower()).strip("_")


def _started_track_id(track_type: str, name: str) -> str:
    return f"{track_type}_{_slug(name)}"


def start_track(game: GameState, brain: BrainResult, result: str) -> None:
    track_type = rules().track_creating_moves.get(brain.move)
    if not track_type:
        return
    if result not in rules().dice.hit_results and brain.move in rules().tracks_started_on_a_hit:
        log(f"[Track] {brain.move} missed; no {track_type} track")
        return
    if brain.target_track is not None and brain.move in rules().progress_mark_categories:
        log(f"[Track] {brain.move} continues {brain.target_track}; no new {track_type} track")
        return
    if not brain.track_name or not brain.track_rank:
        msg = f"{brain.move} starts a {track_type} track but the Brain named no track name or rank"
        raise ValueError(msg)

    base_id = _new_track_base_id(game, brain, track_type, brain.track_name)
    if base_id is None:
        return
    if any(t.id == base_id and t.status == "active" for t in game.progress_tracks):
        log(f"[Track] {track_type} '{brain.track_name}' is already active; not created again")
        return
    track = _add_track(game, base_id, brain.track_name, track_type, brain.track_rank)
    if track_type == "vow":
        _bind_vow(game, brain, track)


def _new_track_base_id(game: GameState, brain: BrainResult, track_type: str, name: str) -> str | None:
    if track_type != "connection":
        return _started_track_id(track_type, name)
    if brain.target_npc is None:
        log(f"[Track] {brain.move}: its target turned out absent; no connection")
        return None
    if connection_track(game, brain.target_npc) is not None:
        log(f"[Track] {brain.target_npc} is already a connection; not made again")
        return None
    return connection_track_id(brain.target_npc)


def _bind_vow(game: GameState, brain: BrainResult, vow: ProgressTrack) -> None:
    vow.vowed_to = bond_of_bonuses(game, brain.bonus_ids)
    vow.marked_by = marks_of(clauses_met(game, move_made(game, brain)))
    if vow.marked_by:
        log(f"[Ability] The vow '{vow.name}' takes the mark of {', '.join(vow.marked_by)}")
    if brain.target_threat is not None:
        threat = next(t for t in game.threats if t.id == brain.target_threat)
        threat.linked_vow_id = vow.id
        log(f"[Threat] '{threat.name}' now has the vow '{vow.name}' sworn against it")


def _add_track(game: GameState, base_id: str, name: str, track_type: str, rank: str) -> ProgressTrack:
    track_id = unique_id(base_id, {t.id for t in game.progress_tracks})
    track = new_track(track_id=track_id, name=name, track_type=track_type, rank=rank)
    game.progress_tracks.append(track)
    log(f"[Track] Created {track_type} track: {name} ({rank}), id={track_id}")

    if track_type == "vow":
        thread_id = unique_id(f"thread_{_slug(name)}", {t.id for t in game.narrative.threads})
        game.narrative.threads.append(_vow_thread(thread_id, track, "vow"))
        log(f"[Track] Created linked thread for vow: {name}")
    return track


def _vow_thread(thread_id: str, vow: ProgressTrack, source: str) -> ThreadEntry:
    return ThreadEntry(
        id=thread_id,
        name=vow.name,
        thread_type="vow",
        source=source,
        weight=gm().random_events.seeded_list_weight,
        linked_track_id=vow.id,
        active=True,
    )


def swear_background_vow(game: GameState, vow_text: str, rank: str) -> None:
    vow_rank = rank or rules().creation.background_vow_default_rank
    track = new_track(track_id=BACKGROUND_VOW, name=vow_text, track_type="vow", rank=vow_rank)
    game.progress_tracks.append(track)
    game.narrative.threads.append(_vow_thread("thread_background_vow", track, "creation"))
    log(f"[Track] Background vow track: rank={vow_rank}, thread seeded")


def start_bound_vow(game: GameState, name: str, rank: str, impact: str) -> ProgressTrack:
    vow = _add_track(game, f"vow_{_slug(name)}", name, "vow", rank)
    vow.bound_impact = impact
    return vow


def forsake_vow(game: GameState, vow: ProgressTrack, result: OutcomeResult) -> None:
    cfg = rules().suffer.forsake_vow
    by_rank = cfg.cost_by_rank[load_ruleset(game.setting_id).id]
    met = clauses_met(game, MoveMade(move=cfg.move, named=(), vow=vow, sworn_rank=None))
    complete_track(game, vow.id, "failed")
    result.consequences.append(consequence("forsake_vow", vow=vow.name))
    suffer(game, cfg.meter, by_rank[vow.rank] if by_rank is not None else cfg.cost, result)
    apply_unrolled_effects(game, met, result)


def _keep_one_box(track: ProgressTrack) -> int:
    return min(track.ticks, rules().progress.ticks_per_box)


def _clear_lowest_die(track: ProgressTrack) -> int:
    die = rules().dice.challenge_die
    lowest = min(random.randint(1, die), random.randint(1, die))
    return max(0, track.ticks - lowest * rules().progress.ticks_per_box)


_RECOMMIT_RULES: dict[str, Callable[[ProgressTrack], int]] = {
    "keep_one_box": _keep_one_box,
    "clear_lowest_die": _clear_lowest_die,
}


def recommit_track(track: ProgressTrack, rule: str, result: OutcomeResult) -> None:
    track.ticks = _RECOMMIT_RULES[rule](track)
    higher = shifted_rank(track.rank, 1)
    if higher is not None:
        track.rank = higher
    result.consequences.append(consequence("recommit", track=track.name))
    log(f"[Track] Recommitted to {track.name}: {filled_boxes(track)} boxes, rank {track.rank}")


def resolve_progress_roll(game: GameState, roll: RollResult, track: ProgressTrack, outcome: OutcomeResult) -> None:
    if roll.result in rules().dice.hit_results:
        bonded = track.track_type in rules().tracks_bonded_on_a_hit
        complete_track(game, track.id, "bonded" if bonded else "completed")
        return
    cfg = move_outcome_config(game, roll.move)
    if cfg.recommit_on_miss is not None:
        recommit_track(track, cfg.recommit_on_miss, outcome)
    else:
        complete_track(game, track.id, "failed")


def apply_progress_and_legacy(
    game: GameState,
    outcome: OutcomeResult,
    brain: BrainResult,
    rolled_track: ProgressTrack | None,
) -> None:
    if outcome.progress_marks > 0:
        _mark_move_progress(game, outcome, brain)
    if outcome.legacy_track:
        _mark_legacy_reward(game, outcome, brain, rolled_track)
    if outcome.experience_rank_shift is not None:
        _gain_experience(game, outcome.experience_rank_shift, brain, rolled_track)


def _mark_move_progress(game: GameState, outcome: OutcomeResult, brain: BrainResult) -> None:
    track_category = rules().progress_mark_categories[brain.move]
    started = rules().track_creating_moves.get(brain.move)
    target = brain.target_track
    if started and target is None:
        if not brain.track_name:
            msg = f"{brain.move} marks progress on a new track but the Brain named no track"
            raise ValueError(msg)
        target = _started_track_id(started, brain.track_name)
    track = find_progress_track(game, track_category, target)
    boxes_before = filled_boxes(track)
    for _ in range(outcome.progress_marks):
        added = mark_progress(track)
        if added:
            log(f"[Track] {track.name}: +{added} ticks ({filled_boxes(track)}/{rules().progress.boxes} boxes)")
    reward_filled_boxes(game, track, boxes_before, outcome)


def _mark_legacy_reward(
    game: GameState, outcome: OutcomeResult, brain: BrainResult, rolled_track: ProgressTrack | None
) -> None:
    if rolled_track is None:
        msg = f"{brain.move}: a legacy reward by rank needs the progress track that was rolled"
        raise ValueError(msg)
    rank = shifted_rank(rolled_track.rank, outcome.legacy_rank_shift)
    if rank is not None:
        mark_legacy(game, outcome.legacy_track, source_rank=rank)


def _gain_experience(game: GameState, rank_shift: int, brain: BrainResult, rolled_track: ProgressTrack | None) -> None:
    if rolled_track is None:
        msg = f"{brain.move}: experience by rank needs the progress track that was rolled"
        raise ValueError(msg)
    rank = shifted_rank(rolled_track.rank, rank_shift)
    gained = rules().legacy.experience_by_rank[rank] if rank is not None else 0
    game.campaign.xp += gained
    log(f"[Legacy] Experience +{gained} for a {rolled_track.rank} vow (total {game.campaign.xp})")


def active_tracks(game: GameState) -> list[ProgressTrack]:
    return [t for t in game.progress_tracks if t.status == "active"]


def _vows(game: GameState, status: str) -> list[str]:
    return [t.name for t in game.progress_tracks if t.track_type == "vow" and t.status == status]


def vow_record(game: GameState) -> tuple[list[str], list[str], list[str]]:
    return _vows(game, "completed"), _vows(game, "failed"), _vows(game, "active")


def is_vow_thread(thread: ThreadEntry) -> bool:
    return thread.thread_type == "vow"


def track_category_of_move(game: GameState, move: str) -> str | None:
    ds_move = get_moves(game.setting_id).get(move)
    if ds_move is not None and ds_move.is_progress_roll:
        return ds_move.track_category
    return rules().progress_mark_categories.get(move)


def vow_acted_on(game: GameState, move: str, target_track: str | None) -> ProgressTrack | None:
    category = track_category_of_move(game, move)
    if category is None or rules().track_types_by_category[category] != "vow":
        return None
    if target_track is not None:
        return next(t for t in game.progress_tracks if t.id == target_track)
    vows = [t for t in game.progress_tracks if t.track_type == "vow" and t.status == "active"]
    return vows[0] if len(vows) == 1 else None


def move_made(game: GameState, brain: BrainResult) -> MoveMade:
    vow = vow_acted_on(game, brain.move, brain.target_track)
    return MoveMade(move=brain.move, named=brain.bonus_ids, vow=vow, sworn_rank=brain.track_rank)


def find_progress_track(game: GameState, track_category: str, target_track: str | None) -> ProgressTrack:
    track_type = rules().track_types_by_category[track_category]
    candidates = [t for t in game.progress_tracks if t.track_type == track_type and t.status == "active"]

    if target_track is not None:
        track = next((t for t in candidates if t.id == target_track), None)
        if track is None:
            msg = f"Target track {target_track!r} is not an active {track_type} track"
            raise ValueError(msg)
        return track

    if len(candidates) == 1:
        return candidates[0]

    if not candidates:
        msg = f"No active {track_type} track"
        raise ValueError(msg)
    names = ", ".join(t.name for t in candidates)
    msg = f"Multiple active {track_type} tracks: {names}. Brain must set target_track."
    raise ValueError(msg)


def complete_track(game: GameState, track_id: str, outcome: str) -> None:
    track = next((t for t in game.progress_tracks if t.id == track_id), None)
    if track is None:
        msg = f"complete_track: no progress track with id {track_id!r}"
        raise KeyError(msg)
    track.status = outcome
    log(f"[Track] {track.name} ({track.track_type}) → {outcome}")

    if track.track_type == "combat" and game.world.combat_position:
        game.world.combat_position = ""
        log("[Track] Combat ended: cleared combat_position")

    if track.track_type == "vow":
        if track.bound_impact and outcome == "completed":
            clear_impact(game, track.bound_impact)

        for thread in game.narrative.threads:
            if thread.linked_track_id == track_id:
                thread.active = False
                log(f"[Track] Linked thread '{thread.name}' deactivated")
                break

        for threat in game.threats:
            if threat.linked_vow_id == track_id and threat.status == "active":
                threat.status = "overcome" if outcome == "completed" else "resolved"
                log(f"[Track] Linked threat '{threat.name}' → {threat.status}")

                if threat.status == "overcome":
                    apply_threat_overcome_bonus(game, threat)
                    _tell_overcome_under_pressure(game, threat)


def _tell_overcome_under_pressure(game: GameState, threat: ThreatData) -> None:
    if menace_boxes(threat) / menace_total_boxes(threat) < rules().threats.menace_high_threshold:
        return
    game.world.pending_threat_events.append(
        ThreatEvent(
            threat_id=threat.id,
            threat_name=threat.name,
            menace_full=False,
            source="overcome_under_pressure",
            development="",
        )
    )


def complete_track_of_clock(game: GameState, clock: ClockData) -> None:
    if clock.clock_type != "progress":
        return
    for track in game.progress_tracks:
        if track.name == clock.name and track.status == "active":
            complete_track(game, track.id, "completed")
            log(f"[ClockFill] linked progress track '{track.name}' completed")
            return
