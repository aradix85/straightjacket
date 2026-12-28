from __future__ import annotations

import json
from itertools import starmap
from typing import TYPE_CHECKING

from typing_extensions import override

from straightjacket.engine.ai.provider_base import AIResponse
from straightjacket.engine.game import PlayedTurn, start_new_game, turn
from straightjacket.engine.models import RollResult
from straightjacket.engine.ruleset import make_move
from straightjacket.engine.ruleset.character import CreationData
from straightjacket.engine.setting.packages import load_package
from tests._helpers import json_at, json_object, make_scene_setup
from tests._mocks import ScriptedProvider

if TYPE_CHECKING:
    from collections.abc import Callable, Sequence

    import pytest

    from straightjacket.engine.ai.provider_base import AICallSpec
    from straightjacket.engine.game import EndingQuestion
    from straightjacket.engine.models import GameState

OPENING_TEXT = "The opening scene settles around you."
STAT_ORDER = ("edge", "heart", "iron", "shadow", "wits")


def _json(payload: dict[str, object]) -> AIResponse:
    return AIResponse(content=json.dumps(payload), usage={"input_tokens": 10, "output_tokens": 10})


def _properties(spec: AICallSpec) -> dict[str, object]:
    return json_object(spec.json_schema, "properties") if spec.json_schema else {}


class OpeningProvider(ScriptedProvider):
    def __init__(self, npcs: Sequence[tuple[str, str, str]], location: str) -> None:
        self.npcs = list(npcs)
        self.location = location
        self.calls: list[AICallSpec] = []

    @override
    def create_message(self, spec: AICallSpec) -> AIResponse:
        self.calls.append(spec)
        props = _properties(spec)
        if "central_conflict" in props:
            return _json(_voicing(props))
        if "scene_context" in props:
            return _json(
                {
                    "npcs": list(starmap(opening_npc, self.npcs)),
                    "location": self.location,
                    "scene_context": "",
                    "memory_updates": [],
                    "deceased_npcs": [],
                }
            )
        return AIResponse(content=OPENING_TEXT, usage={"input_tokens": 10, "output_tokens": 10})


def opening_npc(name: str, description: str, disposition: str) -> dict[str, object]:
    return {
        "name": name,
        "description": description,
        "agenda": "",
        "instinct": "",
        "secrets": [],
        "disposition": disposition,
    }


def _min_items(props: dict[str, object], name: str) -> int:
    count = json_at(props, name, "minItems")
    assert isinstance(count, int)
    return count


def _voicing(props: dict[str, object]) -> dict[str, object]:
    return {
        "central_conflict": "A buried record threatens the settlement",
        "antagonist_force": "The ones who buried it",
        "thematic_thread": "What a place chooses to remember",
        "acts": [
            {"title": f"Act {i}", "goal": "g", "mood": "cold", "transition_trigger": "t"}
            for i in range(_min_items(props, "acts"))
        ],
        "revelations": [{"content": f"Revelation {i}"} for i in range(_min_items(props, "revelations"))],
        "possible_endings": [
            {"type": "earned", "description": f"Ending {i}"} for i in range(_min_items(props, "possible_endings"))
        ],
    }


def brain_answer(**overrides: object) -> dict[str, object]:
    return {
        "move": "adventure/face_danger",
        "stat": "wits",
        "approach": "quietly",
        "target_npc": None,
        "dialog_only": False,
        "player_intent": "I slip past Mira into the archive vault",
        "world_addition": None,
        "location_change": {"name": "Archive Vault", "kind": "location"},
        "track_name": "Reach the vault",
        "track_rank": "dangerous",
        "target_track": None,
        "target_clock": None,
        "target_threat": None,
        "bonus_ids": [],
        "undetermined_facts": [],
        "boasts": [],
    } | overrides


def correction_answer(**overrides: object) -> dict[str, object]:
    return {
        "correction_source": "input_misread",
        "corrected_input": "I shoulder the vault door",
        "narrator_guidance": "The player used force, not finesse.",
        "director_useful": False,
        "state_ops": [],
    } | overrides


class TurnProvider(ScriptedProvider):
    def __init__(self, *brains: dict[str, object]) -> None:
        self.brains = list(brains)
        self.correction = correction_answer()
        self.calls: list[AICallSpec] = []
        self.narrations: list[str] = []
        self.prompts: list[str] = []

    @override
    def create_message(self, spec: AICallSpec) -> AIResponse:
        self.calls.append(spec)
        props = _properties(spec)
        if "move" in props:
            return _json(self.brains.pop(0) if len(self.brains) > 1 else self.brains[0])
        if "correction_source" in props:
            return _json(self.correction)
        if "new_npcs" in props:
            return _json({"new_npcs": [], "npc_renames": [], "npc_details": [], "deceased_npcs": [], "lore_npcs": []})
        if "scene_summary" in props:
            return _json(
                {
                    "scene_summary": "",
                    "narrator_guidance": "",
                    "npc_guidance": [],
                    "npc_reflections": {},
                    "arc_notes": "",
                }
            )
        text = f"Scene text number {len(self.narrations) + 1}. Dust drifts through the lamplight."
        if spec.log_role == "narrator":
            self.narrations.append(text)
            self.prompts.append(str(spec.messages[-1]["content"]))
        return AIResponse(content=text, usage={"input_tokens": 10, "output_tokens": 10})


def told_turn(result: PlayedTurn | EndingQuestion) -> PlayedTurn:
    assert isinstance(result, PlayedTurn)
    return result


def roll_of(game: GameState) -> RollResult | None:
    assert game.last_turn_snapshot is not None
    return game.last_turn_snapshot.roll


def fixed_roll(result: str) -> Callable[[str, int, str, int, int], RollResult]:
    def _roll(stat_name: str, stat_value: int, move: str, _momentum: int, _adds: int) -> RollResult:
        return RollResult(
            d1=1,
            c1=4,
            c2=5,
            stat_name=stat_name,
            stat_value=stat_value,
            action_score=1 + stat_value,
            result=result,
            move=move,
            match=False,
            thrown=[1, 4, 5],
            rerolls={},
            rerolled_by=[],
        )

    return _roll


def force_result(monkeypatch: pytest.MonkeyPatch, result: str) -> None:
    monkeypatch.setattr(make_move, "roll_action", fixed_roll(result))
    monkeypatch.setattr(turn, "check_scene", lambda _game: make_scene_setup(scene_type="expected"))


def creation_data(
    setting_id: str, *, stats: tuple[int, int, int, int, int], player_name: str, background_vow: str
) -> CreationData:
    return CreationData(
        setting_id=setting_id,
        tone=load_package(setting_id).default_tone,
        stats=dict(zip(STAT_ORDER, stats, strict=True)),
        player_name=player_name,
        pronouns="she/her",
        background_vow=background_vow,
        paths=[],
        backstory="",
        background_vow_rank="",
        vow_subject="",
        assets=[],
        truths={},
        wishes="",
        content_lines="",
    )


def create_game(
    setting_id: str,
    *,
    location: str,
    npcs: Sequence[tuple[str, str, str]],
    stats: tuple[int, int, int, int, int],
    player_name: str,
    background_vow: str,
) -> GameState:
    creation = creation_data(setting_id, stats=stats, player_name=player_name, background_vow=background_vow)
    game, _narration = start_new_game(OpeningProvider(npcs, location), creation)
    return game


def library_game(*more_npcs: tuple[str, str, str]) -> GameState:
    game = create_game(
        "classic",
        location="Abandoned Library",
        npcs=[("Mira", "Young archivist with ink-stained hands", "friendly"), *more_npcs],
        stats=(2, 2, 1, 1, 3),
        player_name="Kael",
        background_vow="Keep the archive whole",
    )
    game.resources.meters["momentum"] = 6
    return game


def drift_station_game() -> GameState:
    return create_game(
        "starforged",
        location="Drift Station",
        npcs=[("Kira Vance", "A pilot with a burned hand.", "friendly")],
        stats=(2, 2, 1, 1, 3),
        player_name="Aria",
        background_vow="Keep the station running",
    )


def hearthwood_game() -> GameState:
    return create_game(
        "starforged",
        location="Hearthwood",
        npcs=[("Kira", "A hunter.", "friendly")],
        stats=(2, 2, 1, 1, 3),
        player_name="Aria",
        background_vow="avenge sister",
    )
