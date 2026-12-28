import copy

from straightjacket.engine.ai.brain import call_brain
from straightjacket.engine.ai.provider_base import AIProvider, NarrationSink
from straightjacket.engine.engine_loader import eng
from straightjacket.engine.game.action_resolution import resolve_action_phase
from straightjacket.engine.game.finalization import narrate_scene, update_crisis
from straightjacket.engine.game.scene_finalization import finalize_scene
from straightjacket.engine.game.turn_types import (
    ActionResolution,
    BurnOffer,
    EndingQuestion,
    PlayedTurn,
    RerollOffer,
    RolledTurn,
    SceneContext,
    TurnToPlay,
)
from straightjacket.engine.gamemaster.clocks import check_npc_agency, purge_old_fired_clocks
from straightjacket.engine.gamemaster.facts import (
    clear_facts_settled_by_hit,
    overrule_facts_by_hit,
    release_absent_target,
    remember_facts,
    settle_facts_by_miss,
)
from straightjacket.engine.gamemaster.generation import generate_place_on_arrival, resolve_turn_facts
from straightjacket.engine.gamemaster.moves import asks_the_oracle, is_dialog_branch, roll_oracle_answer
from straightjacket.engine.gamemaster.npc.activation import activate_npcs_for_prompt
from straightjacket.engine.gamemaster.npc.lifecycle import reactivate_npc
from straightjacket.engine.gamemaster.npc.matching import find_npc
from straightjacket.engine.gamemaster.questions import answers, outcome_of
from straightjacket.engine.gamemaster.random_events import drain_pending_events
from straightjacket.engine.gamemaster.scene import check_scene
from straightjacket.engine.gamemaster.world import apply_brain_location_time
from straightjacket.engine.logging_util import log
from straightjacket.engine.models import (
    BrainResult,
    GameState,
    RandomEvent,
    ResolvedFact,
    SceneLogEntry,
    SceneSetup,
    TurnSnapshot,
)
from straightjacket.engine.prompt_action import build_action_prompt
from straightjacket.engine.prompt_dialog import build_dialog_prompt
from straightjacket.engine.prompt_loader import get_prompt
from straightjacket.engine.prompt_shared import PromptScene, TurnEvents
from straightjacket.engine.ruleset.abilities import vow_that_would_end_the_story
from straightjacket.engine.ruleset.config import rules
from straightjacket.engine.ruleset.consequences import consequence_texts, generate_consequence_sentences
from straightjacket.engine.ruleset.make_move import RollOutcome, make_move_without_roll, plays_without_roll, roll_move
from straightjacket.engine.ruleset.meters import cap_momentum, momentum
from straightjacket.engine.ruleset.move_outcome import make_due_bond_test, make_follow_up_moves
from straightjacket.engine.ruleset.moves import get_moves
from straightjacket.engine.ruleset.outcome_result import new_outcome
from straightjacket.engine.ruleset.rolls import can_burn_momentum
from straightjacket.engine.ruleset.suffer import tick_dying_clock
from straightjacket.engine.ruleset.threats import advance_threat_by_id, resolve_full_menace, take_pending_threat_events
from straightjacket.engine.ruleset.tracks import move_made
from straightjacket.engine.story_state import land_revelation


def process_turn(
    provider: AIProvider,
    game: GameState,
    player_message: str,
    stream: NarrationSink | None,
) -> PlayedTurn | EndingQuestion:
    if game.game_over:
        msg = (
            "process_turn called on a game with game_over=True. "
            "Caller must continue the campaign through succession before requesting another turn."
        )
        raise RuntimeError(msg)

    _begin_turn(game, player_message)
    scene_setup = _scene_to_play(game)
    last_told = game.last_turn_snapshot
    snapshot = game.snapshot()
    snapshot.player_input = player_message
    snapshot.scene_setup = scene_setup
    game.last_turn_snapshot = snapshot

    turn = TurnToPlay(
        player_words=player_message,
        scene_setup=scene_setup,
        earlier=None,
        earlier_places=[],
        narrator_note="",
        label=get_prompt("history_label_action"),
    )
    result = _play_turn(provider, game, turn, stream)
    if isinstance(result, EndingQuestion):
        game.last_turn_snapshot = last_told
        game.narrative.waiting_scene = scene_setup
    return result


def _scene_to_play(game: GameState) -> SceneSetup:
    waiting = game.narrative.waiting_scene
    game.narrative.waiting_scene = None
    if waiting is not None:
        log(f"[Turn] The scene test of the turn that was taken back holds: {waiting.scene_type}")
        return waiting
    scene_setup = check_scene(game)
    _advance_threats_targeted_by(game, drain_pending_events())
    return scene_setup


def replay_turn(
    provider: AIProvider,
    game: GameState,
    player_message: str,
    narrator_note: str,
) -> PlayedTurn | EndingQuestion:
    snap = game.last_turn_snapshot
    if snap is None or snap.scene_setup is None:
        msg = "replay_turn needs the snapshot of a played turn, taken after its scene test"
        raise ValueError(msg)
    as_told, earlier = game.snapshot(), copy.deepcopy(snap)
    turn = TurnToPlay(
        player_words=player_message,
        scene_setup=snap.scene_setup,
        earlier=earlier,
        earlier_places=list(game.world.places),
        narrator_note=narrator_note,
        label=get_prompt("history_label_corrected"),
    )
    _go_back_to(game, snap)
    snap.player_input = player_message
    log(
        f"[Turn] Replaying scene {game.narrative.scene_count + 1} "
        f"| Player: {player_message[: eng().truncations.log_long]}"
    )

    result = _play_turn(provider, game, turn, None)
    if isinstance(result, EndingQuestion):
        game.restore(as_told)
        game.last_turn_snapshot = copy.deepcopy(earlier)
    return result


def play_to_the_ending(
    provider: AIProvider, game: GameState, question: EndingQuestion, stream: NarrationSink | None
) -> PlayedTurn:
    asked = copy.deepcopy(question)
    _go_back_to(game, asked.snapshot)
    return _play_as_read(provider, game, asked.brain, asked.turn, stream)


def _go_back_to(game: GameState, snap: TurnSnapshot) -> None:
    game.restore(snap)
    cap_momentum(game)
    game.last_turn_snapshot = snap


def _play_turn(
    provider: AIProvider, game: GameState, turn: TurnToPlay, stream: NarrationSink | None
) -> PlayedTurn | EndingQuestion:
    brain = _run_brain_phase(provider, game, turn.player_words)
    _sanitize_brain_output(game, brain)
    vow = None if is_dialog_branch(brain) else vow_that_would_end_the_story(game, move_made(game, brain))
    if vow is not None:
        log(f"[Turn] Fulfilling '{vow.name}' would end the story; the turn waits for the player's yes")
        return EndingQuestion(vow=vow.name, brain=brain, turn=turn, snapshot=_snapshot_of_turn(game))
    return _play_as_read(provider, game, brain, turn, stream)


def _play_as_read(
    provider: AIProvider, game: GameState, brain: BrainResult, turn: TurnToPlay, stream: NarrationSink | None
) -> PlayedTurn:
    earlier = turn.earlier
    moved = _apply_brain_state_mutations(game, brain)
    generate_place_on_arrival(game, brain, moved=moved, earlier=turn.earlier_places)
    if earlier is not None:
        remember_facts(game, earlier.facts)
    facts, pending_random_events = _resolve_brain_requests(game, brain)
    release_absent_target(brain, facts)

    ctx = build_scene_context(
        provider,
        game,
        brain,
        turn.player_words,
        turn.scene_setup,
        pending_random_events=pending_random_events,
        facts=facts,
        summary_label=turn.label,
        stream=stream,
        narrator_note=turn.narrator_note,
    )

    if is_dialog_branch(brain) or plays_without_roll(brain.move):
        return _process_unrolled_turn(ctx)

    game.narrative.scene_count += 1

    roll_outcome = roll_move(game, brain, earlier.roll if earlier is not None else None)
    _snapshot_of_turn(game).roll = roll_outcome.roll
    question = _offer_after(ctx, roll_outcome)
    played = resolve_and_narrate_action(ctx, roll_outcome)
    played.question = question
    return played


def _sanitize_brain_output(game: GameState, brain: BrainResult) -> None:
    if is_dialog_branch(brain) or brain.stat != eng().ai_text.no_stat or brain.move in get_moves(game.setting_id):
        return
    if rules().engine_moves[brain.move].is_action_roll:
        log(f"[Brain] {brain.move!r} names no stat; it plays as dialog")
        brain.dialog_only = True


def _snapshot_of_turn(game: GameState) -> TurnSnapshot:
    snapshot = game.last_turn_snapshot
    if snapshot is None:
        msg = "A turn runs only after its snapshot is taken"
        raise ValueError(msg)
    return snapshot


def _keep_what_the_turn_told(game: GameState, events: TurnEvents) -> None:
    snapshot = _snapshot_of_turn(game)
    snapshot.random_events = list(events.random_events)
    snapshot.threat_events = list(events.threat_events)
    snapshot.clock_fill_results = list(events.clock_fill_results)
    snapshot.npc_agency = list(events.npc_agency)
    snapshot.revelation = events.revelation


def _begin_turn(game: GameState, player_message: str) -> None:
    log(f"[Turn] Scene {game.narrative.scene_count + 1} | Player: {player_message[: eng().truncations.log_long]}")
    drain_pending_events()
    purge_old_fired_clocks(game)


def _run_brain_phase(provider: AIProvider, game: GameState, player_message: str) -> BrainResult:
    brain = call_brain(provider, game, player_message)
    _snapshot_of_turn(game).brain = brain
    return brain


def _advance_threats_targeted_by(game: GameState, events: list[RandomEvent]) -> None:
    for event in events:
        if event.target_id and any(t.id == event.target_id for t in game.threats):
            advance_threat_by_id(game, event.target_id)


def _resolve_brain_requests(game: GameState, brain: BrainResult) -> tuple[list[ResolvedFact], list[RandomEvent]]:
    facts = resolve_turn_facts(game, brain)
    _snapshot_of_turn(game).facts = list(facts)
    pending_random_events = drain_pending_events()
    _advance_threats_targeted_by(game, pending_random_events)
    return facts, pending_random_events


def _apply_brain_state_mutations(game: GameState, brain: BrainResult) -> bool:
    tid = brain.target_npc
    if tid:
        target = find_npc(game, tid)
        if target and target.status == "background":
            reactivate_npc(target, reason=f"targeted by player in scene {game.narrative.scene_count + 1}")
    return apply_brain_location_time(game, brain)


def build_scene_context(
    provider: AIProvider,
    game: GameState,
    brain: BrainResult,
    player_message: str,
    scene_setup: SceneSetup,
    *,
    pending_random_events: list[RandomEvent],
    facts: list[ResolvedFact],
    summary_label: str,
    stream: NarrationSink | None,
    narrator_note: str,
) -> SceneContext:
    activated_npcs, mentioned_npcs = activate_npcs_for_prompt(game, brain, player_message)
    return SceneContext(
        provider=provider,
        game=game,
        brain=brain,
        scene=PromptScene(
            player_words=player_message,
            scene_setup=scene_setup,
            activated_npcs=activated_npcs,
            mentioned_npcs=mentioned_npcs,
        ),
        revelation=None,
        facts=facts,
        summary_label=summary_label,
        pending_random_events=pending_random_events,
        stream=stream,
        narrator_note=narrator_note,
    )


def _unrolled_result(brain: BrainResult) -> str:
    if asks_the_oracle(brain.move):
        return "oracle"
    return "dialog" if is_dialog_branch(brain) else "unrolled_move"


def _history_key(result: str) -> str:
    if result == "oracle":
        return "history_oracle"
    return "history_dialog" if result == "dialog" else "history_unrolled_move"


def _process_unrolled_turn(ctx: SceneContext) -> PlayedTurn:
    game = ctx.game
    brain = ctx.brain
    result = _unrolled_result(brain)
    is_oracle = result == "oracle"
    game.narrative.scene_count += 1
    _snapshot_of_turn(game).roll = None

    oracle_answer = roll_oracle_answer(game) if is_oracle and not ctx.facts else ""

    pending_fills = list(game.world.pending_clock_fills)
    game.world.pending_clock_fills.clear()
    npc_agency, agency_clock_events, agency_fill_results = check_npc_agency(game)
    pending_fills.extend(agency_fill_results)
    engine_moves = make_move_without_roll(game, brain) if result == "unrolled_move" else new_outcome()
    make_due_bond_test(game, brain.target_npc, None, engine_moves)
    tick_dying_clock(game, engine_moves)
    threat_events = take_pending_threat_events(game)
    threat_events.extend(resolve_full_menace(game, engine_moves))
    make_follow_up_moves(game, engine_moves)
    update_crisis(game)
    ctx.revelation = land_revelation(game, outcome_of(result))
    events = TurnEvents(
        random_events=ctx.pending_random_events,
        threat_events=threat_events,
        clock_fill_results=pending_fills,
        npc_agency=npc_agency,
        revelation=ctx.revelation,
    )
    _keep_what_the_turn_told(game, events)

    prompt = build_dialog_prompt(
        game,
        brain,
        ctx.scene,
        events,
        result=result,
        oracle_answer=oracle_answer,
        consequence_texts=consequence_texts(engine_moves.consequences, game, brain),
        facts=ctx.facts,
    )
    prompt = _with_narrator_note(prompt, ctx.narrator_note)
    narration = narrate_scene(
        ctx.provider,
        game,
        prompt,
        stream=ctx.stream,
    )

    _snapshot_of_turn(game).narration = narration

    director_call = finalize_scene(
        ctx,
        narration,
        log_entry=SceneLogEntry(
            scene=game.narrative.scene_count,
            scene_type=ctx.scene.scene_setup.scene_type,
            summary=brain.player_intent or ctx.scene.player_words,
            move=brain.move,
            result=result,
            consequences=engine_moves.consequences,
            position="",
            effect="",
            rich_summary="",
            oracle_answer=oracle_answer,
        ),
        pacing_type="breather",
        prompt_summary=get_prompt(
            _history_key(result),
            intent=(brain.player_intent or ctx.scene.player_words)[: eng().truncations.log_medium],
        ),
        agency_clock_events=agency_clock_events,
        threat_events=threat_events,
    )
    return PlayedTurn(narration=narration, question=None, director_call=director_call)


def _offer_after(ctx: SceneContext, roll_outcome: RollOutcome) -> BurnOffer | RerollOffer | None:
    if roll_outcome.reroll is not None:
        return RerollOffer(turn=_rolled_turn(ctx, roll_outcome), reroll=roll_outcome.reroll)
    return _offer_momentum_burn(ctx, roll_outcome)


def _offer_momentum_burn(ctx: SceneContext, roll_outcome: RollOutcome) -> BurnOffer | None:
    game = ctx.game
    roll = roll_outcome.roll
    if roll_outcome.ds_move is not None and not roll_outcome.ds_move.allow_momentum_burn:
        return None
    new_result = can_burn_momentum(game, roll)
    if new_result is None:
        return None
    return BurnOffer(turn=_rolled_turn(ctx, roll_outcome), new_result=new_result, cost=momentum(game))


def _rolled_turn(ctx: SceneContext, roll_outcome: RollOutcome) -> RolledTurn:
    return RolledTurn(
        roll=roll_outcome.roll,
        brain=ctx.brain,
        player_words=ctx.scene.player_words,
        scene_setup=ctx.scene.scene_setup,
        ds_move=roll_outcome.ds_move,
        random_events=list(ctx.pending_random_events),
        facts=list(ctx.facts),
        narrator_note=ctx.narrator_note,
        label=ctx.summary_label,
        resume_snapshot=ctx.game.snapshot(),
    )


def resolve_and_narrate_action(ctx: SceneContext, roll_outcome: RollOutcome) -> PlayedTurn:
    action_res = resolve_action_phase(ctx.game, ctx.brain, roll_outcome)
    outcome = answers().outcome(roll_outcome.roll.result)
    clear_facts_settled_by_hit(ctx.game, ctx.facts, outcome)
    ctx.facts = overrule_facts_by_hit(ctx.game, ctx.facts, outcome)
    ctx.facts = settle_facts_by_miss(ctx.game, ctx.facts, ctx.brain.move, outcome)
    ctx.revelation = land_revelation(ctx.game, outcome)
    return _narrate_action_and_finalize(ctx, roll_outcome, action_res)


def _with_narrator_note(prompt: str, note: str) -> str:
    marker = get_prompt("block_task_marker")
    return prompt.replace(marker, f"{note}\n{marker}") if note else prompt


def _narrate_action_and_finalize(
    ctx: SceneContext,
    roll_outcome: RollOutcome,
    action_res: ActionResolution,
) -> PlayedTurn:
    game = ctx.game
    brain = ctx.brain
    roll = roll_outcome.roll
    player_message = ctx.scene.player_words

    consequence_sentences = generate_consequence_sentences(
        action_res.consequences, action_res.clock_events, game, brain
    )
    events = TurnEvents(
        random_events=ctx.pending_random_events,
        threat_events=action_res.threat_events,
        clock_fill_results=action_res.clock_fill_results,
        npc_agency=action_res.npc_agency,
        revelation=ctx.revelation,
    )
    _keep_what_the_turn_told(game, events)

    prompt = build_action_prompt(
        game,
        brain,
        roll,
        ctx.scene,
        events,
        consequences=action_res.consequences,
        consequence_sentences=consequence_sentences,
        position=action_res.position,
        effect=action_res.effect,
        facts=ctx.facts,
    )
    prompt = _with_narrator_note(prompt, ctx.narrator_note)
    narration = narrate_scene(
        ctx.provider,
        game,
        prompt,
        stream=ctx.stream,
    )

    snapshot = _snapshot_of_turn(game)
    snapshot.roll = roll
    snapshot.narration = narration

    director_call = finalize_scene(
        ctx,
        narration,
        log_entry=SceneLogEntry(
            scene=game.narrative.scene_count,
            scene_type=ctx.scene.scene_setup.scene_type,
            summary=brain.player_intent or player_message,
            move=brain.move,
            result=roll.result,
            consequences=action_res.consequences,
            clock_events=action_res.clock_events,
            position=action_res.position,
            effect=action_res.effect,
            rich_summary="",
            oracle_answer="",
        ),
        pacing_type="action",
        prompt_summary=get_prompt(
            "history_action",
            label=ctx.summary_label,
            result=roll.result,
            intent=(brain.player_intent or player_message)[: eng().truncations.log_medium],
        ),
        agency_clock_events=action_res.agency_clock_events,
        threat_events=action_res.threat_events,
    )
    return PlayedTurn(narration=narration, question=None, director_call=director_call)
