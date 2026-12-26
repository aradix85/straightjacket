from __future__ import annotations

import random
from typing import TYPE_CHECKING

from straightjacket.engine.gamemaster.questions import Danger
from straightjacket.engine.gamemaster.spawn_sources import EMERGENT_SOURCE_PREFIXES
from straightjacket.engine.ids import next_id
from straightjacket.engine.logging_util import log
from straightjacket.engine.models import ThreatData, ThreatEvent
from straightjacket.engine.ruleset.config import rules
from straightjacket.engine.ruleset.datasworn import load_ruleset
from straightjacket.engine.ruleset.moves import move_of_file
from straightjacket.engine.ruleset.progress import advance_menace, menace_boxes, menace_total_boxes
from straightjacket.engine.ruleset.tracks import forsake_vow
from straightjacket.engine.setting.cascade import roll_oracle_cascade
from straightjacket.engine.setting.oracle_rolls import plain_text, roll_table
from straightjacket.engine.setting.packages import load_package

if TYPE_CHECKING:
    from straightjacket.engine.models import GameState, ProgressTrack
    from straightjacket.engine.ruleset.config_types import AdvanceAThreatConfig
    from straightjacket.engine.ruleset.outcome_result import OutcomeResult


def threats_as_dangers(game: GameState) -> list[Danger]:
    return [
        Danger(
            id=t.id,
            name=t.name,
            progress=menace_boxes(t),
            open=t.status == "active" and not t.menace_full,
        )
        for t in game.threats
    ]


def active_threats(game: GameState) -> list[ThreatData]:
    return [t for t in game.threats if t.status == "active"]


def overcome_threats(game: GameState) -> list[ThreatData]:
    return [t for t in game.threats if t.status == "overcome"]


def _named_from_setting(game: GameState, fallback_category: str) -> tuple[str, str, str]:
    pkg = load_package(game.setting_id)
    cascade = roll_oracle_cascade(pkg, pkg.oracle_paths.threats)
    collection = f"{rules().threats.category_oracle_collection}/"
    category = next(
        (step.path.removeprefix(collection) for step in cascade[1:] if step.path.startswith(collection)),
        fallback_category,
    )
    return cascade[-1].label, " — ".join(step.text for step in cascade), category


def add_threat(game: GameState, origin: str, source: str, named: tuple[str, str] | None) -> None:
    cfg = rules().threats
    if any(t.creation_source == source for t in game.threats):
        return
    emergent = sum(
        1 for t in game.threats if t.status == "active" and t.creation_source.startswith(EMERGENT_SOURCE_PREFIXES)
    )
    if emergent >= cfg.max_open_emergent:
        log(f"[Threat] emergent threat cap {cfg.max_open_emergent} reached, skipping {origin!r}")
        return
    entry = cfg.by_origin[origin]
    if named is None:
        name, description, category = _named_from_setting(game, entry.category)
    else:
        (name, description), category = named, entry.category
    threat_id = next_id(f"threat_{source.split(':', 1)[0]}_", (t.id for t in game.threats))
    game.threats.append(
        ThreatData(
            id=threat_id,
            name=name,
            category=category,
            linked_vow_id=None,
            rank=entry.rank,
            max_menace_ticks=rules().progress.max_ticks,
            description=description,
            creation_source=source,
            menace_ticks=0,
            status="active",
        )
    )
    log(f"[Threat] spawned '{name}' (id={threat_id}, rank={entry.rank}, category={category}) from {origin!r}")


def _development(game: GameState, threat: ThreatData) -> str:
    pkg = load_package(game.setting_id)
    path = f"{rules().threats.category_oracle_collection}/{threat.category}"
    if not pkg.has_oracle(path):
        return ""
    return plain_text(roll_table(pkg, pkg.oracle_table(path)).text)


def _roll_advance_a_threat(rule: AdvanceAThreatConfig, threat: ThreatData) -> tuple[int, str]:
    table = move_of_file(rule.file, rule.move).tables[rule.table]
    tens, units = random.randint(0, 9), random.randint(0, 9)
    roll = tens * 10 + units or 100
    text = plain_text(next(row for row in table.rows if row.min <= roll <= row.max).text)
    marks = next(m.marks for m in rule.marks_by_row if text.startswith(m.prefix))
    told = text.split(". ")[0].rstrip(".") + "."
    if tens == units:
        told = f"{told} {rule.match}"
    log(
        f"[Threat] {table.title} for '{threat.name}': "
        f"{roll} → mark menace {marks} times{' (match)' if tens == units else ''}"
    )
    return marks, told


def _advance(game: GameState, threat: ThreatData, marks: int, source: str) -> ThreatEvent | None:
    rule = rules().threats.advance_a_threat.get(load_ruleset(game.setting_id).id)
    told = ""
    if rule is not None:
        marks, told = _roll_advance_a_threat(rule, threat)
    ticks = advance_menace(threat, marks)
    if ticks <= 0:
        return None
    status = "FULL" if threat.menace_full else f"{menace_boxes(threat)}/{menace_total_boxes(threat)}"
    log(f"[Threat] Menace advance ({source}): '{threat.name}' +{ticks} ticks → {status}")
    return ThreatEvent(
        threat_id=threat.id,
        threat_name=threat.name,
        menace_full=threat.menace_full,
        source=source,
        development=" ".join(part for part in (told, _development(game, threat)) if part),
    )


def vow_against(game: GameState, threat: ThreatData) -> ProgressTrack | None:
    return next((t for t in game.progress_tracks if t.id == threat.linked_vow_id and t.status == "active"), None)


def advance_menace_on_miss(game: GameState) -> list[ThreatEvent]:
    marks = rules().threats.menace_on_miss
    events: list[ThreatEvent] = []
    for threat in game.threats:
        if threat.status != "active" or vow_against(game, threat) is None:
            continue
        event = _advance(game, threat, marks, "miss")
        if event is not None:
            events.append(event)
    return events


def tick_autonomous_threats(game: GameState) -> None:
    cfg = rules().threats
    for threat in game.threats:
        if threat.status != "active" or threat.menace_full or random.random() >= cfg.autonomous_tick_chance:
            continue
        event = _advance(game, threat, cfg.autonomous_tick_marks, "autonomous")
        if event is not None:
            game.world.pending_threat_events.append(event)


def advance_threat_by_id(game: GameState, threat_id: str) -> None:
    threat = next((t for t in game.threats if t.id == threat_id and t.status == "active"), None)
    if not threat:
        return
    event = _advance(game, threat, rules().threats.menace_on_random_event, "random_event")
    if event is not None:
        game.world.pending_threat_events.append(event)


def take_pending_threat_events(game: GameState) -> list[ThreatEvent]:
    events = list(game.world.pending_threat_events)
    game.world.pending_threat_events.clear()
    return events


def resolve_full_menace(game: GameState, result: OutcomeResult) -> list[ThreatEvent]:
    events: list[ThreatEvent] = []

    for threat in game.threats:
        if threat.status != "active" or not threat.menace_full or game.game_over:
            continue
        vow = vow_against(game, threat)
        if vow is None:
            threat.status = "resolved"
            events.append(
                ThreatEvent(
                    threat_id=threat.id,
                    threat_name=threat.name,
                    menace_full=True,
                    source="goal_achieved",
                    development=rules().threats.goal_achieved,
                )
            )
            log(f"[Threat] '{threat.name}' menace full, no vow sworn against it — its goal is achieved")
            continue

        threat.status = "resolved"
        forsake_vow(game, vow, result)
        events.append(
            ThreatEvent(
                threat_id=threat.id,
                threat_name=threat.name,
                menace_full=True,
                source="forsake_vow",
                development="",
            )
        )
        log(f"[Threat] FORSAKE YOUR VOW: '{threat.name}' menace full → vow '{vow.name}' failed")

    return events
