from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from straightjacket.engine.gamemaster.clocks import open_complications
from straightjacket.engine.gamemaster.config import gm
from straightjacket.engine.ruleset.bond import bonded_tracks
from tests.elvira.elvira_bot.models import CoverageSummary

if TYPE_CHECKING:
    from straightjacket.engine.models import GameState

TARGETS = (
    "result:MISS",
    "result:WEAK_HIT",
    "result:STRONG_HIT",
    "match",
    "dialog",
    "move_without_roll",
    "combat",
    "npc_introduced",
    "npc_died",
    "clock_fired",
    "complication_clock",
    "complication_averted",
    "location_change",
    "place_generated",
    "director",
    "burn_offered",
    "burn_taken",
    "reroll_offered",
    "ending_asked",
    "correction",
    "chapter_transition",
    "game_over",
    "succession",
    "save_roundtrip",
    "stream_complete",
    "bonus_used",
    "ability_used",
    "chained_move",
    "follow_up_move",
    "impact_marked",
    "pay_the_price",
    "fact_resolved",
    "ai_failure_rollback",
    "bond_sealed",
    "bond_tested",
    "threat_advanced",
    "vow_forsaken",
    "milestone_reached",
    "vow_fulfilled",
)

EVENT_COUNTS = (
    ("follow_up_move", "[FollowUp]", ""),
    ("impact_marked", "[Impact]", " applied "),
    ("ability_used", "[Ability]", ""),
    ("pay_the_price", "[PayThePrice]", ""),
    ("fact_resolved", "[Fact] Resolved", ""),
    ("place_generated", "[Generate] New place", ""),
    ("bond_tested", "[Bond]", "tests the bond"),
    ("threat_advanced", "[Threat] Menace advance", ""),
    ("vow_forsaken", "[Track]", "(vow) → failed"),
    ("milestone_reached", "[Move]", "quest/reach_a_milestone"),
    ("vow_fulfilled", "[Track]", "(vow) → completed"),
)

STEERING = (
    ("dialog", "bot_turn_directive_dialog"),
    ("combat", "bot_turn_directive_attack"),
    ("location_change", "bot_turn_directive_travel"),
)


def unrolled_kind(result: str) -> str | None:
    if result not in gm().outcomes.unrolled:
        return None
    return "move_without_roll" if result == "unrolled_move" else "dialog"


@dataclass
class WorldView:
    npc_status: dict[str, str]
    fired_clocks: set[str]
    open_complications: set[str]
    location: str
    bonds: set[str]


@dataclass
class Coverage:
    counts: dict[str, int] = field(default_factory=dict)

    def hit(self, target: str, times: int = 1) -> None:
        if target not in TARGETS:
            msg = f"Unknown coverage target '{target}'"
            raise ValueError(msg)
        if times > 0:
            self.counts[target] = self.counts.get(target, 0) + times

    def observe_turn(self, before: WorldView, after: WorldView, result: str, *, match: bool, move: str) -> None:
        kind = unrolled_kind(result)
        if kind is not None:
            self.hit(kind)
        else:
            self.hit(f"result:{result}")
            if match:
                self.hit("match")
        if move.startswith("combat/"):
            self.hit("combat")
        self.hit("npc_introduced", len(set(after.npc_status) - set(before.npc_status)))
        self.hit(
            "npc_died",
            sum(
                1
                for npc_id, status in after.npc_status.items()
                if status == "deceased" and before.npc_status.get(npc_id) != "deceased"
            ),
        )
        self.hit("clock_fired", len(after.fired_clocks - before.fired_clocks))
        self.hit("complication_clock", len(after.open_complications - before.open_complications))
        self.hit(
            "complication_averted",
            len(before.open_complications - after.open_complications - after.fired_clocks),
        )
        if after.location and after.location != before.location:
            self.hit("location_change")
        self.hit("bond_sealed", len(after.bonds - before.bonds))

    def observe_events(self, events: list[str]) -> None:
        if any(e.startswith("[Bonus]") and "ignored" not in e for e in events):
            self.hit("bonus_used")
        if any(e.startswith("[Chain]") and "skipped" not in e for e in events):
            self.hit("chained_move")
        for target, prefix, part in EVENT_COUNTS:
            self.hit(target, sum(1 for e in events if e.startswith(prefix) and part in e))

    def steer(self, turn: int, max_turns: int) -> str | None:
        if turn <= max_turns // 2:
            return None
        for target, directive in STEERING:
            if target not in self.counts:
                return directive
        return None

    def exercised(self) -> list[str]:
        return [t for t in TARGETS if t in self.counts]

    def missing(self) -> list[str]:
        return [t for t in TARGETS if t not in self.counts]

    def summary(self) -> CoverageSummary:
        return CoverageSummary(counts=dict(self.counts), missing=self.missing())


def world_view(game: GameState) -> WorldView:
    return WorldView(
        npc_status={n.id: n.status for n in game.npcs},
        fired_clocks={c.name for c in game.world.clocks if c.fired},
        open_complications={c.name for c in open_complications(game)},
        location=game.world.current_location,
        bonds={t.id for t in bonded_tracks(game)},
    )
