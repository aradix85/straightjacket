from dataclasses import replace

from straightjacket.engine.ai.provider_base import AIProvider, NarrationSink
from straightjacket.engine.engine_loader import eng
from straightjacket.engine.game.turn import build_scene_context, play_to_the_ending, resolve_and_narrate_action
from straightjacket.engine.game.turn_types import BurnOffer, PlayedTurn, Question, RerollOffer, RolledTurn
from straightjacket.engine.models import GameState
from straightjacket.engine.prompt_loader import get_prompt
from straightjacket.engine.ruleset.make_move import RollOutcome, track_rolled
from straightjacket.engine.ruleset.meters import cap_momentum, reset_momentum


def take_up(provider: AIProvider, game: GameState, question: Question, stream: NarrationSink | None) -> PlayedTurn:
    if isinstance(question, BurnOffer):
        return _burn_momentum(provider, game, question)
    if isinstance(question, RerollOffer):
        return _reroll(provider, game, question)
    return play_to_the_ending(provider, game, question, stream)


def _burn_momentum(provider: AIProvider, game: GameState, offer: BurnOffer) -> PlayedTurn:
    game.restore(offer.turn.resume_snapshot)
    reset_momentum(game)
    burned = eng().ai_text.narrator_defaults["momentum_burn_injection"]
    turn = replace(
        offer.turn,
        roll=replace(offer.turn.roll, result=offer.new_result),
        narrator_note=f"{offer.turn.narrator_note}\n{burned}".lstrip(),
        label=get_prompt("history_label_burn"),
    )
    return _play_from_the_roll(provider, game, turn)


def _reroll(provider: AIProvider, game: GameState, offer: RerollOffer) -> PlayedTurn:
    game.restore(offer.turn.resume_snapshot)
    cap_momentum(game)
    return _play_from_the_roll(provider, game, replace(offer.turn, roll=offer.reroll.roll))


def _play_from_the_roll(provider: AIProvider, game: GameState, turn: RolledTurn) -> PlayedTurn:
    ctx = build_scene_context(
        provider,
        game,
        turn.brain,
        turn.player_words,
        turn.scene_setup,
        pending_random_events=list(turn.random_events),
        facts=list(turn.facts),
        summary_label=turn.label,
        stream=None,
        narrator_note=turn.narrator_note,
    )
    track = track_rolled(game, turn.brain, turn.ds_move)
    return resolve_and_narrate_action(ctx, RollOutcome(roll=turn.roll, ds_move=turn.ds_move, track=track, reroll=None))
