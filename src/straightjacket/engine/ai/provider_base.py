from __future__ import annotations

import re
import time as _time
from dataclasses import dataclass, field, replace
from typing import TYPE_CHECKING, Literal, Protocol, TypedDict

from straightjacket.engine.engine_loader import eng
from straightjacket.engine.logging_util import log

if TYPE_CHECKING:
    from collections.abc import Callable

    from straightjacket.engine.config_loader import SamplingParams
    from straightjacket.engine.tools import ToolDefinition


class Message(TypedDict):
    role: Literal["user", "assistant"]
    content: str


@dataclass(frozen=True)
class ToolCall:
    name: str
    arguments: dict[str, object]


@dataclass
class AIResponse:
    content: str
    stop_reason: str = "complete"
    tool_calls: list[ToolCall] = field(default_factory=list)
    usage: dict[str, int] | None = field(default=None, repr=False)
    reasoning: str = field(default="", repr=False)


@dataclass(frozen=True)
class AICallSpec:
    model: str
    system: str
    messages: list[Message]
    sampling: SamplingParams
    json_schema: dict[str, object] | None
    tools: list[ToolDefinition] | None
    log_role: str
    cached_system_prefix: str | None  # "" caches the whole system prompt, None nothing


ASKED_AGAIN = {"refusal": "model refused", "off_schema": "model missed the schema"}


def normalize_stop_reason(raw: str | None, reasons: dict[str, str]) -> str:
    return reasons[raw] if raw in reasons else "complete"


class AIProvider(Protocol):
    def create_message(self, spec: AICallSpec) -> AIResponse: ...
    def stream_message(self, spec: AICallSpec, on_text: Callable[[str], None]) -> AIResponse: ...


class ModelListingProvider(AIProvider, Protocol):
    def list_models(self) -> list[str]: ...


class NarrationSink(Protocol):
    def feed(self, delta: str) -> None: ...
    def finish(self) -> None: ...
    def fail(self) -> None: ...


_UNICODE_ESCAPE_RE = re.compile(r"\\u([0-9a-fA-F]{4})")


def decode_literal_unicode_escapes(text: str) -> str:
    return _UNICODE_ESCAPE_RE.sub(lambda m: chr(int(m.group(1), 16)), text)


def post_process_response(response: AIResponse) -> AIResponse:
    if response.stop_reason == "tool_use":
        return response

    content = response.content

    parser = eng().parser
    if parser.think_open in content:
        content = re.sub(parser.think_block, "", content, flags=re.DOTALL).lstrip()
        if content != response.content:
            log("[AI] Stripped <think> tags from response")

    if "\\u" in content:
        decoded = decode_literal_unicode_escapes(content)
        if decoded != content:
            log("[AI] Decoded literal \\uXXXX escape sequences in response")
            content = decoded

    if content != response.content:
        return replace(response, content=content)
    return response


def _log_usage(spec: AICallSpec, result: AIResponse) -> None:
    if result.usage:
        inp = result.usage["input_tokens"]
        out = result.usage["output_tokens"]
        cached = result.usage.get("cache_read_tokens")
        cached_note = f", {cached} cached" if cached is not None else ""
        if written := result.usage.get("cache_write_tokens"):
            cached_note += f", {written} written to the cache"
        log(f"[TOKENS] {spec.log_role}: {inp} in + {out} out = {inp + out} total{cached_note}")
    else:
        log(f"[TOKENS] {spec.log_role}: usage not returned by provider", level="warning")


def _retry_after_seconds(error: Exception) -> float | None:
    headers = getattr(getattr(error, "response", None), "headers", None)
    if not headers:
        return None
    value = headers.get("retry-after")
    if value is None:
        return None
    try:
        return float(value)
    except ValueError:
        return None


class AIUnavailableError(Exception):
    pass


def create_with_retry(provider: AIProvider, spec: AICallSpec) -> AIResponse:
    max_retries = spec.sampling["max_retries"]
    attempt = 0
    while True:
        try:
            response = provider.create_message(spec)
        except Exception as e:
            retry_cfg = eng().retry
            status_code = getattr(e, "status_code", None)
            is_connection_error = any("Connection" in cls.__name__ for cls in type(e).__mro__)
            is_retryable_status = status_code in retry_cfg.retryable_http_codes
            if attempt >= max_retries or not (is_retryable_status or is_connection_error):
                msg = f"{spec.log_role}: {type(e).__name__}: {e}"
                raise AIUnavailableError(msg) from e
            retry_after = _retry_after_seconds(e)
            wait = (
                min(retry_after, retry_cfg.max_retry_after_seconds)
                if retry_after is not None
                else retry_cfg.backoff_base**attempt
            )
            error_desc = f"HTTP {status_code}" if status_code else str(e)[: eng().truncations.log_medium]
            log(f"[AI] {error_desc}, retry {attempt + 1}/{max_retries} in {wait}s", level="warning")
            _time.sleep(wait)
            attempt += 1
            continue
        result = post_process_response(response)
        _log_usage(spec, result)
        if result.stop_reason not in ASKED_AGAIN:
            return result
        reason = ASKED_AGAIN[result.stop_reason]
        if attempt >= max_retries:
            msg = f"{spec.log_role}: {reason} on every attempt"
            log(f"[AI] {msg}", level="error")
            raise AIUnavailableError(msg)
        log(f"[AI] {spec.log_role}: {reason}, retry {attempt + 1}/{max_retries}", level="warning")
        attempt += 1


def stream_with_retry(provider: AIProvider, spec: AICallSpec, sink: NarrationSink) -> AIResponse:
    try:
        response = provider.stream_message(spec, sink.feed)
    except Exception as e:
        log(
            f"[AI] Streaming failed for {spec.log_role} ({type(e).__name__}: {e}); retrying without streaming",
            level="warning",
        )
        sink.fail()
        return create_with_retry(provider, spec)
    result = post_process_response(response)
    _log_usage(spec, result)
    if result.stop_reason in ASKED_AGAIN:
        reason = ASKED_AGAIN[result.stop_reason]
        log(f"[AI] {spec.log_role}: {reason} while streaming; retrying without streaming", level="warning")
        sink.fail()
        return create_with_retry(provider, spec)
    sink.finish()
    return result
