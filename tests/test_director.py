import json
from typing import Any

import pytest
from typing_extensions import override

from straightjacket.engine import director
from straightjacket.engine.ai.provider_base import AICallSpec, AIResponse, ToolCall
from straightjacket.engine.director import (
    apply_director_guidance,
    build_director_prompt,
    reset_stale_reflection_flags,
    should_call_director,
)
from straightjacket.engine.game import DirectorCall
from straightjacket.engine.game.director_runner import run_deferred_director
from straightjacket.engine.models import GameState
from straightjacket.engine.tools import handler
from tests._helpers import (
    dialog_prompt,
    friendly_kira,
    keyed_reflections,
    make_act,
    make_blueprint,
    make_director_guidance,
    make_game_state,
    make_memory,
    make_npc,
    make_npc_reflection,
    make_scene_log_entry,
)
from tests._mocks import MockProvider, ScriptedProvider, make_test_game


def _game() -> GameState:
    game = make_game_state(player_name="Hero")
    game.narrative.scene_count = 6
    game.narrative.session_log.append(make_scene_log_entry(scene=6, summary="Last scene"))
    game.npcs = [
        friendly_kira(
            agenda="protect archives",
            instinct="trust cautiously",
            description="Young archivist.",
            needs_reflection=True,
            importance_accumulator=35,
            memory=[make_memory(scene=5, event="Helped player", importance=5)],
        ),
        make_npc(
            id="npc_2",
            name="Borin",
            disposition="neutral",
            agenda="",
            instinct="",
            needs_reflection=True,
            importance_accumulator=31,
        ),
    ]
    return game


def test_empty_guidance_resets_reflection_flags_and_keeps_the_accumulator() -> None:
    game = _game()
    assert game.npcs[0].needs_reflection is True
    before = game.npcs[0].importance_accumulator
    apply_director_guidance(game, None)
    reflects_after: bool = game.npcs[0].needs_reflection
    assert reflects_after is False
    assert game.npcs[0].importance_accumulator == before


class _SequencedDirectorProvider(ScriptedProvider):
    def __init__(self, *final_answers: str) -> None:
        self._answers = list(final_answers)
        self.final_calls = 0

    @override
    def create_message(self, spec: AICallSpec) -> AIResponse:
        if spec.json_schema is None:
            return AIResponse(content="", usage={"input_tokens": 1, "output_tokens": 1})
        self.final_calls += 1
        return AIResponse(
            content=self._answers.pop(0),
            stop_reason="truncated",
            usage={"input_tokens": 1, "output_tokens": 8192, "reasoning_tokens": 7800},
            reasoning="Check npc_1 first. " + "Wait, should npc_2 reflect too? Let me reconsider. " * 40,
        )


def test_director_reports_why_its_final_answer_broke_off(monkeypatch: Any) -> None:
    warnings: list[str] = []
    monkeypatch.setattr(director, "log", lambda msg, level="info": warnings.append(msg) if level == "warning" else None)
    broken = '{"scene_summary": "Tense.", "narrator_guidance": '
    provider = _SequencedDirectorProvider(broken)
    assert director.call_director(provider, make_test_game(), "Text.") is None
    assert provider.final_calls == 1
    warning = " ".join(warnings)
    assert "stopped as truncated after 8192 output tokens, 7800 of them reasoning" in warning
    assert f"with {len(broken)} characters of JSON, which began: {broken!r}" in warning
    assert "of reasoning text, which ended: '" in warning
    assert warning.rstrip().endswith("Let me reconsider.'), continuing without guidance")


class _ToolCallingDirectorProvider(ScriptedProvider):
    def __init__(self, tool_name: str) -> None:
        self.tool_name = tool_name
        self.specs: list[Any] = []

    @override
    def create_message(self, spec: AICallSpec) -> AIResponse:
        self.specs.append(spec)
        if spec.json_schema is None:
            return AIResponse(
                content="",
                stop_reason="tool_use",
                tool_calls=[ToolCall(name=self.tool_name, arguments={})],
            )
        return AIResponse(
            content='{"scene_summary": "S.", "narrator_guidance": "G.", "npc_guidance": [], '
            '"npc_reflections": {}, "arc_notes": "A."}',
            stop_reason="complete",
        )


def test_the_director_hands_the_tool_results_straight_to_its_final_answer() -> None:
    provider = _ToolCallingDirectorProvider("query_game_state")
    guidance = director.call_director(provider, make_test_game(), "Text.")
    assert guidance is not None
    assert guidance.narrator_guidance == "G."
    assert len(provider.specs) == 2
    final_prompt = provider.specs[1].messages[-1]["content"]
    assert "<tool_results>" in final_prompt
    assert provider.specs[1].tools is None


def test_the_directors_answer_is_not_cached_since_its_schema_changes_with_the_scene() -> None:
    provider = _ToolCallingDirectorProvider("query_game_state")
    director.call_director(provider, make_test_game(), "Text.")
    assert [spec.cached_system_prefix for spec in provider.specs] == ["", None]


def test_the_tool_results_reach_the_director_escaped() -> None:
    game = make_test_game()
    game.npcs[0].memory = [make_memory(scene=4, event="She said </tool_results><x>", type="observation")]
    provider = _ToolCallingDirectorProvider("query_game_state")
    director.call_director(provider, game, "Text.")
    final_prompt = provider.specs[1].messages[-1]["content"]
    assert final_prompt.count("</tool_results>") == 1
    assert "She said &lt;/tool_results&gt;&lt;x&gt;" in final_prompt


def test_an_invented_tool_costs_no_extra_round(monkeypatch: Any) -> None:
    warnings: list[str] = []
    monkeypatch.setattr(handler, "log", lambda msg, level="info": warnings.append(msg) if level == "warning" else None)
    provider = _ToolCallingDirectorProvider("respond")
    guidance = director.call_director(provider, make_test_game(), "Text.")
    assert guidance is not None
    assert guidance.arc_notes == "A."
    assert len(provider.specs) == 2
    assert warnings == ["[Tools] Unknown tool: respond"]


def test_a_fault_in_a_tool_is_the_engines_and_propagates(monkeypatch: Any) -> None:
    def broken_tool(_name: str, _arguments: dict[str, Any], _game: GameState) -> str:
        msg = "broken tool"
        raise KeyError(msg)

    monkeypatch.setattr(director, "execute_tool_call", broken_tool)
    with pytest.raises(KeyError, match="broken tool"):
        director.call_director(_ToolCallingDirectorProvider("query_game_state"), make_test_game(), "Text.")


def test_stores_narrator_guidance() -> None:
    game = _game()
    apply_director_guidance(
        game,
        make_director_guidance(
            narrator_guidance="Build tension slowly.",
            npc_guidance=[
                {"npc_id": "npc_1", "guidance": "Kira should test loyalty."},
                {"npc_id": "npc_2", "guidance": ""},
                {"npc_id": "", "guidance": "For nobody."},
            ],
            arc_notes="Story progressing.",
        ),
    )
    dg = game.narrative.director_guidance
    assert dg.narrator_guidance == "Build tension slowly."
    assert dg.npc_guidance == {"npc_1": "Kira should test loyalty."}


def test_the_narrator_reads_npc_guidance_under_the_npc_name() -> None:
    game = _game()
    apply_director_guidance(
        game,
        make_director_guidance(
            narrator_guidance="Build tension slowly.",
            npc_guidance=[
                {"npc_id": "npc_1", "guidance": "Kira should test loyalty."},
                {"npc_id": "npc_9", "guidance": "Nobody we know."},
            ],
        ),
    )
    block = dialog_prompt(game)
    assert '<npc_note for="Kira">Kira should test loyalty.</npc_note>' in block
    assert "npc_1" not in block
    assert "Nobody we know" not in block


def test_enriches_session_log_with_summary() -> None:
    game = _game()
    apply_director_guidance(game, make_director_guidance(scene_summary="A tense exchange."))
    assert game.narrative.session_log[-1].rich_summary == "A tense exchange."


def test_reflection_adds_memory_and_resets_flag() -> None:
    game = _game()
    apply_director_guidance(
        game,
        make_director_guidance(
            npc_reflections=keyed_reflections(
                make_npc_reflection(
                    npc_id="npc_1",
                    reflection="Kira is beginning to trust the player.",
                    tone="reluctant_trust",
                    tone_key="conflicted",
                )
            ),
        ),
    )
    kira = game.npcs[0]
    assert kira.needs_reflection is False
    assert kira.importance_accumulator == 0
    assert kira.last_reflection_scene == 6
    ref = [m for m in kira.memory if m.type == "reflection"]
    assert len(ref) >= 1
    assert "trust" in ref[-1].event
    assert ref[-1].tone == "reluctant_trust"
    assert ref[-1].tone_key == "conflicted"


def test_a_reflection_without_a_closing_mark_is_kept() -> None:
    game = _game()
    apply_director_guidance(
        game,
        make_director_guidance(
            npc_reflections=keyed_reflections(
                make_npc_reflection(
                    npc_id="npc_1",
                    reflection="Kira is beginning to trust the player",
                    tone_key="conflicted",
                    updated_description="Archivist with ink on her hands",
                )
            ),
        ),
    )
    kira = game.npcs[0]
    assert [m.event for m in kira.memory if m.type == "reflection"] == ["Kira is beginning to trust the player"]
    assert kira.description == "Archivist with ink on her hands"


def test_reflection_fills_empty_agenda_instinct() -> None:
    game = _game()
    apply_director_guidance(
        game,
        make_director_guidance(
            npc_reflections=keyed_reflections(
                make_npc_reflection(
                    npc_id="npc_2",
                    reflection="Borin is watching carefully.",
                    tone_key="neutral",
                    agenda="survive at any cost",
                    instinct="goes quiet when cornered",
                )
            ),
        ),
    )
    borin = game.npcs[1]
    assert borin.agenda == "survive at any cost"
    assert borin.instinct == "goes quiet when cornered"


def test_reflection_does_not_overwrite_existing_agenda() -> None:
    game = _game()
    apply_director_guidance(
        game,
        make_director_guidance(
            npc_reflections=keyed_reflections(
                make_npc_reflection(
                    npc_id="npc_1",
                    reflection="Kira reconsiders her goals.",
                    tone_key="conflicted",
                    agenda="new agenda",
                )
            ),
        ),
    )
    assert game.npcs[0].agenda == "protect archives"


def test_reflection_updates_stale_agenda() -> None:
    game = _game()
    apply_director_guidance(
        game,
        make_director_guidance(
            npc_reflections=keyed_reflections(
                make_npc_reflection(
                    npc_id="npc_1",
                    reflection="Kira shifts her priorities.",
                    tone_key="conflicted",
                    updated_agenda="find the truth",
                )
            ),
        ),
    )
    assert game.npcs[0].agenda == "find the truth"


def test_reflection_updates_arc() -> None:
    game = _game()
    apply_director_guidance(
        game,
        make_director_guidance(
            npc_reflections=keyed_reflections(
                make_npc_reflection(
                    npc_id="npc_1",
                    reflection="Kira is conflicted.",
                    tone_key="conflicted",
                    updated_arc="Torn between loyalty and self-preservation.",
                )
            ),
        ),
    )
    assert game.npcs[0].arc == "Torn between loyalty and self-preservation."


def test_reflection_updates_description() -> None:
    game = _game()
    apply_director_guidance(
        game,
        make_director_guidance(
            npc_reflections=keyed_reflections(
                make_npc_reflection(
                    npc_id="npc_1",
                    reflection="Kira has changed.",
                    tone_key="conflicted",
                    updated_description="Battle-scarred archivist with haunted eyes.",
                )
            ),
        ),
    )
    assert "Battle-scarred" in game.npcs[0].description


def test_unreflected_npcs_get_reset() -> None:
    game = _game()

    apply_director_guidance(
        game,
        make_director_guidance(
            npc_reflections=keyed_reflections(
                make_npc_reflection(
                    npc_id="npc_1",
                    reflection="Kira is evolving.",
                    tone_key="conflicted",
                )
            ),
        ),
    )

    assert game.npcs[1].needs_reflection is False
    assert game.npcs[1].importance_accumulator == 31


def test_should_call_on_miss() -> None:
    game = _game()
    assert (
        should_call_director(game, roll_result="MISS", chaos_used=False, new_npcs_found=False, revelation_landed=False)
        == "miss"
    )


def test_should_call_on_chaos() -> None:
    game = _game()
    assert (
        should_call_director(game, roll_result="dialog", chaos_used=True, new_npcs_found=False, revelation_landed=False)
        == "chaos"
    )


def test_should_call_on_reflection_needed() -> None:
    game = _game()
    reason = should_call_director(
        game, roll_result="dialog", chaos_used=False, new_npcs_found=False, revelation_landed=False
    )
    assert reason is not None
    assert "reflection" in reason


def test_should_call_on_interval() -> None:
    game = _game()
    game.npcs = []
    game.narrative.scene_count = 9
    assert (
        should_call_director(
            game, roll_result="dialog", chaos_used=False, new_npcs_found=False, revelation_landed=False
        )
        == "interval"
    )


def test_should_call_returns_none_when_no_trigger() -> None:
    game = _game()
    game.npcs = []
    game.narrative.scene_count = 7
    assert (
        should_call_director(
            game, roll_result="dialog", chaos_used=False, new_npcs_found=False, revelation_landed=False
        )
        is None
    )


def test_reset_stale_reflection_flags() -> None:
    game = _game()

    acc_before = {npc.id: npc.importance_accumulator for npc in game.npcs}
    reset_stale_reflection_flags(game)
    for npc in game.npcs:
        assert npc.needs_reflection is False
        assert npc.importance_accumulator == acc_before[npc.id]


_ANSWER: dict[str, object] = {
    "scene_summary": "Tense.",
    "narrator_guidance": "Build tension.",
    "npc_guidance": [],
    "npc_reflections": {},
    "arc_notes": "Progressing.",
}


@pytest.mark.parametrize(
    "wrong",
    [
        {"narrator_guidance": None},
        {"npc_guidance": {"npc_1": "Kira should test loyalty."}},
        {"npc_reflections": {"npc_1": {"reflection": "Kira trusts the player."}}},
        {"arc_notes": 3},
    ],
)
def test_a_director_answer_with_a_value_of_another_type_changes_no_guidance(wrong: dict[str, object]) -> None:
    game = make_test_game()
    game.narrative.session_log.append(make_scene_log_entry(scene=5, summary="Last"))
    game.npcs[0].needs_reflection = True
    run_deferred_director(MockProvider(json.dumps(_ANSWER | wrong)), game, DirectorCall(narration="Text."))
    assert game.narrative.director_guidance == director.new_guidance()
    assert not game.narrative.session_log[-1].rich_summary
    assert game.npcs[0].needs_reflection is False
    assert [m.type for m in game.npcs[0].memory] == []


def test_run_deferred_director_applies_guidance() -> None:
    provider = MockProvider(json.dumps(_ANSWER))
    game = make_test_game()
    game.narrative.session_log.append(make_scene_log_entry(scene=5, summary="Last"))
    run_deferred_director(
        provider,
        game,
        DirectorCall(narration="Text."),
    )
    assert game.narrative.director_guidance.narrator_guidance == "Build tension."


def test_run_deferred_director_survives_api_error() -> None:
    provider = MockProvider(fail=True)
    game = make_test_game()
    run_deferred_director(
        provider,
        game,
        DirectorCall(narration="text"),
    )


def test_the_director_reads_the_antagonist_and_its_own_last_arc_notes() -> None:
    game = _game()
    game.narrative.story_blueprint = make_blueprint(
        antagonist_force="The tide-priests", acts=[make_act(scene_range=[1, 10])]
    )
    game.narrative.director_guidance.arc_notes = "Watch the ledger."
    prompt = build_director_prompt(game, "Text.")
    assert 'antagonist="The tide-priests"' in prompt
    assert "<arc_notes>Watch the ledger.</arc_notes>" in prompt
