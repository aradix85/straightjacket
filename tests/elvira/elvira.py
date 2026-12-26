import argparse
import asyncio
import logging
import os
import sys
from dataclasses import replace
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_ROOT = _HERE.parent.parent
sys.path.insert(0, str(_ROOT / "src"))
sys.path.insert(0, str(_ROOT))
os.environ.setdefault("STRAIGHTJACKET_USERS_DIR", str(_HERE / "users"))


_logger = logging.getLogger("rpg_engine")
if not _logger.handlers:
    _ch = logging.StreamHandler(sys.stdout)
    _ch.setFormatter(logging.Formatter("%(message)s"))
    _logger.setLevel(logging.DEBUG)
    _logger.addHandler(_ch)

from straightjacket.engine.config_loader import cfg
from tests.elvira.elvira_bot.ai_helpers import available_styles
from tests.elvira.elvira_bot.config import ElviraConfig, load_config
from tests.elvira.elvira_bot.console import show_on_console
from tests.elvira.elvira_bot.runner import run_session, selectable_settings
from tests.elvira.elvira_bot.ws_runner import run_ws_session

DEFAULT_CONFIG = _HERE / "elvira_config.yaml"


def scenario_cfg(bot_cfg: ElviraConfig, name: str) -> ElviraConfig:
    spec = bot_cfg.scenarios[name]
    session, behavior = bot_cfg.session, bot_cfg.bot_behavior
    return replace(
        bot_cfg,
        session=replace(
            session,
            scenario=name,
            max_turns=spec.turns,
            max_chapters=session.max_chapters if spec.max_chapters is None else spec.max_chapters,
        ),
        bot_behavior=replace(
            behavior,
            style=behavior.style if spec.style is None else spec.style,
            burn_momentum=behavior.burn_momentum if spec.burn_momentum is None else spec.burn_momentum,
        ),
    )


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Straightjacket — Elvira Test Player Bot")
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG, help="Path to elvira_config.yaml")
    parser.add_argument("--auto", action="store_true", help="Override: enable full auto mode")
    parser.add_argument("--turns", type=int, default=None, help="Override: max turns per chapter")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--ws", action="store_true", help="WebSocket mode: play through the server instead of direct engine calls"
    )
    parser.add_argument("--port", type=int, default=None, help="Server port for --ws mode (default: from config.yaml)")
    parser.add_argument(
        "--setting", type=str, default=None, help="Override: setting_id; random per run when empty in the config"
    )
    parser.add_argument(
        "--style",
        type=str,
        default=None,
        help="Override: play style; random per run when empty in the config",
    )
    parser.add_argument("--matrix", action="store_true", help="Play one session for every setting and style in turn")
    mode.add_argument(
        "--scenario",
        type=str,
        default=None,
        help="Play a prepared situation from the config, or 'all' (direct mode only)",
    )
    return parser.parse_args()


def main() -> None:
    show_on_console()
    args = _parse_args()

    bot_cfg = load_config(args.config)

    if args.setting:
        bot_cfg = replace(bot_cfg, game=replace(bot_cfg.game, setting_id=args.setting))
    if args.style:
        bot_cfg = replace(bot_cfg, bot_behavior=replace(bot_cfg.bot_behavior, style=args.style))
    _play(bot_cfg, args)


def _matrix_cfg(bot_cfg: ElviraConfig, setting_id: str, style: str) -> ElviraConfig:
    return replace(
        bot_cfg,
        game=replace(bot_cfg.game, setting_id=setting_id),
        bot_behavior=replace(bot_cfg.bot_behavior, style=style),
    )


def _play(bot_cfg: ElviraConfig, args: argparse.Namespace) -> None:
    if args.scenario:
        names = list(bot_cfg.scenarios) if args.scenario == "all" else [args.scenario]
        for name in names:
            run_session(scenario_cfg(bot_cfg, name), auto_override=args.auto, turns_override=args.turns)
        return

    if args.matrix:
        for setting_id in selectable_settings():
            for style in available_styles():
                run_cfg = _matrix_cfg(bot_cfg, setting_id, style)
                run_session(run_cfg, auto_override=args.auto, turns_override=args.turns)
        return

    if args.ws:
        port = cfg().server.port if args.port is None else args.port
        asyncio.run(run_ws_session(bot_cfg, auto_override=args.auto, turns_override=args.turns, port=port))
    else:
        run_session(bot_cfg, auto_override=args.auto, turns_override=args.turns)


if __name__ == "__main__":
    main()
