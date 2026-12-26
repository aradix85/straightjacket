import pytest
from typing_extensions import override

from straightjacket.engine.ai.provider_base import AICallSpec, AIResponse
from straightjacket.engine.models import GameState
from tests._helpers import make_game_state, make_memory, make_npc
from tests._mocks import ScriptedProvider
from tests.elvira.elvira_bot import judge
from tests.elvira.elvira_bot.ai_helpers import _p
from tests.elvira.elvira_bot.config import JudgeConfig
from tests.elvira.elvira_bot.models import Verdict

_JUDGE = JudgeConfig(enabled=True, max_tokens=200, extra_body={})

VERDICT = (
    '{"result_integrity": 5, "prompt_elements": 5, "npc_voice": 5,'
    ' "player_agency": 5, "restraint": 5, "prose": 5, "overall": 9, "weakness": "none", "revelation_conveyed": true}'
)


def _judge_with_capture(monkeypatch: pytest.MonkeyPatch) -> list[AICallSpec]:
    seen: list[AICallSpec] = []

    class Capture(ScriptedProvider):
        @override
        def create_message(self, spec: AICallSpec) -> AIResponse:
            seen.append(spec)
            return AIResponse(content=VERDICT)

    monkeypatch.setattr(judge, "bot_provider", Capture)
    monkeypatch.setattr(judge, "bot_model", lambda: "judge-model")
    return seen


def _game() -> GameState:
    game = make_game_state()
    game.setting_id = "classic"
    game.backstory = "Raised by smugglers on the northern coast."
    game.narrative.scene_count = 4
    game.npcs = [
        make_npc(
            id="npc_1",
            name="Mira",
            status="active",
            description="A tired smith with burned hands.",
            memory=[make_memory(scene=4, event="Watched the search", type="observation")],
        ),
        make_npc(
            id="npc_2",
            name="Saffi",
            status="active",
            description="A trader behind a shut door.",
            memory=[make_memory(scene=3, event="Went inside", type="observation")],
        ),
    ]
    return game


def test_the_judge_sees_the_move_text_the_previous_narration_and_what_is_established(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seen = _judge_with_capture(monkeypatch)
    verdict = judge.judge_turn(
        _JUDGE,
        _game(),
        "I search the ruined chapel for tracks.",
        "The mud gives you nothing.",
        "MISS",
        match=False,
        previous="Rain drums on the chapel roof.",
        move_id="adventure/gather_information",
        revelation="",
        consequences=[],
    )
    assert isinstance(verdict, Verdict)
    assert verdict.overall == 9
    assert verdict.revelation_conveyed is None
    user = seen[0].messages[0]["content"]
    assert "unwelcome truth that undermines your quest" in user
    assert "(id:" not in user
    assert "__" not in user
    assert "Rain drums on the chapel roof." in user
    assert "Raised by smugglers on the northern coast." in user
    assert "A tired smith with burned hands." in user
    assert "A trader behind a shut door." not in user


def test_the_judge_marks_a_dialog_turn_as_having_no_move(monkeypatch: pytest.MonkeyPatch) -> None:
    seen = _judge_with_capture(monkeypatch)
    judge.judge_turn(
        _JUDGE,
        _game(),
        "I ask Mira about the fire.",
        "She shrugs.",
        "dialog",
        match=False,
        previous="",
        move_id="",
        revelation="",
        consequences=[],
    )
    user = seen[0].messages[0]["content"]
    assert _p("judge_none_move") in user
    assert _p("judge_none_previous") in user
    assert _p("judge_result_dialog") in user


def test_the_judge_names_a_move_without_a_roll(monkeypatch: pytest.MonkeyPatch) -> None:
    seen = _judge_with_capture(monkeypatch)
    judge.judge_turn(
        _JUDGE,
        _game(),
        "With the map read, the way is clear.",
        "The lines on the vellum finally make sense.",
        "unrolled_move",
        match=False,
        previous="",
        move_id="quest/reach_a_milestone",
        revelation="",
        consequences=[],
    )
    user = seen[0].messages[0]["content"]
    assert _p("judge_result_unrolled_move") in user
    assert _p("judge_result_dialog") not in user
    assert "Reach a Milestone" in user


def test_the_judge_sees_the_revelation_the_narrator_was_given_and_says_whether_it_came_across(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seen = _judge_with_capture(monkeypatch)
    prompt = '<scene>\n<revelation weight="high">The harbourmaster sold the maps.</revelation>\n</scene>'
    revelation = judge.revelation_in(prompt)
    assert revelation == "The harbourmaster sold the maps."
    assert not judge.revelation_in("<scene>\n</scene>")

    verdict = judge.judge_turn(
        _JUDGE,
        _game(),
        "I ask Mira.",
        "She hesitates.",
        "dialog",
        match=False,
        previous="",
        move_id="",
        revelation=revelation,
        consequences=[],
    )
    assert isinstance(verdict, Verdict)
    assert verdict.revelation_conveyed is True
    assert "The harbourmaster sold the maps." in seen[0].messages[0]["content"]


def test_the_judge_sees_the_consequences_the_narrator_was_told_to_show(monkeypatch: pytest.MonkeyPatch) -> None:
    seen = _judge_with_capture(monkeypatch)
    prompt = (
        "<scene>\n<consequence>They agree, but on a condition Talan &amp; kin will have to meet.</consequence>"
        "\n<consequence>momentum +1</consequence>\n</scene>"
    )
    consequences = judge.consequences_in(prompt)
    assert consequences == ["They agree, but on a condition Talan & kin will have to meet.", "momentum +1"]
    judge.judge_turn(
        _JUDGE,
        _game(),
        "I press Mira for the truth.",
        "She names her price.",
        "WEAK_HIT",
        match=False,
        previous="",
        move_id="relationship/compel",
        revelation="",
        consequences=consequences,
    )
    assert "- They agree, but on a condition Talan & kin will have to meet." in seen[0].messages[0]["content"]
