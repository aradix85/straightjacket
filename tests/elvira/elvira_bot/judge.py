from __future__ import annotations

import html
import json
import re
from typing import TYPE_CHECKING

from straightjacket.engine.ai.provider_base import AICallSpec
from straightjacket.engine.ruleset.moves import get_moves, outcome_text
from straightjacket.engine.serialization import read_key
from tests.elvira.elvira_bot.ai_helpers import ELVIRA_ROLE, _p, bot_model, bot_provider
from tests.elvira.elvira_bot.coverage import unrolled_kind
from tests.elvira.elvira_bot.models import Verdict

if TYPE_CHECKING:
    from straightjacket.engine.models import GameState
    from tests.elvira.elvira_bot.config import JudgeConfig

CRITERIA = ("result_integrity", "prompt_elements", "npc_voice", "player_agency", "restraint", "prose")

JUDGE_SCHEMA: dict[str, object] = {
    "title": "narration_audit",
    "type": "object",
    "additionalProperties": False,
    "required": [*CRITERIA, "overall", "weakness", "revelation_conveyed"],
    "properties": {
        **{c: {"type": "integer"} for c in CRITERIA},
        "overall": {"type": "integer"},
        "weakness": {"type": "string"},
        "revelation_conveyed": {"type": "boolean"},
    },
}

_REVELATION = re.compile(r"<revelation\b[^>]*>(.*?)</revelation>", re.DOTALL)
_CONSEQUENCE = re.compile(r"<consequence>(.*?)</consequence>", re.DOTALL)


def revelation_in(narrator_prompt: str) -> str:
    found = _REVELATION.search(narrator_prompt)
    return found.group(1).strip() if found else ""


def consequences_in(narrator_prompt: str) -> list[str]:
    return [html.unescape(found.strip()) for found in _CONSEQUENCE.findall(narrator_prompt)]


def _move_outcome(game: GameState, move_id: str, result: str) -> tuple[str, str]:
    kind = unrolled_kind(result)
    if kind == "dialog":
        return _p("judge_none_move"), _p("judge_none_move")
    move = get_moves(game.setting_id).get(move_id)
    text = outcome_text(game.setting_id, move_id, result) if kind is None else ""
    if move is None:
        return move_id, _p("judge_none_move")
    return move.name, text or _p("judge_none_move")


def judge_turn(
    judge_cfg: JudgeConfig,
    game: GameState,
    action: str,
    narration: str,
    result: str,
    *,
    match: bool,
    previous: str,
    move_id: str,
    revelation: str,
    consequences: list[str],
) -> Verdict | str:
    scene = game.narrative.scene_count
    npcs = "\n".join(
        f"- {n.name} ({n.disposition}): {n.description or _p('judge_none_description')}"
        for n in game.npcs
        if any(m.scene == scene and m.type == "observation" for m in n.memory)
    ) or _p("bot_active_none_label")
    kind = unrolled_kind(result)
    if kind is None:
        outcome = result + (_p("judge_match_suffix") if match else "")
    else:
        outcome = _p("judge_result_unrolled_move") if kind == "move_without_roll" else _p("judge_result_dialog")
    move_name, move_text = _move_outcome(game, move_id, result)
    user = _p(
        "judge_turn",
        action=action,
        result=outcome,
        npcs=npcs,
        narration=narration,
        previous=previous.strip() or _p("judge_none_previous"),
        backstory=game.backstory.strip() or _p("judge_none_backstory"),
        move=move_name,
        move_outcome=move_text,
        revelation=revelation or _p("judge_none_revelation"),
        consequences="\n".join(f"- {c}" for c in consequences) or _p("judge_none_consequences"),
    )
    spec = AICallSpec(
        model=bot_model(),
        system=_p("judge_system"),
        messages=[{"role": "user", "content": user}],
        sampling={
            "max_tokens": judge_cfg.max_tokens,
            "max_retries": 0,
            "temperature": None,
            "top_p": None,
            "extra_body": dict(judge_cfg.extra_body),
        },
        json_schema=JUDGE_SCHEMA,
        tools=None,
        log_role=ELVIRA_ROLE,
        cached_system_prefix="",
    )
    try:
        answer = json.loads(bot_provider().create_message(spec).content)
        return Verdict(
            scores={c: read_key(answer, c, int, "verdict") for c in CRITERIA},
            overall=read_key(answer, "overall", int, "verdict"),
            weakness=read_key(answer, "weakness", str, "verdict"),
            revelation_conveyed=read_key(answer, "revelation_conveyed", bool, "verdict") if revelation else None,
        )
    except Exception as e:
        return f"{type(e).__name__}: {e}"[:200]
