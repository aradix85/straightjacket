import asyncio
import json

import pytest

from straightjacket.engine.models import (
    GameState,
)
from tests._helpers import friendly_kira, make_clock, make_game_state, make_memory, make_npc, make_progress_track
from tests.elvira.elvira_bot.invariants import assert_game_state
from tests.elvira.elvira_bot.recorder import record_turn
from tests.elvira.elvira_bot.ws_runner import WsClient


@pytest.fixture(name="game")
def fixture_game() -> GameState:
    g = make_game_state(
        player_name="Elvira",
        setting_id="starforged",
        setting_genre="starforged",
    )
    g.resources.meters["health"] = 4
    g.resources.meters["spirit"] = 3
    g.resources.meters["supply"] = 5
    g.resources.meters["momentum"] = 3
    g.world.current_location = "The Docks"
    g.world.time_of_day = "evening"
    g.world.chaos_factor = 6
    g.world.combat_position = ""
    g.narrative.scene_count = 5
    g.npcs = [
        friendly_kira(
            status="active",
            agenda="Trade",
            instinct="Cautious",
            memory=[make_memory(scene=1, event="Met at docks", emotional_weight="neutral", importance=3)],
        ),
        make_npc(id="npc_2", name="Ghost", status="deceased", disposition="neutral"),
    ]
    g.world.clocks = [make_clock(name="Doom", clock_type="threat", segments=6, filled=3)]
    g.progress_tracks = [
        make_progress_track(id="vow_find_truth", name="Find the Truth", track_type="vow", rank="dangerous", ticks=16),
        make_progress_track(id="connection_npc_1", name="Kira", track_type="connection", rank="dangerous", ticks=8),
    ]
    return g


def test_a_turn_record_keeps_the_state_and_the_npcs_in_play(game: GameState) -> None:
    game.world.combat_position = "in_control"
    record = record_turn(game, 1, "I look around.", "The docks are quiet.", None)
    state = record.state_after
    assert (state.meters["health"], state.chaos, state.scene) == (4, 6, 5)
    assert (state.active_progress_tracks, state.combat_position) == (2, "in_control")
    [kira] = record.npcs
    assert (kira.name, kira.disposition, kira.memory_count, kira.agenda) == ("Kira", "friendly", 1, "Trade")


class TestInvariants:
    @staticmethod
    def test_clean_game_no_violations(game: GameState) -> None:
        violations = assert_game_state(game, turn=1)
        assert not violations

    @staticmethod
    def test_catches_bad_health(game: GameState) -> None:
        game.resources.meters["health"] = -1
        violations = assert_game_state(game, turn=1)
        assert any("health" in v for v in violations)

    @staticmethod
    def test_catches_bad_disposition(game: GameState) -> None:
        game.npcs[0].disposition = "invalid"
        violations = assert_game_state(game, turn=1)
        assert any("disposition" in v for v in violations)


def test_waiting_for_one_message_keeps_the_others_for_later_without_reading_them_again() -> None:
    class _Socket:
        def __init__(self, *messages: dict[str, str]) -> None:
            self.queue = [json.dumps(m) for m in messages]
            self.sent: list[str] = []
            self.closed = False

        async def send(self, message: str) -> None:
            self.sent.append(message)

        async def recv(self) -> str:
            if not self.queue:
                await asyncio.sleep(3600)
            return self.queue.pop(0)

        async def close(self) -> None:
            self.closed = True

    async def play() -> list[object]:
        client = WsClient(_Socket({"type": "game_over"}, {"type": "debug_state"}, {"type": "status"}))
        async with asyncio.timeout(1):
            wanted = await client.recv_until("debug_state")
            later = [await client.recv(), await client.recv()]
        return [wanted["type"], *(m["type"] for m in later)]

    assert asyncio.run(play()) == ["debug_state", "game_over", "status"]
