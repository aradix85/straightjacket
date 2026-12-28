from __future__ import annotations

import dataclasses
import logging
import random
import shutil
from functools import partial
from types import MappingProxyType
from typing import TYPE_CHECKING, TypedDict, Unpack

import yaml

from straightjacket.engine.ai.provider_base import AICallSpec
from straightjacket.engine.ai.schemas import get_brain_output_schema
from straightjacket.engine.config_loader import PROJECT_ROOT
from straightjacket.engine.crafters.adventure_crafter import PlotPointHit, TurningPoint
from straightjacket.engine.director import new_guidance
from straightjacket.engine.game import new_game_state
from straightjacket.engine.models import (
    BrainResult,
    ChapterSummary,
    CharacterListEntry,
    ClockData,
    CorrectionOp,
    DirectorAnswer,
    InheritanceRollResult,
    KeyedScene,
    MemoryEntry,
    NarrativeState,
    NpcData,
    NpcDetail,
    NpcEdit,
    NpcReflection,
    NpcRename,
    PlotlineEntry,
    PredecessorRecord,
    RandomEvent,
    RollResult,
    SceneLogEntry,
    SceneSetup,
    ThreadEntry,
    ThreatData,
    WorldState,
    consequence,
)
from straightjacket.engine.models_story import Revelation, StoryAct, StoryBlueprint
from straightjacket.engine.prompt_action import build_action_prompt
from straightjacket.engine.prompt_dialog import build_dialog_prompt
from straightjacket.engine.prompt_shared import PromptScene, TurnEvents
from straightjacket.engine.ruleset import move_effects
from straightjacket.engine.ruleset.outcome_result import new_outcome
from straightjacket.engine.ruleset.progress import new_track

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping, Sequence
    from pathlib import Path
    from types import ModuleType

    import pytest

    from straightjacket.engine.ai.provider_base import Message
    from straightjacket.engine.models import (
        ClockFillResult,
        Consequence,
        GameState,
        LocationChange,
        NpcGuidance,
        ProgressTrack,
        ResolvedFact,
        ThreatEvent,
    )
    from straightjacket.engine.ruleset.datasworn import Asset, RulesFile
    from straightjacket.engine.ruleset.outcome_result import OutcomeResult
    from straightjacket.engine.setting.loader import OracleTable
    from straightjacket.engine.tools import ToolDefinition


def json_at(node: object, *path: str | int) -> object:
    for key in path:
        if isinstance(key, int):
            assert isinstance(node, list)
            node = node[key]
        else:
            assert isinstance(node, dict)
            node = node[key]
    return node


def json_object(node: object, *path: str | int) -> dict[str, object]:
    found = json_at(node, *path)
    assert isinstance(found, dict)
    return found


def json_list(node: object, *path: str | int) -> list[object]:
    found = json_at(node, *path)
    assert isinstance(found, list)
    return found


def change_config(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    layer: ModuleType,
    section: str,
    change: Callable[[dict[str, object]], None],
) -> None:
    layer_folder = layer.__name__.split(".")[-2]
    folder = tmp_path / layer_folder
    shutil.copytree(PROJECT_ROOT / layer_folder, folder)
    path = folder / f"{section}.yaml"
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    change(json_object(data, section))
    path.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8")
    monkeypatch.setattr(layer, "_CONFIG_DIR", folder)


def fix_dice(monkeypatch: pytest.MonkeyPatch, *rolls: int) -> None:
    queue = list(rolls)
    real = random.randint
    monkeypatch.setattr(random, "randint", lambda low, high: queue.pop(0) if queue else real(low, high))


def record_price_tables(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    rolled: list[str] = []
    real = move_effects.roll_oracle_result

    def recording(table: OracleTable) -> tuple[list[str], Consequence]:
        rolled.append(table.title)
        return real(table)

    monkeypatch.setattr(move_effects, "roll_oracle_result", recording)
    return rolled


def emit_engine_log(monkeypatch: pytest.MonkeyPatch, *modules: ModuleType) -> None:
    def log(msg: str, level: str = "info") -> None:
        logger = logging.getLogger("rpg_engine")
        logger.handle(
            logger.makeRecord(logger.name, logging.getLevelNamesMapping()[level.upper()], "", 0, msg, (), None)
        )

    for module in modules:
        monkeypatch.setattr(module, "log", log)


def use_users_dir(monkeypatch: pytest.MonkeyPatch, users: Path) -> None:
    for target in (
        "straightjacket.engine.config_loader.USERS_DIR",
        "straightjacket.engine.user_management.USERS_DIR",
    ):
        monkeypatch.setattr(target, users)


class _GameChanges(TypedDict, total=False):
    background_vow: str
    backstory: str
    impacts: list[str]
    npcs: list[NpcData]
    paths: list[str]
    player_name: str
    pronouns: str
    setting_description: str
    setting_genre: str
    setting_tone: str
    stats: dict[str, int]
    truths: dict[str, str]
    world: WorldState


def make_game_state(*, setting_id: str = "starforged", **changes: Unpack[_GameChanges]) -> GameState:
    game = new_game_state(setting_id)
    game.stats = {"edge": 1, "heart": 2, "iron": 1, "shadow": 1, "wits": 2}
    return dataclasses.replace(game, **changes)


def make_narrative() -> NarrativeState:
    return NarrativeState(scene_count=0, story_blueprint=None, director_guidance=new_guidance(), waiting_scene=None)


make_thread = partial(ThreadEntry, thread_type="vow", source="creation", weight=1, linked_track_id=None, active=True)

make_character_entry = partial(CharacterListEntry, entry_type="npc", weight=1, active=True, ac_status="")

make_plotline = partial(PlotlineEntry, status="advancement", turning_point_count=0)

make_keyed_scene = partial(KeyedScene, id="ks_1", priority=1, narrative_hint="", bound_entity_id=None, source="")


def make_turning_point(*plot_point_names: str) -> TurningPoint:
    return TurningPoint(
        plot_points=[PlotPointHit(theme="action", name=name, special_range=None) for name in plot_point_names],
        plotline="Plotline 1",
        opens_plotline=True,
        concludes_plotline=False,
    )


make_npc = partial(
    NpcData,
    disposition="neutral",
    status="active",
    name_rolled=False,
    description="",
    agenda="",
    instinct="",
    arc="",
    last_location="",
    introduced=False,
    importance_accumulator=0,
    last_reflection_scene=0,
    needs_reflection=False,
    gather_count=0,
)


class _KiraChanges(TypedDict, total=False):
    agenda: str
    aliases: list[str]
    description: str
    gather_count: int
    importance_accumulator: int
    instinct: str
    introduced: bool
    last_location: str
    memory: list[MemoryEntry]
    needs_reflection: bool
    status: str


def friendly_kira(**changes: Unpack[_KiraChanges]) -> NpcData:
    return dataclasses.replace(make_npc(id="npc_1", name="Kira", disposition="friendly"), **changes)


make_clock = partial(
    ClockData,
    clock_type="threat",
    segments=6,
    trigger_description="",
    owner_kind="world",
    creation_source="setup",
    filled=0,
    owner_id=None,
    fired=False,
    fired_at_scene=0,
)


class _TrackChanges(TypedDict, total=False):
    bound_impact: str
    id: str
    max_ticks: int
    name: str
    rank: str
    status: str
    ticks: int
    track_type: str


def make_progress_track(**changes: Unpack[_TrackChanges]) -> ProgressTrack:
    track = new_track(track_id="track_test", name="Test Track", track_type="vow", rank="dangerous")
    return dataclasses.replace(track, **changes)


def docks_game(npc: NpcData | None, *, scene: int, bond: int) -> GameState:
    game = make_game_state(player_name="Ash", setting_id="starforged", setting_genre="starforged")
    game.world.current_location = "The Docks"
    game.narrative.scene_count = scene
    if npc is not None:
        game.npcs.append(npc)
        if bond > 0:
            game.progress_tracks.append(
                make_progress_track(
                    id=f"connection_{npc.id}", name=npc.name, track_type="connection", rank="dangerous", ticks=bond * 4
                )
            )
    return game


make_threat = partial(
    ThreatData,
    id="threat_test",
    name="Test Threat",
    category="scheming_leader",
    linked_vow_id=None,
    rank="dangerous",
    max_menace_ticks=40,
    description="",
    creation_source="setup",
    menace_ticks=0,
    status="active",
)

make_memory = partial(
    MemoryEntry,
    scene=1,
    event="",
    emotional_weight="neutral",
    importance=3,
    type="observation",
    tone="",
    tone_key="",
    about_npc=None,
)

make_random_event = partial(
    RandomEvent,
    focus="npc_action",
    meaning_action="Act",
    meaning_subject="Thing",
    source="fate_doublet",
    target="",
    target_id="",
)


class _OutcomeChanges(TypedDict, total=False):
    follow_up_moves: list[str]
    legacy_track: str
    progress_marks: int


def make_outcome(**changes: Unpack[_OutcomeChanges]) -> OutcomeResult:
    return dataclasses.replace(new_outcome(), **changes)


class _BrainChanges(TypedDict, total=False):
    approach: str
    boasts: list[str]
    dialog_only: bool
    location_change: LocationChange | None
    move: str
    player_intent: str
    stat: str
    target_npc: str | None
    target_threat: str | None
    target_track: str | None
    track_name: str | None
    track_rank: str | None


def make_brain_result(**changes: Unpack[_BrainChanges]) -> BrainResult:
    brain = BrainResult(
        move="dialog",
        stat="none",
        approach="",
        target_npc=None,
        dialog_only=False,
        player_intent="",
        world_addition=None,
        location_change=None,
        track_name=None,
        track_rank=None,
        target_track=None,
        target_clock=None,
        target_threat=None,
        bonus_ids=[],
        undetermined_facts=[],
        boasts=[],
    )
    return dataclasses.replace(brain, **changes)


make_world_state = partial(
    WorldState, chaos_factor=5, current_location="", current_scene_context="", time_of_day="", combat_position=""
)

make_scene_setup = partial(SceneSetup, scene_type="expected", interrupt_event=None, narrative_hint="")

make_scene_log_entry = partial(
    SceneLogEntry,
    scene=1,
    scene_type="expected",
    summary="",
    move="dialog",
    result="dialog",
    position="",
    effect="",
    rich_summary="",
    oracle_answer="",
)


def make_chapter_summary(summary: str) -> ChapterSummary:
    return ChapterSummary(chapter=1, title="", summary=summary, unresolved_threads=[])


make_inheritance_roll = partial(InheritanceRollResult, track_name="quests", result="MISS", new_filled_boxes=0)

make_predecessor = partial(
    PredecessorRecord,
    player_name="Aria",
    pronouns="she/her",
    character_concept="",
    background_vow="",
    setting_id="classic",
    chapters_played=1,
    scenes_played=1,
    end_reason="death",
)

make_npc_reflection = partial(
    NpcReflection,
    reflection="Reflection text.",
    tone="",
    tone_key="neutral",
    updated_description="",
    about_npc="",
    agenda="",
    instinct="",
    updated_agenda="",
    updated_arc="",
)

make_npc_detail = partial(NpcDetail, npc_id="npc_1", full_name=None, description=None)

make_npc_rename = partial(NpcRename, npc_id="npc_1", new_name="")


def _prompt_scene(player_words: str, activated_npcs: Sequence[NpcData], scene_setup: SceneSetup | None) -> PromptScene:
    return PromptScene(
        player_words=player_words,
        scene_setup=make_scene_setup() if scene_setup is None else scene_setup,
        activated_npcs=list(activated_npcs),
        mentioned_npcs=[],
    )


def dialog_prompt(
    game: GameState,
    brain: BrainResult,
    *,
    player_words: str = "",
    activated_npcs: Sequence[NpcData] = (),
    scene_setup: SceneSetup | None = None,
    threat_events: Sequence[ThreatEvent] = (),
    clock_fill_results: Sequence[ClockFillResult] = (),
) -> str:
    events = TurnEvents(
        random_events=[],
        threat_events=list(threat_events),
        clock_fill_results=list(clock_fill_results),
        npc_agency=[],
        revelation=None,
    )
    return build_dialog_prompt(
        game,
        brain,
        _prompt_scene(player_words, activated_npcs, scene_setup),
        events,
        result="dialog",
        oracle_answer="",
        consequence_texts=[],
        facts=[],
    )


def brain_schema(move_keys: list[str], **choices: list[str]) -> dict[str, object]:
    lists: dict[str, list[str]] = {
        "stat_names": [],
        "bonus_ids": [],
        "npc_ids": [],
        "track_ids": [],
        "clock_names": [],
        "threat_ids": [],
    }
    return get_brain_output_schema(move_keys=move_keys, **(lists | choices))


def action_prompt(
    game: GameState,
    brain: BrainResult,
    result: str,
    *,
    player_words: str,
    activated_npcs: Sequence[NpcData] = (),
    consequences: Sequence[Consequence] = (),
    consequence_sentences: Sequence[str] = (),
    facts: Sequence[ResolvedFact] = (),
) -> str:
    roll = RollResult(
        d1=3,
        c1=6,
        c2=7,
        stat_name=brain.stat,
        stat_value=2,
        action_score=9,
        result=result,
        move=brain.move,
        match=False,
        thrown=[],
        rerolls={},
        rerolled_by=[],
    )
    events = TurnEvents(random_events=[], threat_events=[], clock_fill_results=[], npc_agency=[], revelation=None)
    return build_action_prompt(
        game,
        brain,
        roll,
        _prompt_scene(player_words, activated_npcs, None),
        events,
        consequences=list(consequences),
        consequence_sentences=consequence_sentences,
        position="risky",
        effect="standard",
        facts=facts,
    )


def weak_hit_prompt(game: GameState, brain: BrainResult, player_words: str) -> str:
    return action_prompt(
        game,
        brain,
        "WEAK_HIT",
        consequences=[consequence("momentum_change", n=1)],
        consequence_sentences=["The tide shifts."],
        player_words=player_words,
    )


def state_op_answer(**given: object) -> dict[str, object]:
    answer = dict.fromkeys(("npc_id", "fields", "split_name", "split_description", "merge_source_id", "value")) | given
    fields = answer["fields"]
    if isinstance(fields, dict):
        answer["fields"] = dict.fromkeys(f.name for f in dataclasses.fields(NpcEdit)) | fields
    return answer


make_npc_edit = partial(
    NpcEdit, name=None, description=None, disposition=None, agenda=None, instinct=None, aliases=None, status=None
)

make_state_op = partial(
    CorrectionOp, npc_id=None, split_name=None, split_description=None, merge_source_id=None, fields=None, value=None
)


class _GuidanceChanges(TypedDict, total=False):
    arc_notes: str
    narrator_guidance: str
    npc_guidance: list[NpcGuidance]
    npc_reflections: dict[str, NpcReflection]
    scene_summary: str


def make_director_guidance(**changes: Unpack[_GuidanceChanges]) -> DirectorAnswer:
    answer = DirectorAnswer(scene_summary="", narrator_guidance="", npc_guidance=[], npc_reflections={}, arc_notes="")
    return dataclasses.replace(answer, **changes)


make_act = partial(StoryAct, phase="setup", title="", goal="", mood="", transition_trigger="")

make_revelation = partial(
    Revelation, id="r1", content="", act_number=1, keyed_scene_source="", dramatic_weight="medium"
)

make_blueprint = partial(
    StoryBlueprint, central_conflict="", antagonist_force="", thematic_thread="", story_complete=False
)


def schema_of(spec: AICallSpec) -> dict[str, object]:
    assert spec.json_schema is not None
    return spec.json_schema


_NO_EXTRA_BODY: Mapping[str, object] = MappingProxyType({})


class _SpecChanges(TypedDict, total=False):
    cached_system_prefix: str | None
    json_schema: dict[str, object] | None
    log_role: str
    messages: list[Message]
    model: str
    system: str
    tools: list[ToolDefinition] | None


def make_ai_call_spec(
    *,
    max_tokens: int = 64,
    max_retries: int = 0,
    temperature: float | None = None,
    top_p: float | None = None,
    extra_body: Mapping[str, object] = _NO_EXTRA_BODY,
    **changes: Unpack[_SpecChanges],
) -> AICallSpec:
    spec = AICallSpec(
        model="test-model",
        system="system text",
        messages=[{"role": "user", "content": "hello"}],
        sampling={
            "max_tokens": max_tokens,
            "max_retries": max_retries,
            "temperature": temperature,
            "top_p": top_p,
            "extra_body": extra_body if isinstance(extra_body, dict) else {},
        },
        json_schema=None,
        tools=None,
        log_role="narrator",
        cached_system_prefix="",
    )
    return dataclasses.replace(spec, **changes)


def every_role(cluster: str) -> dict[str, str]:
    shipped = yaml.safe_load((PROJECT_ROOT / "config.yaml").read_text(encoding="utf-8"))
    return dict.fromkeys(json_object(shipped, "ai", "role_cluster"), cluster)


def config_data(
    *, providers: Mapping[str, object], clusters: Mapping[str, object], role_cluster: Mapping[str, str]
) -> dict[str, object]:
    return {
        "server": {"host": "127.0.0.1", "port": 8081, "stream_narration": True},
        "language": {"narration_language": "English"},
        "ai": {"prompts_dir": "prompts", "providers": providers, "clusters": clusters, "role_cluster": role_cluster},
    }


def known_asset(setting_file: RulesFile, category: str, asset_id: str) -> Asset:
    found = setting_file.asset(category, asset_id)
    assert found is not None
    return found
