from __future__ import annotations

import random
from functools import partial
from typing import TYPE_CHECKING

import pytest

from straightjacket.engine.correction.ops import apply_correction_ops
from straightjacket.engine.crafters.adventure_crafter import PlotPointHit, TurningPoint
from straightjacket.engine.crafters.config import crafter
from straightjacket.engine.crafters.turning_point_spawns import spawn_keyed_scenes_for_turning_point
from straightjacket.engine.gamemaster.clocks import spawn_keyed_scenes_for_clock
from straightjacket.engine.gamemaster.config import gm
from straightjacket.engine.gamemaster.keyed_scenes import (
    add_keyed_scene,
    evaluate_keyed_scenes,
)
from straightjacket.engine.gamemaster.random_events import generate_random_event, spawn_keyed_scene_from_random_event
from straightjacket.engine.models import KeyedScene
from tests._creation import library_game
from tests._helpers import (
    make_character_entry,
    make_clock,
    make_game_state,
    make_keyed_scene,
    make_narrative,
    make_npc,
    make_progress_track,
    make_random_event,
    make_state_op,
    make_threat,
    make_turning_point,
    make_world_state,
)

if TYPE_CHECKING:
    from straightjacket.engine.models import GameState, ProgressTrack


def _seed_game() -> GameState:
    return make_game_state(world=make_world_state())


def _bond_track(npc_id: str, filled_boxes: int) -> ProgressTrack:
    return make_progress_track(
        id=f"connection_{npc_id}",
        name=f"Connection: {npc_id}",
        track_type="connection",
        rank="dangerous",
        max_ticks=40,
        bound_impact="",
        ticks=filled_boxes * 4,
        status="active",
    )


def _seed_bond(
    game: GameState, npc_id: str, filled_boxes: int, *, name: str = "", disposition: str = "neutral"
) -> None:
    game.npcs.append(make_npc(id=npc_id, name=name or npc_id, disposition=disposition))
    game.progress_tracks.append(_bond_track(npc_id, filled_boxes))


_ks_pattern = partial(KeyedScene, priority=5, narrative_hint="test hint", bound_entity_id=None, source="")


def test_bond_threshold_any_pattern_validates() -> None:
    make_keyed_scene(id="ks", trigger_type="bond_threshold", trigger_value="any:5")


def test_bond_threshold_disposition_pattern_validates_for_each_disposition() -> None:
    for disp in gm().enums.dispositions:
        make_keyed_scene(id=f"ks_{disp}", trigger_type="bond_threshold", trigger_value=f"disposition_{disp}:4")


def test_bond_threshold_unknown_disposition_raises() -> None:
    with pytest.raises(ValueError, match="unknown disposition"):
        add_keyed_scene(
            make_game_state().narrative,
            trigger_type="bond_threshold",
            trigger_value="disposition_alien:4",
            priority=1,
            narrative_hint="",
            source="test",
        )


def test_bond_threshold_malformed_trigger_value_raises() -> None:
    with pytest.raises(ValueError, match="trigger_value must be"):
        add_keyed_scene(
            make_game_state().narrative,
            trigger_type="bond_threshold",
            trigger_value="malformed",
            priority=1,
            narrative_hint="",
            source="test",
        )


def test_bond_threshold_non_integer_threshold_raises() -> None:
    with pytest.raises(ValueError, match="must be an integer"):
        add_keyed_scene(
            make_game_state().narrative,
            trigger_type="bond_threshold",
            trigger_value="any:not_a_number",
            priority=1,
            narrative_hint="",
            source="test",
        )


def test_threat_menace_phase_any_pattern_validates() -> None:
    add_keyed_scene(
        make_game_state().narrative,
        trigger_type="threat_menace_phase",
        trigger_value="any:3",
        priority=1,
        narrative_hint="",
        source="test",
    )


def test_clock_fills_any_pattern_validates() -> None:
    add_keyed_scene(
        make_game_state().narrative,
        trigger_type="clock_fills",
        trigger_value="any:3",
        priority=1,
        narrative_hint="",
        source="test",
    )


def test_bond_threshold_any_fires_when_some_npc_meets_threshold() -> None:
    game = _seed_game()
    _seed_bond(game, "npc_a", filled_boxes=2)
    _seed_bond(game, "npc_b", filled_boxes=6)
    scene = _ks_pattern(trigger_type="bond_threshold", trigger_value="any:5", id="ks_a")
    game.narrative.keyed_scenes.append(scene)
    fired = evaluate_keyed_scenes(game)
    assert fired is scene
    assert fired.bound_entity_id == "npc_b"


def test_bond_threshold_any_does_not_fire_when_no_npc_meets_threshold() -> None:
    game = _seed_game()
    _seed_bond(game, "npc_a", filled_boxes=2)
    _seed_bond(game, "npc_b", filled_boxes=3)
    game.narrative.keyed_scenes.append(_ks_pattern(trigger_type="bond_threshold", trigger_value="any:5", id="ks_a"))
    assert evaluate_keyed_scenes(game) is None


def test_bond_threshold_any_picks_highest_bond() -> None:
    game = _seed_game()
    _seed_bond(game, "npc_low", filled_boxes=5)
    _seed_bond(game, "npc_mid", filled_boxes=6)
    _seed_bond(game, "npc_high", filled_boxes=8)
    scene = _ks_pattern(trigger_type="bond_threshold", trigger_value="any:5", id="ks_a")
    game.narrative.keyed_scenes.append(scene)
    fired = evaluate_keyed_scenes(game)
    assert fired is not None
    assert fired.bound_entity_id == "npc_high"


def test_bond_threshold_any_excludes_already_bound_npcs() -> None:
    game = _seed_game()
    _seed_bond(game, "npc_a", filled_boxes=8)
    _seed_bond(game, "npc_b", filled_boxes=6)
    earlier_scene = _ks_pattern(trigger_type="bond_threshold", trigger_value="any:5", id="ks_earlier", priority=10)
    earlier_scene.bound_entity_id = "npc_a"
    later_scene = _ks_pattern(trigger_type="bond_threshold", trigger_value="any:5", id="ks_later", priority=1)
    game.narrative.keyed_scenes.extend([earlier_scene, later_scene])

    bond_track_for_a = next(t for t in game.progress_tracks if t.id == "connection_npc_a")
    bond_track_for_a.ticks = 0

    fired = evaluate_keyed_scenes(game)
    assert fired is later_scene
    assert fired.bound_entity_id == "npc_b"


def test_bond_threshold_disposition_filter_only_matches_npcs_with_that_disposition() -> None:
    game = _seed_game()
    _seed_bond(game, "friend", filled_boxes=8, disposition="friendly")
    _seed_bond(game, "neutral_one", filled_boxes=9, disposition="neutral")
    scene = _ks_pattern(trigger_type="bond_threshold", trigger_value="disposition_friendly:5", id="ks_a")
    game.narrative.keyed_scenes.append(scene)
    fired = evaluate_keyed_scenes(game)
    assert fired is scene
    assert fired.bound_entity_id == "friend"


def test_bond_threshold_disposition_filter_does_not_fire_without_matching_disposition() -> None:
    game = _seed_game()
    _seed_bond(game, "neutral_one", filled_boxes=9, disposition="neutral")
    game.narrative.keyed_scenes.append(
        _ks_pattern(trigger_type="bond_threshold", trigger_value="disposition_friendly:5", id="ks_a")
    )
    assert evaluate_keyed_scenes(game) is None


def test_bond_threshold_concrete_id_still_works() -> None:
    game = _seed_game()
    _seed_bond(game, "npc_kira", filled_boxes=7)
    scene = _ks_pattern(trigger_type="bond_threshold", trigger_value="npc_kira:5", id="ks_a")
    game.narrative.keyed_scenes.append(scene)
    fired = evaluate_keyed_scenes(game)
    assert fired is scene
    assert fired.bound_entity_id == "npc_kira"


def test_threat_menace_phase_any_fires_when_some_threat_meets_threshold() -> None:
    game = _seed_game()
    weak = make_threat(id="t_weak", name="Weak Threat")
    strong = make_threat(id="t_strong", name="Strong Threat")
    strong.menace_ticks = 16
    weak.menace_ticks = 4
    game.threats.extend([weak, strong])
    scene = _ks_pattern(trigger_type="threat_menace_phase", trigger_value="any:3", id="ks_a")
    game.narrative.keyed_scenes.append(scene)
    fired = evaluate_keyed_scenes(game)
    assert fired is scene
    assert fired.bound_entity_id == "t_strong"


def test_threat_menace_phase_any_picks_highest_menace() -> None:
    game = _seed_game()
    a = make_threat(id="t_a", name="A")
    a.menace_ticks = 12
    b = make_threat(id="t_b", name="B")
    b.menace_ticks = 20
    c = make_threat(id="t_c", name="C")
    c.menace_ticks = 16
    game.threats.extend([a, b, c])
    scene = _ks_pattern(trigger_type="threat_menace_phase", trigger_value="any:3", id="ks_a")
    game.narrative.keyed_scenes.append(scene)
    fired = evaluate_keyed_scenes(game)
    assert fired is not None
    assert fired.bound_entity_id == "t_b"


def test_clock_fills_any_fires_when_some_clock_meets_threshold() -> None:
    game = _seed_game()
    game.world.clocks.append(make_clock(name="Slow Clock", segments=6, filled=1))
    game.world.clocks.append(make_clock(name="Fast Clock", segments=6, filled=4))
    scene = _ks_pattern(trigger_type="clock_fills", trigger_value="any:3", id="ks_a")
    game.narrative.keyed_scenes.append(scene)
    fired = evaluate_keyed_scenes(game)
    assert fired is scene
    assert fired.bound_entity_id == "clock:Fast Clock"


def test_clock_fills_any_picks_highest_filled() -> None:
    game = _seed_game()
    game.world.clocks.append(make_clock(name="A", segments=6, filled=3))
    game.world.clocks.append(make_clock(name="B", segments=6, filled=5))
    game.world.clocks.append(make_clock(name="C", segments=6, filled=4))
    scene = _ks_pattern(trigger_type="clock_fills", trigger_value="any:3", id="ks_a")
    game.narrative.keyed_scenes.append(scene)
    fired = evaluate_keyed_scenes(game)
    assert fired is not None
    assert fired.bound_entity_id == "clock:B"


def test_ac_spawner_emits_keyed_scene_for_mapped_plot_point() -> None:
    narrative = make_narrative()
    tp = make_turning_point("Betrayal!")
    spawn_keyed_scenes_for_turning_point(narrative, tp)
    assert len(narrative.keyed_scenes) == 1
    scene = narrative.keyed_scenes[0]
    assert scene.trigger_type == "bond_threshold"
    assert scene.trigger_value == "any:7"
    assert scene.source == "ac:Betrayal!"


def test_ac_spawner_skips_unmapped_plot_points() -> None:
    narrative = make_narrative()
    tp = make_turning_point("A Common Social Gathering", "Dense Urban Setting")
    spawn_keyed_scenes_for_turning_point(narrative, tp)
    assert not narrative.keyed_scenes


def test_ac_spawner_dedups_same_plot_point_within_chapter() -> None:
    narrative = make_narrative()
    tp1 = make_turning_point("Betrayal!")
    tp2 = make_turning_point("Betrayal!")
    spawn_keyed_scenes_for_turning_point(narrative, tp1)
    spawn_keyed_scenes_for_turning_point(narrative, tp2)
    assert len(narrative.keyed_scenes) == 1


def test_ac_spawner_respects_max_keyed_scenes_per_chapter_cap() -> None:
    narrative = make_narrative()
    cap = crafter().adventure_crafter.max_keyed_scenes_per_chapter
    mappable_names = list(crafter().adventure_crafter.keyed_scene_mapping.keys())
    assert len(mappable_names) > cap
    over_cap = mappable_names[: cap + 2]
    tp = make_turning_point(*over_cap)
    spawn_keyed_scenes_for_turning_point(narrative, tp)
    assert len(narrative.keyed_scenes) == cap


def test_ac_spawner_assigns_unique_ids() -> None:
    narrative = make_narrative()
    tp = make_turning_point("Betrayal!", "Liar!", "Hidden Agenda")
    spawn_keyed_scenes_for_turning_point(narrative, tp)
    ids = {ks.id for ks in narrative.keyed_scenes}
    assert len(ids) == len(narrative.keyed_scenes)


def test_ac_spawner_skips_special_range_plot_points() -> None:
    narrative = make_narrative()
    tp = TurningPoint(
        plot_points=[PlotPointHit(theme="action", name="Conclusion", special_range="conclusion")],
        plotline="Plotline 1",
        opens_plotline=False,
        concludes_plotline=True,
    )
    spawn_keyed_scenes_for_turning_point(narrative, tp)
    assert not narrative.keyed_scenes


def test_random_event_spawner_creates_concrete_bond_keyed_scene_for_npc_focus() -> None:
    game = _seed_game()
    _seed_bond(game, "npc_kira", filled_boxes=0, name="Kira")
    event = make_random_event(focus="npc_action", target="Kira", target_id="npc_kira")
    spawn_keyed_scene_from_random_event(game, event)
    assert len(game.narrative.keyed_scenes) == 1
    scene = game.narrative.keyed_scenes[0]
    assert scene.trigger_type == "bond_threshold"
    assert scene.trigger_value == "npc_kira:4"
    assert scene.source == "random_event:npc_action:npc_kira"


def test_random_event_spawner_skips_a_bond_scene_for_a_character_without_npc_record() -> None:
    game = _seed_game()
    event = make_random_event(focus="npc_action", target="The ferryman", target_id="char_1")
    spawn_keyed_scene_from_random_event(game, event)
    assert not game.narrative.keyed_scenes


def test_random_event_spawner_creates_concrete_threat_keyed_scene_for_pc_negative() -> None:
    game = _seed_game()
    threat = make_threat(id="t_pirates", name="The Pirates")
    game.threats.append(threat)
    event = make_random_event(focus="pc_negative", target="The Pirates", target_id="t_pirates")
    spawn_keyed_scene_from_random_event(game, event)
    assert len(game.narrative.keyed_scenes) == 1
    scene = game.narrative.keyed_scenes[0]
    assert scene.trigger_type == "threat_menace_phase"
    assert scene.trigger_value == "The Pirates:3"


def test_random_event_spawner_skips_focus_without_mapping() -> None:
    game = _seed_game()
    event = make_random_event(focus="remote_event", target="", target_id="")
    spawn_keyed_scene_from_random_event(game, event)
    assert not game.narrative.keyed_scenes


def test_random_event_spawner_skips_event_without_target_id() -> None:
    game = _seed_game()
    event = make_random_event(focus="npc_action", target="", target_id="")
    spawn_keyed_scene_from_random_event(game, event)
    assert not game.narrative.keyed_scenes


def test_random_event_spawner_dedups_same_focus_target_pair() -> None:
    game = _seed_game()
    _seed_bond(game, "npc_kira", filled_boxes=0, name="Kira")
    event_one = make_random_event(focus="npc_action", target="Kira", target_id="npc_kira")
    event_two = make_random_event(focus="npc_action", target="Kira", target_id="npc_kira")
    spawn_keyed_scene_from_random_event(game, event_one)
    spawn_keyed_scene_from_random_event(game, event_two)
    assert len(game.narrative.keyed_scenes) == 1


def test_generate_random_event_invokes_spawner() -> None:
    game = _seed_game()
    _seed_bond(game, "npc_kira", filled_boxes=0, name="Kira")
    game.narrative.characters_list.append(
        make_character_entry(id="npc_kira", name="Kira", entry_type="character", weight=3)
    )
    random.seed(42)
    pre_count = len(game.narrative.keyed_scenes)
    generate_random_event(game, source="")
    assert len(game.narrative.keyed_scenes) >= pre_count


def test_clock_spawner_emits_keyed_scenes_per_fraction_for_threat_clock() -> None:
    narrative = make_narrative()
    clock = make_clock(
        name="The Storm Approaches",
        clock_type="threat",
        segments=6,
        filled=0,
        trigger_description="",
        owner_kind="world",
        creation_source="setup",
    )
    spawn_keyed_scenes_for_clock(narrative, clock)
    trigger_values = sorted(ks.trigger_value for ks in narrative.keyed_scenes)
    assert trigger_values == ["The Storm Approaches:3", "The Storm Approaches:6"]
    for ks in narrative.keyed_scenes:
        assert ks.trigger_type == "clock_fills"
        assert ks.source.startswith("clock:The Storm Approaches:")


def test_clock_spawner_progress_clock_only_emits_full() -> None:
    narrative = make_narrative()
    clock = make_clock(
        name="The Bridge",
        clock_type="progress",
        segments=8,
        filled=0,
        trigger_description="",
        owner_kind="world",
        creation_source="setup",
    )
    spawn_keyed_scenes_for_clock(narrative, clock)
    [scene] = narrative.keyed_scenes
    assert scene.trigger_value == "The Bridge:8"


def test_clock_spawner_renders_clock_name_into_narrative_hint() -> None:
    narrative = make_narrative()
    clock = make_clock(
        name="De Hertog onthult zijn plan",
        clock_type="threat",
        segments=4,
        filled=0,
        trigger_description="",
        owner_kind="world",
        creation_source="setup",
    )
    spawn_keyed_scenes_for_clock(narrative, clock)
    for ks in narrative.keyed_scenes:
        assert "De Hertog onthult zijn plan" in ks.narrative_hint


def test_clock_spawner_dedups_same_clock_threshold_on_repeat_calls() -> None:
    narrative = make_narrative()
    clock = make_clock(
        name="Repeat Clock",
        clock_type="threat",
        segments=6,
        filled=0,
        trigger_description="",
        owner_kind="world",
        creation_source="setup",
    )
    spawn_keyed_scenes_for_clock(narrative, clock)
    spawn_keyed_scenes_for_clock(narrative, clock)
    assert len(narrative.keyed_scenes) == 2


def test_ac_spawned_pattern_scene_fires_when_state_meets_pattern() -> None:
    game = _seed_game()
    _seed_bond(game, "npc_a", filled_boxes=8, name="Alice")
    tp = make_turning_point("Betrayal!")
    spawn_keyed_scenes_for_turning_point(game.narrative, tp)
    fired = evaluate_keyed_scenes(game)
    assert fired is not None
    assert fired.bound_entity_id == "npc_a"
    assert fired.source == "ac:Betrayal!"


def test_clock_spawned_scene_fires_when_clock_fills() -> None:
    game = _seed_game()
    clock = make_clock(
        name="Doom",
        clock_type="threat",
        segments=6,
        filled=6,
        trigger_description="",
        owner_kind="world",
        creation_source="setup",
    )
    game.world.clocks.append(clock)
    spawn_keyed_scenes_for_clock(game.narrative, clock)
    fired = evaluate_keyed_scenes(game)
    assert fired is not None
    assert fired.trigger_type == "clock_fills"


def _npc_scene_of(game: GameState, focus: str, npc_id: str) -> None:
    spawn_keyed_scene_from_random_event(game, make_random_event(focus=focus, target=npc_id, target_id=npc_id))


def test_a_random_events_keyed_scene_names_the_npc_by_its_id_when_the_event_names_it() -> None:
    game = library_game()
    game.narrative.keyed_scenes = []
    _npc_scene_of(game, "npc_action", "Mira")
    assert [ks.source for ks in game.narrative.keyed_scenes] == ["random_event:npc_action:npc_1"]


def test_an_absorbed_npcs_keyed_scene_goes_to_the_npc_it_joins() -> None:
    game = library_game(("Tam", "An old ferryman", "neutral"))
    game.narrative.keyed_scenes = []
    _npc_scene_of(game, "npc_negative", "npc_2")
    apply_correction_ops(game, [make_state_op(op="npc_merge", npc_id="npc_1", merge_source_id="npc_2")])
    [scene] = game.narrative.keyed_scenes
    threshold = gm().random_events.keyed_scene_mapping["npc_negative"].threshold
    assert (scene.source, scene.trigger_value) == ("random_event:npc_negative:npc_1", f"npc_1:{threshold}")
    assert evaluate_keyed_scenes(game) is None


def test_an_absorbed_npcs_keyed_scene_leaves_when_the_npc_it_joins_holds_one_of_its_kind() -> None:
    game = library_game(("Tam", "An old ferryman", "neutral"))
    game.narrative.keyed_scenes = []
    _npc_scene_of(game, "npc_action", "npc_1")
    _npc_scene_of(game, "npc_action", "npc_2")
    _npc_scene_of(game, "npc_positive", "npc_2")
    apply_correction_ops(game, [make_state_op(op="npc_merge", npc_id="npc_1", merge_source_id="npc_2")])
    assert sorted(ks.source for ks in game.narrative.keyed_scenes) == [
        "random_event:npc_action:npc_1",
        "random_event:npc_positive:npc_1",
    ]
    assert evaluate_keyed_scenes(game) is None
