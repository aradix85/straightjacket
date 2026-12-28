from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from straightjacket.engine.models import ClockEvent, StoryAct
    from tests.elvira.elvira_bot.config import ElviraConfig


@dataclass
class RollRecord:
    stat: str = ""
    d1: int = 0
    total: int = 0
    c1: int = 0
    c2: int = 0
    result: str = ""
    match: bool = False


@dataclass
class StateSnapshot:
    meters: dict[str, int] = field(default_factory=dict)
    chaos: int = 0
    scene: int = 0
    location: str = ""
    time_of_day: str = ""
    scene_context: str = ""
    active_threads: int = 0
    active_characters: int = 0
    active_progress_tracks: int = 0
    combat_position: str = ""


@dataclass
class NpcSnapshot:
    id: str = ""
    name: str = ""
    status: str = ""
    disposition: str = ""
    agenda: str = ""
    instinct: str = ""
    arc: str = ""
    memory_count: int = 0
    last_memory: str = ""
    last_location: str = ""
    importance_accumulator: int = 0
    needs_reflection: bool = False
    aliases: list[str] = field(default_factory=list)


@dataclass
class ClockSnapshot:
    name: str = ""
    clock_type: str = ""
    filled: int = 0
    segments: int = 0
    owner_kind: str = ""
    owner_id: str | None = None
    fired: bool = False


@dataclass
class BrainRecord:
    move: str = ""
    stat: str = ""
    target_npc: str = ""
    approach: str = ""
    player_intent: str = ""
    dialog_only: bool = False


@dataclass
class EngineLogRecord:
    summary: str = ""
    move: str = ""
    result: str = ""
    scene_type: str = "expected"
    consequences: list[str] = field(default_factory=list)
    clock_events: list[ClockEvent] = field(default_factory=list)
    position: str = ""
    effect: str = ""


@dataclass(frozen=True)
class TokenUse:
    role: str
    input: int
    output: int


@dataclass(frozen=True)
class Verdict:
    scores: dict[str, int]
    overall: int
    weakness: str
    revelation_conveyed: bool | None


@dataclass(frozen=True)
class ReflectionRecord:
    npc: str
    tone: str
    text: str


@dataclass(frozen=True)
class GuidanceRecord:
    narrator_guidance: str
    arc_notes: str
    npc_guidance: dict[str, str]
    scene_summary: str
    reflections: list[ReflectionRecord]


@dataclass
class StoryArcRecord:
    phase: str = ""
    title: str = ""
    goal: str = ""
    mood: str = ""
    story_complete: bool = False


@dataclass
class TurnRecord:
    turn: int = 0
    chapter: int = 0
    scene: int = 0
    location: str = ""
    action: str = ""
    narration: str = ""
    roll: RollRecord | None = None
    brain: BrainRecord | None = None
    burn_offered: str = ""
    burn_taken: bool = False
    burn_error: str = ""
    question: str = ""
    question_error: str = ""
    taken_back: bool = False
    director_ran: bool = False
    director_error: str = ""
    director_guidance: GuidanceRecord | None = None
    state_after: StateSnapshot = field(default_factory=StateSnapshot)
    npcs: list[NpcSnapshot] = field(default_factory=list)
    clocks: list[ClockSnapshot] = field(default_factory=list)
    engine_log: EngineLogRecord | None = None
    story_arc: StoryArcRecord | None = None
    violations: list[str] = field(default_factory=list)
    narration_quality: list[str] = field(default_factory=list)
    spatial_issues: list[str] = field(default_factory=list)
    token_usage: list[TokenUse] = field(default_factory=list)
    is_correction: bool = False
    error: str = ""
    rolled_back: bool = False
    turn_secs: float = 0.0
    stream_first_sentence_secs: float | None = None
    stream_sentences: int = 0
    stream_complete: bool | None = None
    stream_matches: bool | None = None
    judge: Verdict | None = None
    judge_error: str = ""
    revelation: str = ""
    engine_events: list[str] = field(default_factory=list)
    engine_warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, object]:
        return {k: v for k, v in asdict(self).items() if v is not None and v not in ("", [], {})}

    def to_compact_dict(self) -> dict[str, object]:
        d: dict[str, object] = {"turn": self.turn, "scene": self.scene}
        if self.engine_log is not None:
            d["result"] = self.engine_log.result
            d["move"] = self.engine_log.move
        if self.roll and self.roll.match:
            d["match"] = True
        d["action"] = self.action[:80]
        sa = self.state_after
        d["state"] = " ".join([*(f"{name} {value}" for name, value in sa.meters.items()), f"chaos {sa.chaos}"])
        log = self.engine_log
        d |= _present(
            consequences=log.consequences if log else [],
            clock_events=[e.clock for e in log.clock_events] if log else [],
        )
        if self.story_arc:
            d["phase"] = self.story_arc.phase
            d |= _present(complete=self.story_arc.story_complete)
        d |= _present(
            director=self.director_ran,
            invariant_violations=self.violations,
            quality_issues=self.narration_quality,
            spatial_issues=self.spatial_issues,
            error=self.error,
            burn=f"{self.burn_offered}->{'taken' if self.burn_taken else 'skip'}" if self.burn_offered else "",
            question=self.question,
        )
        d["narration"] = self.narration
        d |= _present(
            npcs=[f"{n.name} ({n.status}, {n.disposition})" for n in self.npcs],
            judge=asdict(self.judge) if self.judge else self.judge_error,
            revelation=self.revelation,
        )
        if self.stream_complete is not None:
            d["stream"] = {
                "first_sentence_secs": self.stream_first_sentence_secs,
                "sentences": self.stream_sentences,
                "complete": self.stream_complete,
                "matches": self.stream_matches,
            }
        d |= _present(
            events=self.engine_events,
            engine_warnings=self.engine_warnings,
            correction=self.is_correction,
            tokens=[asdict(t) for t in self.token_usage],
        )
        return d


def _present(**fields: object) -> dict[str, object]:
    return {key: value for key, value in fields.items() if value}


@dataclass
class ChapterRecord:
    chapter: int = 0
    turns_played: int = 0
    ended_reason: str = "unknown"


@dataclass(frozen=True)
class CharacterRecord:
    name: str
    concept: str
    setting: str


@dataclass(frozen=True)
class BlueprintRecord:
    central_conflict: str
    thematic_thread: str
    acts: list[StoryAct]


@dataclass(frozen=True)
class QualitySummary:
    narration_quality_total: int
    spatial_issues_total: int
    chapter_continuity_total: int
    correction_tests_total: int
    correction_tests_failed: int
    top_quality_issues: list[tuple[str, int]]


@dataclass
class RoleTokens:
    calls: int
    input: int
    output: int


@dataclass(frozen=True)
class TokenSummary:
    total_input: int
    total_output: int
    total: int
    by_role: dict[str, RoleTokens]


@dataclass(frozen=True)
class CorrectionTest:
    turn: int
    correction: str
    success: bool
    error: str
    violations: list[str]
    quality_issues: list[str]


@dataclass(frozen=True)
class BurnStats:
    offered: int
    taken: int
    failed: int


@dataclass(frozen=True)
class CoverageSummary:
    counts: dict[str, int]
    missing: list[str]


@dataclass(frozen=True)
class SuccessionRecord:
    new_character: str
    error: str


@dataclass
class ScenarioRecord:
    name: str
    prepared: list[str]
    expect: list[str]
    reached: list[str]
    missed: list[str]


@dataclass
class SessionLog:
    config: ElviraConfig
    style: str = ""
    engine_version: str = ""
    character: CharacterRecord | None = None
    story_blueprint: BlueprintRecord | None = None
    chapters: list[ChapterRecord] = field(default_factory=list)
    turns: list[TurnRecord] = field(default_factory=list)
    violations: list[str] = field(default_factory=list)
    narration_quality_issues: list[str] = field(default_factory=list)
    spatial_issues: list[str] = field(default_factory=list)
    chapter_continuity_issues: list[str] = field(default_factory=list)
    quality_summary: QualitySummary | None = None
    token_summary: TokenSummary | None = None
    correction_tests: list[CorrectionTest] = field(default_factory=list)
    burn_stats: BurnStats | None = None
    ended_reason: str = "unknown"
    total_turns: int = 0
    coverage: CoverageSummary | None = None
    save_roundtrip_issues: list[str] = field(default_factory=list)
    stream_issues: list[str] = field(default_factory=list)
    succession: SuccessionRecord | None = None
    query_issues: list[str] = field(default_factory=list)
    rollback_issues: list[str] = field(default_factory=list)
    decision_issues: list[str] = field(default_factory=list)
    scenario: ScenarioRecord | None = None
    engine_warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, object]:
        return asdict(self) | {"turns": [t.to_dict() for t in self.turns]}

    def to_diagnostic_dict(self) -> dict[str, object]:
        d: dict[str, object] = {
            "engine_version": self.engine_version,
            "style": self.style,
            "character": asdict(self.character) if self.character else None,
            "setting": self.config.game.setting_id,
            "total_turns": self.total_turns,
            "ended_reason": self.ended_reason,
            "chapters": [
                {"chapter": ch.chapter, "turns": ch.turns_played, "ended": ch.ended_reason} for ch in self.chapters
            ],
        }

        if self.story_blueprint:
            bp = self.story_blueprint
            d["story"] = {
                "conflict": bp.central_conflict[:200],
                "thematic": bp.thematic_thread[:200],
                "acts": [f"{a.phase}: {a.title}" for a in bp.acts],
            }

        d["turns"] = [t.to_compact_dict() for t in self.turns]

        if self.quality_summary:
            d["quality_summary"] = asdict(self.quality_summary)
        if self.burn_stats:
            d["burn_stats"] = asdict(self.burn_stats)
        if self.token_summary:
            d["token_summary"] = asdict(self.token_summary)

        if self.turns:
            last = self.turns[-1]
            if last.npcs:
                d["final_npcs"] = [
                    {
                        "name": n.name,
                        "status": n.status,
                        "disposition": n.disposition,
                        "memories": n.memory_count,
                    }
                    for n in last.npcs
                ]

        if self.violations:
            d["invariant_violations"] = self.violations
        if self.chapter_continuity_issues:
            d["continuity_issues"] = self.chapter_continuity_issues
        if self.correction_tests:
            d["correction_tests"] = [asdict(c) for c in self.correction_tests]
        return d
