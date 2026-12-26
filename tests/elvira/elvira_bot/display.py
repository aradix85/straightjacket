from __future__ import annotations

from typing import TYPE_CHECKING

from tests.elvira.elvira_bot.console import say
from tests.elvira.elvira_bot.tokens import aggregate_token_stats

if TYPE_CHECKING:
    from straightjacket.engine.models import GameState
    from tests.elvira.elvira_bot.models import QualitySummary, SessionLog, TokenSummary


def print_narration(narration: str, *, full: bool) -> None:
    if full:
        say(f"\n  [NARRATOR]\n{narration}\n")
    else:
        excerpt = narration.replace("\n", " ").strip()[:220]
        say(f"\n  [NARRATOR] {excerpt}{'...' if len(narration) > 220 else ''}")


def print_state(game: GameState) -> None:
    meters = " ".join(f"{name}:{value}" for name, value in game.resources.meters.items())
    say(f"  [STATE] {meters} chaos:{game.world.chaos_factor} scene:{game.narrative.scene_count}")


def print_summary(slog: SessionLog, game: GameState) -> None:
    separator = "=" * 62
    say(f"\n{separator}")
    say(f"  Session complete: {slog.ended_reason}")
    say(f"  Chapters played : {len(slog.chapters)}")
    say(f"  Total turns     : {slog.total_turns}")
    say(f"  Violations      : {len(slog.violations)}")
    say(f"  Final scene     : {game.narrative.scene_count}")
    meters = ", ".join(f"{name} {value}" for name, value in game.resources.meters.items())
    say(f"  Final meters    : {meters}")
    _print_issue_counts(slog)
    if slog.quality_summary:
        _print_quality_summary(slog.quality_summary)
    _print_tokens(aggregate_token_stats(slog.turns))
    say(separator)


def _print_issue_counts(slog: SessionLog) -> None:
    bs = slog.burn_stats
    if bs and bs.offered > 0:
        say(f"  Burns           : {bs.offered} offered, {bs.taken} taken, {bs.failed} failed")
    if slog.narration_quality_issues:
        say(f"  Quality issues  : {len(slog.narration_quality_issues)}")
    if slog.spatial_issues:
        say(f"  Spatial issues  : {len(slog.spatial_issues)}")
    if slog.correction_tests:
        failed = sum(1 for c in slog.correction_tests if not c.success)
        say(f"  Corrections     : {len(slog.correction_tests)} tested, {failed} failed")


def _print_quality_summary(qs: QualitySummary) -> None:
    if qs.narration_quality_total > 0:
        say(f"  Narration leaks : {qs.narration_quality_total}")
    if qs.spatial_issues_total > 0:
        say(f"  Spatial issues  : {qs.spatial_issues_total}")
    if qs.chapter_continuity_total > 0:
        say(f"  Continuity      : {qs.chapter_continuity_total}")
    if qs.correction_tests_total > 0:
        say(f"  Corrections     : {qs.correction_tests_total} tested, {qs.correction_tests_failed} failed")


def _print_tokens(ts: TokenSummary) -> None:
    if ts.total > 0:
        say(f"  Tokens          : {ts.total_input} in + {ts.total_output} out = {ts.total} total")
        for role, stats in sorted(ts.by_role.items(), key=lambda x: -x[1].input):
            say(f"    {role:<20}: {stats.calls}x, {stats.input} in + {stats.output} out")
