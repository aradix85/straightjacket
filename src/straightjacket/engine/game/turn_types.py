from dataclasses import dataclass

from straightjacket.engine.ai.provider_base import AIProvider, NarrationSink
from straightjacket.engine.models import (
    BrainResult,
    ClockEvent,
    ClockFillResult,
    Consequence,
    GameState,
    PlaceRecord,
    RandomEvent,
    ResolvedFact,
    Revelation,
    RollResult,
    SceneSetup,
    ThreatEvent,
    TurnSnapshot,
)
from straightjacket.engine.prompt_shared import PromptScene
from straightjacket.engine.ruleset.abilities import PricedReroll
from straightjacket.engine.ruleset.moves import Move


@dataclass
class SceneContext:
    provider: AIProvider
    game: GameState
    brain: BrainResult
    scene: PromptScene
    revelation: Revelation | None
    facts: list[ResolvedFact]
    summary_label: str
    pending_random_events: list[RandomEvent]
    stream: NarrationSink | None
    narrator_note: str


@dataclass
class DirectorCall:
    narration: str


@dataclass
class RolledTurn:
    roll: RollResult
    brain: BrainResult
    player_words: str
    scene_setup: SceneSetup
    ds_move: Move | None
    random_events: list[RandomEvent]
    facts: list[ResolvedFact]
    narrator_note: str
    label: str
    resume_snapshot: TurnSnapshot


@dataclass
class BurnOffer:
    turn: RolledTurn
    new_result: str
    cost: int


@dataclass
class RerollOffer:
    turn: RolledTurn
    reroll: PricedReroll


@dataclass
class TurnToPlay:
    player_words: str
    scene_setup: SceneSetup
    earlier: TurnSnapshot | None
    earlier_places: list[PlaceRecord]
    narrator_note: str
    label: str


@dataclass
class EndingQuestion:
    vow: str
    brain: BrainResult
    turn: TurnToPlay
    snapshot: TurnSnapshot


Question = BurnOffer | RerollOffer | EndingQuestion


@dataclass
class PlayedTurn:
    narration: str
    question: BurnOffer | RerollOffer | None
    director_call: DirectorCall | None


@dataclass
class ActionResolution:
    position: str
    effect: str
    consequences: list[Consequence]
    clock_events: list[ClockEvent]
    npc_agency: list[str]
    agency_clock_events: list[ClockEvent]
    threat_events: list[ThreatEvent]
    clock_fill_results: list[ClockFillResult]
