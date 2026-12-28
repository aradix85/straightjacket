from __future__ import annotations

from typing import TYPE_CHECKING

from tests.elvira.elvira_bot.ai_helpers import decide_burn_momentum, decide_question
from tests.elvira.elvira_bot.console import say

if TYPE_CHECKING:
    from collections.abc import Callable

    from tests.elvira.elvira_bot.runner import RunState


def _decided(run: RunState, what: str, decide: Callable[[], bool]) -> bool:
    try:
        return decide()
    except Exception as e:
        run.slog.decision_issues.append(f"Turn {run.total_turns}: no answer on the {what}, taken as a no: {e}")
        return False


def decide_burn(run: RunState, current: str, upgrade: str) -> bool:
    if run.settings.burn_setting == "always":
        return True
    if run.settings.burn_setting == "never":
        return False
    return _decided(run, "burn", lambda: decide_burn_momentum(run.game, current, upgrade, run.settings.style))


def decide_ending(run: RunState, vow: str) -> bool:
    run.coverage.hit("ending_asked")
    accepted = _decided(run, "ending", lambda: decide_question("ending_decision", vow=vow))
    say(f"  [ENDING] Fulfilling '{vow}' ends the story | Decision: {'yes' if accepted else 'no'}")
    return accepted


def decide_reroll(run: RunState, current: str, asset: str, terms: str) -> bool:
    run.coverage.hit("reroll_offered")
    return _decided(
        run, "reroll", lambda: decide_question("reroll_decision", current=current, asset=asset, terms=terms)
    )
