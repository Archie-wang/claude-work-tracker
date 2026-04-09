from fastapi import WebSocket
import json

_connections: list[WebSocket] = []


async def ws_connect(websocket: WebSocket):
    await websocket.accept()
    _connections.append(websocket)
    try:
        while True:
            await websocket.receive_text()
    except Exception:
        pass
    finally:
        _connections.remove(websocket)


async def ws_broadcast(event_type: str, data: dict):
    message = json.dumps({"type": event_type, "data": data})
    dead = []
    for ws in _connections:
        try:
            await ws.send_text(message)
        except Exception:
            dead.append(ws)
    for ws in dead:
        _connections.remove(ws)
