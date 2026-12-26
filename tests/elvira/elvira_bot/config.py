from __future__ import annotations

from dataclasses import dataclass, fields
from typing import TYPE_CHECKING

import yaml

from straightjacket.engine.serialization import build_strict, shaped
from tests.elvira.elvira_bot.console import say

if TYPE_CHECKING:
    from pathlib import Path


@dataclass(frozen=True)
class BotAI:
    provider: str
    model: str
    temperature: float | None
    extra_body: dict[str, object]


@dataclass(frozen=True)
class GameConfig:
    load_existing: bool
    save_name: str
    setting_id: str
    player_name: str
    pronouns: str
    backstory: str
    background_vow: str
    stats: dict[str, int]
    wishes: str
    content_lines: str


@dataclass(frozen=True)
class SessionConfig:
    max_chapters: int
    max_turns: int
    save_every_n_turns: int
    save_name_output: str
    clean_before_run: bool
    succession_on_game_over: bool
    inject_ai_failure_turn: int
    scenario: str


@dataclass(frozen=True)
class BehaviorConfig:
    burn_momentum: str
    style: str


@dataclass(frozen=True)
class JudgeConfig:
    enabled: bool
    max_tokens: int
    extra_body: dict[str, object]


@dataclass(frozen=True)
class LoggingConfig:
    log_file: str
    full_debug_log: bool
    print_full_narration: bool
    print_roll_details: bool
    assert_state_invariants: bool
    event_prefixes: list[str]


@dataclass(frozen=True)
class ThreatOnVow:
    origin: str
    menace: str


@dataclass(frozen=True)
class Scenario:
    turns: int
    expect: list[str]
    setting: str | None
    style: str | None
    burn_momentum: str | None
    max_chapters: int | None
    directive: list[str] | None
    results: list[str] | None
    resources: dict[str, int | str] | None
    game_over: str | None
    story_end: bool | None
    combat: bool | None
    clock_nearly_full: bool | None
    companion: bool | None
    bonded: bool | None
    vow_to_companion: bool | None
    vow_boxes: int | None
    threat_on_vow: ThreatOnVow | None


@dataclass(frozen=True)
class ElviraConfig:
    username: str
    auto_mode: bool
    ai: BotAI
    game: GameConfig
    session: SessionConfig
    bot_behavior: BehaviorConfig
    judge: JudgeConfig
    logging: LoggingConfig
    scenarios: dict[str, Scenario]


def read_scenario(data: object, where: str) -> Scenario:
    absent = dict.fromkeys(f.name for f in fields(Scenario))
    return build_strict(Scenario, absent | shaped(data, dict, f"{where}: expected dict"), where)


def _scenarios(data: object, where: str) -> dict[str, Scenario]:
    specs = shaped(data, dict, f"{where}: expected dict")
    return {name: read_scenario(spec, f"{where}.{name}") for name, spec in specs.items()}


def load_config(path: Path) -> ElviraConfig:
    if not path.exists():
        say(f"[ERROR] Config not found: {path}")
        raise SystemExit(1)
    with path.open(encoding="utf-8") as f:
        return build_strict(ElviraConfig, yaml.safe_load(f), path.name, scenarios=_scenarios)
