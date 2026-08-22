"""WebSocket fan-out for real-time dashboard updates.

Kept deliberately simple: an in-process list of connections, broadcast by
iterating and dropping any that error out. No message queue — this is a
single-process demo app, not a distributed system.
"""

import json
import logging

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/ws", tags=["websocket"])


class ConnectionManager:
    def __init__(self) -> None:
        self._connections: list[WebSocket] = []

    async def connect(self, websocket: WebSocket) -> None:
        await websocket.accept()
        self._connections.append(websocket)

    def disconnect(self, websocket: WebSocket) -> None:
        if websocket in self._connections:
            self._connections.remove(websocket)

    async def broadcast(self, event_type: str, payload: dict) -> None:
        message = json.dumps({"type": event_type, "data": payload}, default=str)
        stale = []
        for connection in self._connections:
            try:
                await connection.send_text(message)
            except Exception:
                stale.append(connection)
        for connection in stale:
            self.disconnect(connection)


manager = ConnectionManager()


@router.websocket("/events")
async def websocket_events(websocket: WebSocket) -> None:
    await manager.connect(websocket)
    try:
        while True:
            # Clients don't send anything meaningful; reading just detects
            # disconnects so we can clean up the connection list.
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)
