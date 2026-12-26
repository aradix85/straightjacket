from __future__ import annotations

from typing import TYPE_CHECKING

from tests.elvira.elvira_bot.models import RoleTokens, TokenSummary, TokenUse

if TYPE_CHECKING:
    from collections.abc import Callable

    from straightjacket.engine.ai.provider_base import AICallSpec, AIProvider, AIResponse
    from tests.elvira.elvira_bot.models import TurnRecord


class TokenMeter:
    def __init__(self, inner: AIProvider) -> None:
        self._inner = inner
        self._usage: list[TokenUse] = []
        self.narrator_prompt = ""

    def create_message(self, spec: AICallSpec) -> AIResponse:
        self._note(spec)
        return self._count(spec, self._inner.create_message(spec))

    def stream_message(self, spec: AICallSpec, on_text: Callable[[str], None]) -> AIResponse:
        self._note(spec)
        return self._count(spec, self._inner.stream_message(spec, on_text))

    def drain(self) -> list[TokenUse]:
        usage, self._usage = self._usage, []
        return usage

    def _note(self, spec: AICallSpec) -> None:
        if spec.log_role == "narrator":
            self.narrator_prompt = str(spec.messages[-1]["content"])

    def _count(self, spec: AICallSpec, response: AIResponse) -> AIResponse:
        if response.usage:
            self._usage.append(
                TokenUse(
                    role=spec.log_role,
                    input=response.usage["input_tokens"],
                    output=response.usage["output_tokens"],
                )
            )
        return response


def aggregate_token_stats(turns: list[TurnRecord]) -> TokenSummary:
    by_role: dict[str, RoleTokens] = {}
    for turn in turns:
        for use in turn.token_usage:
            if use.role not in by_role:
                by_role[use.role] = RoleTokens(calls=0, input=0, output=0)
            tally = by_role[use.role]
            tally.calls += 1
            tally.input += use.input
            tally.output += use.output
    total_input = sum(tally.input for tally in by_role.values())
    total_output = sum(tally.output for tally in by_role.values())
    return TokenSummary(
        total_input=total_input, total_output=total_output, total=total_input + total_output, by_role=by_role
    )
