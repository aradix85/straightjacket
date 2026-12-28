from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

import yaml

from straightjacket.engine.ai.api_client import provider_named
from straightjacket.engine.ai.provider_base import AICallSpec, post_process_response
from straightjacket.engine.ruleset.meters import max_momentum, momentum
from straightjacket.engine.ruleset.progress import filled_boxes
from straightjacket.engine.serialization import shaped
from straightjacket.engine.story_state import get_current_act

if TYPE_CHECKING:
    from straightjacket.engine.ai.provider_base import AIProvider
    from straightjacket.engine.models import GameState
    from tests.elvira.elvira_bot.config import BotAI

_HERE = Path(__file__).resolve().parent.parent
_PROMPTS_PATH = _HERE / "elvira_prompts.yaml"

ELVIRA_ROLE = "elvira"


@dataclass(frozen=True)
class _Bot:
    provider: AIProvider
    ai: BotAI


_cache: dict[Path, dict[str, object]] = {}
_bot: list[_Bot] = []


def _load_prompts() -> dict[str, object]:
    if _PROMPTS_PATH not in _cache:
        if not _PROMPTS_PATH.exists():
            msg = f"Elvira prompts not found: {_PROMPTS_PATH}"
            raise FileNotFoundError(msg)
        with _PROMPTS_PATH.open(encoding="utf-8") as f:
            _cache[_PROMPTS_PATH] = shaped(yaml.safe_load(f), dict, f"{_PROMPTS_PATH.name}: expected dict")
    return _cache[_PROMPTS_PATH]


def _p(key: str, **kwargs: object) -> str:
    prompts = _load_prompts()
    template = prompts[key]
    if not isinstance(template, str):
        msg = f"Elvira prompt '{key}' is not a string (got {type(template).__name__})"
        raise TypeError(msg)
    return template.format(**kwargs) if kwargs else template


def configure_bot(ai_cfg: BotAI) -> None:
    _bot[:] = [_Bot(provider=provider_named(ai_cfg.provider), ai=ai_cfg)]


def bot_label() -> str:
    return f"{_bot[0].ai.provider}/{_bot[0].ai.model}"


def bot_model() -> str:
    return _bot[0].ai.model


def bot_provider() -> AIProvider:
    return _bot[0].provider


def available_styles() -> list[str]:
    return sorted(k.removeprefix("style_") for k in _load_prompts() if k.startswith("style_"))


def get_persona(style: str) -> str:
    key = f"style_{style}"
    if key not in _load_prompts():
        msg = f"Unknown Elvira style '{style}'. Valid styles: {', '.join(available_styles())}"
        raise KeyError(msg)
    return _p(key)


def ask_bot(system: str, user: str, max_tokens: int = 300) -> str:
    spec = AICallSpec(
        model=bot_model(),
        system=system,
        messages=[{"role": "user", "content": user}],
        sampling={
            "max_tokens": max_tokens,
            "max_retries": 0,
            "temperature": _bot[0].ai.temperature,
            "top_p": None,
            "extra_body": dict(_bot[0].ai.extra_body),
        },
        json_schema=None,
        tools=None,
        log_role=ELVIRA_ROLE,
        cached_system_prefix="",
    )
    response = post_process_response(bot_provider().create_message(spec))
    return response.content.strip()


def _resolve_turn_directive(turn: int, directive_key: str | None = None) -> tuple[str, str]:
    prompts = _load_prompts()
    rotation = prompts["bot_turn_rotation"]
    if not isinstance(rotation, list) or not rotation:
        msg = "Elvira prompt 'bot_turn_rotation' must be a non-empty list"
        raise ValueError(msg)
    directive_key = directive_key or shaped(
        rotation[(turn - 1) % len(rotation)], str, "bot_turn_rotation: expected text"
    )
    full = _p(directive_key)
    short = full.split(" — ")[0]
    return full, short


def _listing(lines: list[str]) -> str:
    return "\n".join(lines) if lines else _p("bot_active_none_label")


def _story_block(game: GameState) -> str:
    bp = game.narrative.story_blueprint
    if not bp or not bp.acts:
        return ""
    act = get_current_act(game)
    sr = act.scene_range
    scene_range = _p("bot_scene_range", start=sr[0], end=sr[1]) if len(sr) == 2 else _p("bot_scene_range_unknown")
    story_block = _p(
        "bot_story_block",
        act_number=act.act_number,
        total_acts=act.total_acts,
        title=act.title,
        scene_range=scene_range,
    )
    if bp.central_conflict:
        story_block += _p("bot_story_conflict", conflict=bp.central_conflict[:120])
    return story_block


def build_turn_context(
    game: GameState, narration: str, turn: int, prev_action: str = "", directive_key: str | None = None
) -> str:
    world = game.world
    unknown = _p("bot_unknown_label")
    active_npcs = _listing(
        [_p("bot_npc_line", name=n.name, disposition=n.disposition) for n in game.npcs if n.status == "active"]
    )
    active_clocks = _listing(
        [_p("bot_clock_line", name=c.name, filled=c.filled, segments=c.segments) for c in world.clocks if not c.fired]
    )
    active_tracks = _listing(
        [
            _p(
                "bot_track_line",
                name=t.name,
                track_type=t.track_type,
                rank=t.rank,
                filled_boxes=filled_boxes(t),
            )
            for t in game.progress_tracks
            if t.status == "active"
        ]
    )

    turn_directive_full, turn_directive_short = _resolve_turn_directive(turn, directive_key)
    mandatory_action_block = _p(
        "bot_mandatory_action_block",
        turn_directive=turn_directive_full,
        turn_directive_short=turn_directive_short,
    )
    prev_action_block = "\n" + _p("bot_prev_action_block", prev_action=prev_action[:80]) if prev_action else ""

    return _p(
        "bot_turn_context",
        mandatory_action_block=mandatory_action_block,
        prev_action_block=prev_action_block,
        turn=turn,
        scene_count=game.narrative.scene_count,
        narration=narration.strip(),
        player_name=game.player_name,
        location=world.current_location or unknown,
        time_of_day=world.time_of_day or unknown,
        **game.resources.meters,
        max_momentum=max_momentum(game),
        story_block=_story_block(game),
        active_npcs=active_npcs,
        active_tracks=active_tracks,
        active_clocks=active_clocks,
    )


def decide_burn_momentum(game: GameState, current_result: str, new_result: str, style: str) -> bool:
    if style == "aggressor":
        return True
    prompt = _p(
        "burn_decision",
        current_result=current_result,
        new_result=new_result,
        momentum=momentum(game),
    )
    return _says_yes(prompt)


def decide_question(prompt_key: str, **values: str) -> bool:
    return _says_yes(_p(prompt_key, **values))


def _says_yes(prompt: str) -> bool:
    return ask_bot(_p("decision_system"), prompt, max_tokens=10).lower().startswith("y")
