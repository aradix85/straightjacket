import asyncio
import ipaddress
import json
from collections.abc import AsyncGenerator, Awaitable, Callable
from contextlib import asynccontextmanager
from pathlib import Path
from typing import TYPE_CHECKING, TypeVar
from urllib.parse import urlparse

from starlette.applications import Starlette
from starlette.responses import FileResponse
from starlette.routing import Route, WebSocketRoute
from starlette.websockets import WebSocket, WebSocketDisconnect

from straightjacket.engine.engine_loader import eng
from straightjacket.engine.gamemaster.questions import install_answers
from straightjacket.engine.logging_util import log
from straightjacket.engine.ruleset import answers as ironsworn
from straightjacket.engine.serialization import build_strict, shaped
from straightjacket.i18n import all_strings, t
from straightjacket.web.handlers import (
    _send,
    handle_advance_asset,
    handle_burn_momentum,
    handle_correction,
    handle_create_player,
    handle_debug_state,
    handle_delete_player,
    handle_delete_save,
    handle_dismiss_epilogue,
    handle_generate_epilogue,
    handle_list_players,
    handle_list_saves,
    handle_load,
    handle_new_chapter,
    handle_player_input,
    handle_recap,
    handle_request_succession_creation,
    handle_retire,
    handle_save,
    handle_select_player,
    handle_start_game,
    handle_start_succession,
    handle_status_query,
    handle_threats_query,
    handle_tracks_query,
    send_player_selected,
)
from straightjacket.web.messages import (
    AdvanceMessage,
    BurnMessage,
    CreationMessage,
    EmptyMessage,
    NameMessage,
    TextMessage,
)
from straightjacket.web.session import Session, new_session

if TYPE_CHECKING:
    from _typeshed import DataclassInstance

_M = TypeVar("_M", bound="DataclassInstance")
_Call = Callable[[Session, WebSocket], Awaitable[None]]
_Route = Callable[[dict[str, object], str], _Call]

_STATIC_DIR = Path(__file__).resolve().parent / "static"


active_session = new_session()


def _route(shape: type[_M], handler: Callable[[Session, WebSocket, _M], Awaitable[None]]) -> _Route:
    def read(fields: dict[str, object], where: str) -> _Call:
        message = build_strict(shape, fields, where)
        return lambda session, ws: handler(session, ws, message)

    return read


_ROUTES: dict[str, _Route] = {
    "list_players": _route(EmptyMessage, handle_list_players),
    "create_player": _route(NameMessage, handle_create_player),
    "select_player": _route(NameMessage, handle_select_player),
    "delete_player": _route(NameMessage, handle_delete_player),
    "start_game": _route(CreationMessage, handle_start_game),
    "player_input": _route(TextMessage, handle_player_input),
    "correction": _route(TextMessage, handle_correction),
    "burn_momentum": _route(BurnMessage, handle_burn_momentum),
    "list_saves": _route(EmptyMessage, handle_list_saves),
    "save": _route(NameMessage, handle_save),
    "load": _route(NameMessage, handle_load),
    "delete_save": _route(NameMessage, handle_delete_save),
    "recap": _route(EmptyMessage, handle_recap),
    "status_query": _route(EmptyMessage, handle_status_query),
    "tracks_query": _route(EmptyMessage, handle_tracks_query),
    "threats_query": _route(EmptyMessage, handle_threats_query),
    "advance_asset": _route(AdvanceMessage, handle_advance_asset),
    "generate_epilogue": _route(EmptyMessage, handle_generate_epilogue),
    "dismiss_epilogue": _route(EmptyMessage, handle_dismiss_epilogue),
    "new_chapter": _route(EmptyMessage, handle_new_chapter),
    "retire": _route(EmptyMessage, handle_retire),
    "request_succession_creation": _route(EmptyMessage, handle_request_succession_creation),
    "start_succession": _route(CreationMessage, handle_start_succession),
    "debug_state": _route(EmptyMessage, handle_debug_state),
}


_LOOPBACK_HOSTS = frozenset({"localhost", "127.0.0.1", "::1"})


def _check_origin(ws: WebSocket) -> bool:
    origin = (ws.headers.get("origin") or "").strip()

    if not origin:
        return True

    try:
        parsed = urlparse(origin)
        host = parsed.hostname or ""
        if host in _LOOPBACK_HOSTS:
            return True
        ipaddress.ip_address(host)
    except ValueError:
        return False
    return parsed.netloc.lower() == (ws.headers.get("host") or "").strip().lower()


async def _takeover_existing_session(ws: WebSocket) -> None:
    if active_session.active_ws is not None:
        try:
            await active_session.active_ws.send_json({"type": "session_taken"})
            await active_session.active_ws.close()
        except (WebSocketDisconnect, RuntimeError, OSError) as e:
            log(f"[Web] takeover notify on old ws failed: {e}", level="debug")
    rl = eng().rate_limit
    for _ in range(rl.warn_probe_max_tries):
        if not active_session.processing:
            break
        await asyncio.sleep(rl.warn_probe_poll_seconds)
    active_session.active_ws = ws


async def _send_initial_state(ws: WebSocket) -> None:
    await _send(ws, {"type": "ui_strings", "strings": all_strings()})
    await handle_list_players(active_session, ws, EmptyMessage())

    orphan = active_session.orphan_input()
    if orphan:
        await _send(ws, {"type": "retry_available", "text": orphan})

    if active_session.player:
        await send_player_selected(active_session, ws)


def _read_message(text: str) -> tuple[str, _Call | None]:
    fields = dict(shaped(json.loads(text), dict, "message: expected dict"))
    msg_type = shaped(fields.pop("type", None), str, "message.type: expected str")
    route = _ROUTES.get(msg_type)
    return msg_type, route(fields, f"message.{msg_type}") if route else None


async def _dispatch_one_message(ws: WebSocket, text: str) -> None:
    try:
        msg_type, call = _read_message(text)
    except ValueError as e:
        log(f"[Web] Malformed message refused: {e}", level="warning")
        await _send(ws, {"type": "error", "text": t("error.malformed_message")})
        return
    if call is None:
        await _send(ws, {"type": "error", "text": t("error.unknown_msg_type", msg_type=msg_type)})
        return
    try:
        await call(active_session, ws)
    except WebSocketDisconnect:
        raise
    except Exception as e:
        log(f"[Web] {msg_type} failed: {type(e).__name__}: {e}", level="error")
        await _send(ws, {"type": "error", "text": t("error.unexpected")})


async def _message_loop(ws: WebSocket) -> None:
    rate_limit = eng().rate_limit
    message_times: list[float] = []

    while True:
        text = await ws.receive_text()

        now = asyncio.get_running_loop().time()
        message_times = [tm for tm in message_times if now - tm < rate_limit.window_seconds]
        if len(message_times) >= rate_limit.max_requests:
            await _send(ws, {"type": "error", "text": t("error.rate_limited")})
            continue
        message_times.append(now)

        await _dispatch_one_message(ws, text)


async def websocket_endpoint(ws: WebSocket) -> None:
    if not _check_origin(ws):
        log(f"[Web] Rejected WebSocket from origin: {ws.headers.get('origin')}", level="warning")
        await ws.close(code=1008)
        return

    await ws.accept()
    await _takeover_existing_session(ws)

    try:
        await _send_initial_state(ws)
    except (WebSocketDisconnect, RuntimeError, OSError) as e:
        log(f"[Web] initial state send failed: {e}", level="warning")
        return

    try:
        await _message_loop(ws)
    except WebSocketDisconnect:
        pass
    finally:
        if active_session.active_ws is ws:
            active_session.active_ws = None


def homepage(_request: object) -> FileResponse:
    return FileResponse(_STATIC_DIR / "index.html")


@asynccontextmanager
async def _lifespan(_app: Starlette) -> AsyncGenerator[None]:
    install_answers(ironsworn)
    yield


app = Starlette(
    routes=[
        Route("/", homepage),
        WebSocketRoute("/ws", websocket_endpoint),
    ],
    lifespan=_lifespan,
)
