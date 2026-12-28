from __future__ import annotations

import re
import statistics
from collections import Counter
from typing import TYPE_CHECKING

from straightjacket.engine.config_loader import model_for_role, sampling_params
from tests.elvira.elvira_bot.judge import CRITERIA
from tests.elvira.elvira_bot.tokens import aggregate_token_stats
from tests.model_compare.settings import load_settings

if TYPE_CHECKING:
    from pathlib import Path

    from tests.elvira.elvira_bot.coverage import Coverage
    from tests.elvira.elvira_bot.models import ScenarioRecord, SessionLog, TokenSummary, TurnRecord, Verdict


def _warning_problems(slog: SessionLog) -> list[str]:
    return [
        f"Engine {message}" + (f" ({count} times)" if count > 1 else "")
        for message, count in Counter(w[:200] for w in slog.engine_warnings).most_common()
    ]


def _audit_problems(slog: SessionLog) -> list[str]:
    return [
        f"Turn {t.turn}: narration audit scored {t.judge.overall}/10: {t.judge.weakness}"
        for t in slog.turns
        if t.judge and t.judge.overall <= 4
    ]


def collect_problems(slog: SessionLog) -> list[str]:
    problems: list[str] = []
    problems += [f"Turn {t.turn}: engine or bot error: {t.error}" for t in slog.turns if t.error]
    problems += [f"Turn {t.turn}: director error: {t.director_error}" for t in slog.turns if t.director_error]
    problems += [f"Turn {t.turn}: burn error: {t.burn_error}" for t in slog.turns if t.burn_error]
    problems += [f"Turn {t.turn}: {t.question}, error: {t.question_error}" for t in slog.turns if t.question_error]
    problems += [f"Invariant: {v}" for v in slog.violations]
    problems += [f"Save/load: {i}" for i in slog.save_roundtrip_issues]
    problems += [f"Streaming: {i}" for i in slog.stream_issues]
    problems += [f"Status query: {i}" for i in slog.query_issues]
    problems += [f"Rollback: {i}" for i in slog.rollback_issues]
    problems += [f"Decision: {i}" for i in slog.decision_issues]
    problems += _warning_problems(slog)
    problems += [f"Narration leak: {i}" for i in slog.narration_quality_issues]
    problems += [f"Spatial: {i}" for i in slog.spatial_issues]
    problems += [f"Chapter continuity: {i}" for i in slog.chapter_continuity_issues]
    problems += [f"Correction: {c}" for c in slog.correction_tests if not c.success]
    if slog.succession and slog.succession.error:
        problems.append(f"Succession: {slog.succession.error}")
    if slog.scenario:
        problems += [f"Scenario {slog.scenario.name}: {aim} not reached" for aim in slog.scenario.missed]
    problems += _audit_problems(slog)
    return problems


def _cost_lines(tokens: TokenSummary) -> list[str]:
    prices = {
        (model, speed): price for model, by_speed in load_settings().prices.items() for speed, price in by_speed.items()
    }
    lines: list[str] = []
    total = 0.0
    for role, usage in sorted(tokens.by_role.items()):
        speed = "fast" if sampling_params(role)["extra_body"].get("speed") == "fast" else "standard"
        label = f"{role} ({model_for_role(role)}, {speed})"
        price = prices.get((model_for_role(role), speed))
        if price is None:
            lines.append(f"- {label}: {usage.calls} calls, {usage.input} in, {usage.output} out, no price configured")
            continue
        cost = usage.input * price.uncached / 1e6 + usage.output * price.output / 1e6
        total += cost
        lines.append(f"- {label}: {usage.calls} calls, {usage.input} in, {usage.output} out, about ${cost:.3f}")
    lines.append(
        f"- Total for the game: about ${total:.2f}. "
        "Input is counted at full price, so prompt caching makes the real cost lower."
    )
    return lines


def _judged_result(turn: TurnRecord) -> str | None:
    if turn.burn_taken and not turn.burn_error:
        return turn.burn_offered
    return turn.roll.result if turn.roll else None


def _verdicts(turns: list[TurnRecord]) -> list[Verdict]:
    return [t.judge for t in turns if t.judge]


def _miss_audit_line(slog: SessionLog) -> str:
    misses = _verdicts([t for t in slog.turns if _judged_result(t) == "MISS"])
    if not misses:
        return "No misses audited."
    integrity = statistics.mean(a.scores["result_integrity"] for a in misses)
    overall = statistics.mean(a.overall for a in misses)
    return (
        f"On misses alone, {len(misses)} turns: result_integrity {integrity:.1f} out of 5, "
        f"overall {overall:.1f} out of 10."
    )


def _audit_lines(slog: SessionLog) -> list[str]:
    audited = _verdicts(slog.turns)
    if not audited:
        lines = ["No turns audited."]
    else:
        overall = statistics.mean(a.overall for a in audited)
        lines = [f"{len(audited)} turns audited. Overall {overall:.1f} out of 10."]
        lines += [f"- {c}: {statistics.mean(a.scores[c] for a in audited):.1f} out of 5" for c in CRITERIA]
        lines.append(_miss_audit_line(slog))
    failed = sum(1 for t in slog.turns if t.judge_error)
    if failed:
        lines.append(f"{failed} audit(s) failed to produce a verdict.")
    return lines


def _revelation_lines(slog: SessionLog) -> list[str]:
    offered = [t for t in slog.turns if t.revelation]
    if not offered:
        return ["No revelation was put before the narrator."]
    judged = [t for t in offered if t.judge and t.judge.revelation_conveyed is not None]
    conveyed = [t for t in judged if t.judge and t.judge.revelation_conveyed]
    lines = [
        f"Put before the narrator on {len(offered)} turns; conveyed on {len(conveyed)} of the {len(judged)} judged."
    ]
    for content in dict.fromkeys(t.revelation for t in offered):
        scenes = [t.scene for t in offered if t.revelation == content]
        first = next((t.scene for t in conveyed if t.revelation == content), None)
        told = f"first conveyed in scene {first}" if first is not None else "never conveyed"
        lines.append(f"- From scene {scenes[0]}, on {len(scenes)} turns, {told}: {content}")
    return lines


def _stream_lines(slog: SessionLog) -> list[str]:
    streamed = [t for t in slog.turns if t.stream_first_sentence_secs is not None]
    if not streamed:
        return ["No turns streamed."]
    firsts = [t.stream_first_sentence_secs for t in streamed if t.stream_first_sentence_secs is not None]
    complete = sum(1 for t in streamed if t.stream_complete)
    matching = sum(1 for t in streamed if t.stream_matches)
    return [
        f"{len(streamed)} turns streamed; first sentence after {statistics.median(firsts):.1f} seconds (median).",
        f"{complete} complete, {matching} identical to the final text.",
    ]


def _speed_lines(slog: SessionLog) -> list[str]:
    secs = [t.turn_secs for t in slog.turns if not t.error and t.turn_secs]
    if not secs:
        return ["No timed turns."]
    return [f"Turn time: median {statistics.median(secs):.1f} seconds, longest {max(secs):.1f}."]


def _coverage_lines(coverage: Coverage) -> list[str]:
    exercised = [f"{t} ({coverage.counts[t]})" for t in coverage.exercised()]
    missing = coverage.missing()
    return [
        f"Exercised: {', '.join(exercised)}." if exercised else "Exercised: nothing.",
        "",
        f"Not exercised: {', '.join(missing)}." if missing else "Not exercised: nothing.",
    ]


def _event_lines(slog: SessionLog) -> list[str]:
    events = [e for t in slog.turns for e in t.engine_events]
    if not events:
        return ["No engine events captured."]
    new_npcs = sum(int(m.group(1)) for e in events if (m := re.match(r"\[Metadata\] Extracted: (\d+) new NPCs", e)))
    lines = [f"New NPCs extracted from narration: {new_npcs}."]
    counted = {
        "Bonuses": "[Bonus]",
        "Asset abilities": "[Ability]",
        "Chained moves": "[Chain]",
        "Pay the Price": "[PayThePrice]",
    }
    for label, prefix in counted.items():
        found = [e for e in events if e.startswith(prefix)]
        lines.append(f"{label}: {len(found)}.")
        lines += [f"- {e[len(prefix) :].strip()}" for e in found[:8]]
    tool_calls = sum(int(m.group(1)) for e in events if (m := re.match(r"\[Director\] Phase 1: (\d+) tool calls", e)))
    lines.append(f"Director tool calls: {tool_calls}.")
    return lines


def _scenario_lines(scenario: ScenarioRecord) -> list[str]:
    return [
        f"{scenario.name}.",
        f"Prepared: {'; '.join(scenario.prepared) or 'nothing'}.",
        f"Reached: {', '.join(scenario.reached) or 'none'}.",
        f"Not reached: {', '.join(scenario.missed) or 'none'}.",
    ]


def write_report(slog: SessionLog, coverage: Coverage, path: Path) -> Path:
    problems = collect_problems(slog)
    verdict = "no problems found" if not problems else f"{len(problems)} problem(s) found"
    out: list[str] = [
        f"# Elvira report: {slog.config.game.setting_id}, {slog.style}, {len(slog.turns)} turns",
        "",
    ]
    out += [f"Verdict: {verdict}.", ""]
    if problems:
        out += ["## Problems", "", *[f"- {p}" for p in problems], ""]
    if slog.scenario:
        out += ["## Scenario", "", *_scenario_lines(slog.scenario), ""]
    for title, lines in (
        ("Coverage", _coverage_lines(coverage)),
        ("Narration audit", _audit_lines(slog)),
        ("Revelations", _revelation_lines(slog)),
        ("Streaming", _stream_lines(slog)),
        ("Engine events", _event_lines(slog)),
        ("Speed", _speed_lines(slog)),
        ("Cost", _cost_lines(aggregate_token_stats(slog.turns))),
    ):
        out += [f"## {title}", "", *lines, ""]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(out), encoding="utf-8")
    return path
