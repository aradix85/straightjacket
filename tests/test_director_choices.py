import json

from typing_extensions import override

from straightjacket.engine.ai.provider_base import AICallSpec, AIResponse
from straightjacket.engine.ai.schemas import get_director_output_schema
from straightjacket.engine.director import call_director
from tests._helpers import json_list, json_object, make_game_state, make_npc
from tests._mocks import ScriptedProvider

_SCALAR_MINIMUMS: dict[str, object] = {
    "array": [],
    "integer": 0,
    "number": 0,
    "boolean": False,
    "null": None,
    "string": "",
}


def _minimal(schema: dict[str, object]) -> object:
    if "anyOf" in schema:
        options = json_list(schema, "anyOf")
        return None if {"type": "null"} in options else _minimal(json_object(options, 0))
    if "enum" in schema:
        return json_list(schema, "enum")[0]
    kind = schema["type"]
    if kind == "object":
        return {key: _minimal(json_object(value)) for key, value in json_object(schema, "properties").items()}
    assert isinstance(kind, str)
    return _SCALAR_MINIMUMS[kind]


class _Director(ScriptedProvider):
    def __init__(self) -> None:
        self.schemas: list[dict[str, object]] = []

    @override
    def create_message(self, spec: AICallSpec) -> AIResponse:
        if spec.json_schema is None:
            return AIResponse(content="", usage={"input_tokens": 0, "output_tokens": 0})
        self.schemas.append(spec.json_schema)
        return AIResponse(content=json.dumps(_minimal(spec.json_schema)), usage={"input_tokens": 0, "output_tokens": 0})


def _reflections(schema: dict[str, object]) -> dict[str, object]:
    return json_object(schema, "properties", "npc_reflections")


def test_the_director_may_reflect_only_on_the_npcs_chosen_for_reflection() -> None:
    game = make_game_state()
    game.npcs = [
        make_npc(id="npc_1", name="Kira", needs_reflection=True, agenda="Hold the pass", instinct="Strikes first"),
        make_npc(id="npc_2", name="Borin", needs_reflection=False, agenda="Sell the map", instinct="Lies easily"),
    ]
    provider = _Director()
    call_director(provider, game, "Kira watches the pass while Borin counts coins.")
    reflections = _reflections(provider.schemas[-1])
    assert list(json_object(reflections, "properties")) == ["npc_1"]
    assert reflections["required"] == ["npc_1"]
    assert reflections["additionalProperties"] is False
    assert "npc_id" not in json_object(reflections, "properties", "npc_1", "properties")


def test_without_chosen_npcs_there_is_no_reflection_to_write() -> None:
    reflections = _reflections(get_director_output_schema([]))
    assert reflections["properties"] == {}
    assert reflections["required"] == []
