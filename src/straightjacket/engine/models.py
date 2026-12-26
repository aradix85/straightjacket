from __future__ import annotations

import copy
from dataclasses import dataclass, field

from straightjacket.engine.logging_util import log
from straightjacket.engine.models_answers import (
    BlueprintVoicing,
    BrainResult,
    CorrectionAnalysis,
    CorrectionOp,
    DeceasedNpc,
    DirectorAnswer,
    FactRequest,
    LocationChange,
    LoreNpc,
    NarratorMetadata,
    NewNpc,
    NpcDetail,
    NpcEdit,
    NpcGuidance,
    NpcReflection,
    NpcRename,
    OpeningMemory,
    OpeningNpc,
    OpeningSetup,
    VoicedAct,
    VoicedRevelation,
)
from straightjacket.engine.models_base import (
    ClockData,
    ClockEvent,
    ClockFillResult,
    Consequence,
    FateResult,
    GeneratedEntity,
    PlaceRecord,
    PlayerPreferences,
    ProgressTrack,
    RandomEvent,
    ResolvedFact,
    Resources,
    SceneSetup,
    ThreatData,
    ThreatEvent,
    WorldState,
    consequence,
    labels_of,
)
from straightjacket.engine.models_npc import MemoryEntry, NpcData
from straightjacket.engine.models_story import (
    BlueprintProgress,
    CampaignSnapshot,
    CampaignState,
    ChapterSummary,
    CharacterListEntry,
    CurrentAct,
    DirectorGuidance,
    InheritanceRollResult,
    KeyedScene,
    NarrationEntry,
    NarrativeSnapshot,
    NarrativeState,
    PlotlineEntry,
    PossibleEnding,
    PredecessorRecord,
    Revelation,
    SceneLogEntry,
    StoryAct,
    StoryBlueprint,
    ThreadEntry,
)
from straightjacket.engine.serialization import SerializableMixin


@dataclass
class RollResult(SerializableMixin):
    d1: int
    c1: int
    c2: int
    stat_name: str
    stat_value: int
    action_score: int
    result: str
    move: str
    match: bool
    thrown: list[int]
    rerolls: dict[str, list[int]]
    rerolled_by: list[str]


@dataclass(kw_only=True)
class TurnSnapshot(SerializableMixin):
    resources: Resources
    world: WorldState
    narrative: NarrativeSnapshot
    campaign: CampaignSnapshot
    npcs: list[NpcData] = field(default_factory=list)
    progress_tracks: list[ProgressTrack] = field(default_factory=list)
    threats: list[ThreatData] = field(default_factory=list)
    impacts: list[str] = field(default_factory=list)
    discarded_assets: list[str] = field(default_factory=list)
    stat_raises: int
    backstory: str
    crisis_mode: bool
    end_reason: str
    post_epilogue_director_done: bool
    player_input: str
    brain: BrainResult | None
    roll: RollResult | None
    narration: str | None
    facts: list[ResolvedFact] = field(default_factory=list)
    scene_setup: SceneSetup | None
    random_events: list[RandomEvent] = field(default_factory=list)
    threat_events: list[ThreatEvent] = field(default_factory=list)
    clock_fill_results: list[ClockFillResult] = field(default_factory=list)
    npc_agency: list[str] = field(default_factory=list)
    revelation: Revelation | None


@dataclass(kw_only=True)
class GameState(SerializableMixin):
    player_name: str
    pronouns: str
    paths: list[str] = field(default_factory=list)
    background_vow: str
    setting_id: str
    setting_genre: str
    setting_tone: str
    setting_description: str

    stats: dict[str, int]
    backstory: str
    assets: list[str] = field(default_factory=list)
    asset_abilities: dict[str, list[bool]] = field(default_factory=dict)
    discarded_assets: list[str] = field(default_factory=list)
    stat_raises: int
    stat_raises_spent: int
    progress_tracks: list[ProgressTrack] = field(default_factory=list)
    threats: list[ThreatData] = field(default_factory=list)
    impacts: list[str] = field(default_factory=list)
    truths: dict[str, str] = field(default_factory=dict)

    resources: Resources
    world: WorldState
    narrative: NarrativeState
    campaign: CampaignState
    preferences: PlayerPreferences

    npcs: list[NpcData] = field(default_factory=list)
    crisis_mode: bool
    end_reason: str

    last_turn_snapshot: TurnSnapshot | None = field(repr=False)
    post_epilogue_director_done: bool = field(repr=False)

    @property
    def game_over(self) -> bool:
        return bool(self.end_reason)

    def snapshot(self) -> TurnSnapshot:
        return TurnSnapshot(
            resources=self.resources.snapshot(),
            world=self.world.snapshot(),
            narrative=self.narrative.snapshot(),
            campaign=self.campaign.snapshot(),
            npcs=copy.deepcopy(self.npcs),
            progress_tracks=copy.deepcopy(self.progress_tracks),
            threats=copy.deepcopy(self.threats),
            impacts=list(self.impacts),
            discarded_assets=list(self.discarded_assets),
            stat_raises=self.stat_raises,
            backstory=self.backstory,
            crisis_mode=self.crisis_mode,
            end_reason=self.end_reason,
            post_epilogue_director_done=self.post_epilogue_director_done,
            player_input="",
            brain=None,
            roll=None,
            narration=None,
            scene_setup=None,
            revelation=None,
        )

    def restore(self, snap: TurnSnapshot) -> None:
        self.resources.restore(snap.resources)
        self.world.restore(snap.world)
        self.narrative.restore(snap.narrative)
        self.campaign.restore(snap.campaign)
        self.npcs = copy.deepcopy(snap.npcs)
        self.progress_tracks = copy.deepcopy(snap.progress_tracks)
        self.threats = copy.deepcopy(snap.threats)
        self.impacts = list(snap.impacts)
        self.discarded_assets = list(snap.discarded_assets)
        self.stat_raises = snap.stat_raises
        self.backstory = snap.backstory
        self.crisis_mode = snap.crisis_mode
        self.end_reason = snap.end_reason
        self.post_epilogue_director_done = snap.post_epilogue_director_done
        meters = " ".join(f"{name}={value}" for name, value in self.resources.meters.items())
        log(f"[GameState] Restored from snapshot: {meters} chaos={self.world.chaos_factor}")


__all__ = [
    "BlueprintProgress",
    "BlueprintVoicing",
    "BrainResult",
    "CampaignSnapshot",
    "CampaignState",
    "ChapterSummary",
    "CharacterListEntry",
    "ClockData",
    "ClockEvent",
    "ClockFillResult",
    "Consequence",
    "CorrectionAnalysis",
    "CorrectionOp",
    "CurrentAct",
    "DeceasedNpc",
    "DirectorAnswer",
    "DirectorGuidance",
    "FactRequest",
    "FateResult",
    "GameState",
    "GeneratedEntity",
    "InheritanceRollResult",
    "KeyedScene",
    "LocationChange",
    "LoreNpc",
    "MemoryEntry",
    "NarrationEntry",
    "NarrativeSnapshot",
    "NarrativeState",
    "NarratorMetadata",
    "NewNpc",
    "NpcData",
    "NpcDetail",
    "NpcEdit",
    "NpcGuidance",
    "NpcReflection",
    "NpcRename",
    "OpeningMemory",
    "OpeningNpc",
    "OpeningSetup",
    "PlaceRecord",
    "PlayerPreferences",
    "PlotlineEntry",
    "PossibleEnding",
    "PredecessorRecord",
    "ProgressTrack",
    "RandomEvent",
    "ResolvedFact",
    "Resources",
    "Revelation",
    "RollResult",
    "SceneLogEntry",
    "SceneSetup",
    "StoryAct",
    "StoryBlueprint",
    "ThreadEntry",
    "ThreatData",
    "ThreatEvent",
    "TurnSnapshot",
    "VoicedAct",
    "VoicedRevelation",
    "WorldState",
    "consequence",
    "labels_of",
]
