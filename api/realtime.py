"""Single-worker WebSocket tickets and broadcasts; no JWT is placed in a URL."""
import asyncio
from collections import defaultdict
import json
import secrets
from threading import Lock
from time import monotonic

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from auth import CurrentUser
from config import settings

router = APIRouter(tags=["real-time"])
_tickets = {}
_ticket_lock = Lock()
_connections: dict[int, set[WebSocket]] = defaultdict(set)
_loop = None


def set_event_loop(loop):
    global _loop
    _loop = loop


@router.post("/ws/ticket")
def create_ticket(user: CurrentUser):
    ticket = secrets.token_urlsafe(32)
    now = monotonic()
    with _ticket_lock:
        for key, (_, expires) in list(_tickets.items()):
            if expires <= now:
                del _tickets[key]
        _tickets[ticket] = (user.id, now + 30)
    return {"ticket": ticket}


def publish(event):
    if _loop is not None and _loop.is_running():
        asyncio.run_coroutine_threadsafe(broadcast(event), _loop)


async def broadcast(event):
    for user_id, sockets in list(_connections.items()):
        for socket in list(sockets):
            try:
                await socket.send_json(event)
            except Exception:
                sockets.discard(socket)
        if not sockets:
            _connections.pop(user_id, None)


@router.websocket("/ws")
async def websocket_channel(socket: WebSocket):
    if socket.headers.get("origin") != settings.frontend_origin:
        await socket.close(code=4401)
        return
    ticket = socket.query_params.get("ticket", "")
    with _ticket_lock:
        record = _tickets.pop(ticket, None)
    if record is None or record[1] <= monotonic():
        await socket.close(code=4401)
        return
    user_id = record[0]
    if len(_connections[user_id]) >= 5:
        await socket.accept()
        await socket.close(code=4429)
        return
    await socket.accept()
    _connections[user_id].add(socket)
    try:
        while True:
            incoming = await socket.receive()
            if incoming["type"] == "websocket.disconnect":
                break
            message = incoming.get("text")
            if message is None:
                await socket.close(code=1008)
                break
            if len(message.encode("utf-8")) > 1024:
                await socket.close(code=1008)
                break
            try:
                payload = json.loads(message)
            except (ValueError, TypeError):
                payload = None
            if payload != {"type": "ping"}:
                await socket.close(code=1008)
                break
            await socket.send_json({"type": "pong"})
    except WebSocketDisconnect:
        pass
    finally:
        _connections[user_id].discard(socket)
        if not _connections[user_id]:
            _connections.pop(user_id, None)
