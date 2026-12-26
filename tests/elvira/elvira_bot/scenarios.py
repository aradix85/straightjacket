from __future__ import annotations

from typing import TYPE_CHECKING

from straightjacket.engine.ruleset.bond import seal_bond
from straightjacket.engine.ruleset.config import rules
from straightjacket.engine.ruleset.meters import max_momentum
from straightjacket.engine.ruleset.progress import new_track
from straightjacket.engine.ruleset.threats import add_threat
from tests.elvira.elvira_bot.coverage import TARGETS
from tests.elvira.elvira_bot.fixed_results import check_results

if TYPE_CHECKING:
    from straightjacket.engine.models import GameState, NpcData, ProgressTrack
    from tests.elvira.elvira_bot.config import Scenario, ThreatOnVow


def check_expectations(spec: Scenario) -> None:
    unknown = [target for target in spec.expect if target not in TARGETS]
    if unknown:
        msg = f"Unknown coverage targets in scenario: {unknown}"
        raise ValueError(msg)


def _set_resources(game: GameState, resources: dict[str, int | str]) -> list[str]:
    notes = []
    for name, value in resources.items():
        if name not in game.resources.meters:
            msg = f"The scenario sets {name!r}, which is no meter of {game.setting_id}"
            raise KeyError(msg)
        amount = max_momentum(game) if value == "max" else int(value)
        game.resources.meters[name] = amount
        notes.append(f"{name} {amount}")
    return notes


def _near_story_end(game: GameState) -> str:
    blueprint = game.narrative.story_blueprint
    if blueprint is None or len(blueprint.acts) < 2:
        return "no blueprint with two or more acts, so the story end is not prepared"
    final_end = blueprint.acts[-1].scene_range[1]
    entered = {f"act_{index}" for index in range(len(blueprint.acts) - 1)}
    blueprint.triggered_transitions = sorted(set(blueprint.triggered_transitions) | entered)
    game.narrative.scene_count = final_end - 1
    return f"final act entered, scene {final_end - 1} of {final_end}"


def _start_combat(game: GameState) -> str:
    track = new_track(track_id="combat_elvira_scenario", name="Scenario fight", track_type="combat", rank="dangerous")
    game.progress_tracks.append(track)
    game.world.combat_position = "in_control"
    return "combat track opened, position in control"


def _nearly_full_clock(game: GameState) -> str:
    open_clocks = [clock for clock in game.world.clocks if not clock.fired]
    if not open_clocks:
        return "no open clock, so the clock is not prepared"
    clock = open_clocks[0]
    clock.filled = clock.segments - 1
    return f"clock '{clock.name}' at {clock.filled} of {clock.segments}"


def _companion(game: GameState) -> NpcData | None:
    active = [npc for npc in game.npcs if npc.status == "active"]
    return active[0] if active else None


def _keep_one_companion(game: GameState) -> str:
    companion = _companion(game)
    if companion is None:
        return "no active NPC, so no companion is prepared"
    for npc in game.npcs:
        if npc is not companion and npc.status == "active":
            npc.status = "background"
    return f"{companion.name} is the one NPC in play"


def _bond_with_companion(game: GameState) -> str:
    companion = _companion(game)
    if companion is None:
        return "no active NPC, so no bond is prepared"
    seal_bond(game, companion)
    return f"a bond sealed with {companion.name}"


def _first_vow(game: GameState) -> ProgressTrack:
    return next(t for t in game.progress_tracks if t.track_type == "vow" and t.status == "active")


def _vow_near_its_end(game: GameState, boxes: int) -> str:
    vow = _first_vow(game)
    vow.ticks = boxes * rules().progress.ticks_per_box
    return f"the vow '{vow.name}' at {boxes} of {rules().progress.boxes} boxes"


def _vow_to_companion(game: GameState) -> str:
    companion = _companion(game)
    if companion is None:
        return "no active NPC, so the vow is made to no one"
    vow = _first_vow(game)
    vow.vowed_to = companion.id
    return f"the vow '{vow.name}' made to {companion.name}"


def _threat_on_vow(game: GameState, spec: ThreatOnVow) -> str:
    vow = _first_vow(game)
    add_threat(game, spec.origin, "elvira_scenario", None)
    threat = next(t for t in game.threats if t.creation_source == "elvira_scenario")
    threat.linked_vow_id = vow.id
    threat.menace_ticks = {"full": threat.max_menace_ticks, "fresh": 0}[spec.menace]
    return f"a threat against '{vow.name}' at menace {threat.menace_ticks} of {threat.max_menace_ticks}"


def _game_over(game: GameState, reason: str) -> str:
    game.end_reason = reason
    return f"game over ({reason}), a successor waits"


def fixed_result_of_turn(spec: Scenario | None, turn: int) -> str | None:
    results = spec.results if spec is not None and spec.results is not None else []
    return results[turn - 1] if turn <= len(results) else None


def _preparations(game: GameState, spec: Scenario) -> list[str]:
    notes: list[str] = []
    if spec.game_over is not None:
        notes.append(_game_over(game, spec.game_over))
    if spec.story_end:
        notes.append(_near_story_end(game))
    if spec.combat:
        notes.append(_start_combat(game))
    if spec.clock_nearly_full:
        notes.append(_nearly_full_clock(game))
    if spec.companion:
        notes.append(_keep_one_companion(game))
    if spec.bonded:
        notes.append(_bond_with_companion(game))
    if spec.vow_boxes is not None:
        notes.append(_vow_near_its_end(game, spec.vow_boxes))
    if spec.vow_to_companion:
        notes.append(_vow_to_companion(game))
    if spec.threat_on_vow is not None:
        notes.append(_threat_on_vow(game, spec.threat_on_vow))
    return notes


def prepare_scenario(game: GameState, spec: Scenario) -> list[str]:
    check_expectations(spec)
    notes: list[str] = []
    if spec.results is not None:
        check_results(spec.results)
        notes.append(f"results of the first {len(spec.results)} turns fixed: {', '.join(spec.results)}")
    if spec.resources is not None:
        notes += _set_resources(game, spec.resources)
    return notes + _preparations(game, spec)
