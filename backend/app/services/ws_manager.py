"""Quản lý kết nối WebSocket Dashboard — broadcast sự kiện access/unknown/camera realtime
(docs/07-RestApi.md "ĐỀ XUẤT API NÊN DÙNG WEBSOCKET", kênh `/ws/dashboard/events`)."""

from fastapi import WebSocket


class DashboardConnectionManager:
    def __init__(self) -> None:
        self._connections: list[WebSocket] = []

    async def connect(self, websocket: WebSocket) -> None:
        await websocket.accept()
        self._connections.append(websocket)

    def disconnect(self, websocket: WebSocket) -> None:
        if websocket in self._connections:
            self._connections.remove(websocket)

    @property
    def connection_count(self) -> int:
        return len(self._connections)

    async def broadcast(self, message: dict) -> None:
        dead: list[WebSocket] = []
        for ws in self._connections:
            try:
                await ws.send_json(message)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect(ws)


dashboard_manager = DashboardConnectionManager()
