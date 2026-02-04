import asyncio
import json
import time
import uuid
from pathlib import Path
from typing import Dict, Optional

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
TEMPLATES_DIR = BASE_DIR / "templates"
INDEX_HTML = TEMPLATES_DIR / "index.html"

app = FastAPI()
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


class CollaborationManager:
    def __init__(self):
        self.connections: Dict[WebSocket, Dict] = {}
        self.presence: Dict[str, Dict] = {}
        self.editing: Dict[str, Dict] = {}
        self.cursors: Dict[str, Dict] = {}
        self.conflict: Optional[Dict] = None
        self.colors = ["#4caf50", "#2196f3", "#f44336", "#ff9800", "#9c27b0", "#00bcd4"]
        self.lock = asyncio.Lock()
        self.cleanup_task = asyncio.create_task(self._cleanup_loop())

    async def _cleanup_loop(self):
        while True:
            await asyncio.sleep(4)
            async with self.lock:
                now = time.time()
                for user in list(self.presence.keys()):
                    info = self.presence[user]
                    if info["status"] == "offline" and now - info["last_seen"] > 45:
                        del self.presence[user]

    def _assign_color(self, user: str) -> str:
        return self.colors[hash(user) % len(self.colors)]

    async def connect(self, user: str, websocket: WebSocket):
        await websocket.accept()
        async with self.lock:
            self.connections[websocket] = {"user": user, "color": self._assign_color(user)}
            self.presence[user] = {
                "status": "online",
                "last_seen": time.time(),
                "color": self._assign_color(user),
            }
        await self._broadcast_state()

    async def disconnect(self, websocket: WebSocket):
        async with self.lock:
            connection = self.connections.pop(websocket, None)
            if not connection:
                return
            user = connection["user"]
            has_other = any(info["user"] == user for info in self.connections.values())
            self.presence[user] = {
                "status": "online" if has_other else "offline",
                "last_seen": time.time(),
                "color": connection["color"],
            }
        await self._broadcast_state()

    async def handle_action(self, user: str, payload: Dict):
        action = payload.get("action")
        data = payload.get("payload", {})
        if action == "heartbeat":
            await self._touch_presence(user)
        elif action == "edit_start":
            await self._handle_edit_start(user, data)
        elif action == "cursor_move":
            await self._handle_cursor_move(user, data)
        elif action == "edit_commit":
            await self._handle_edit_commit(user, data)
        await self._broadcast_state()

    async def _touch_presence(self, user: str):
        async with self.lock:
            current = self.presence.setdefault(
                user,
                {"status": "online", "last_seen": time.time(), "color": self._assign_color(user)},
            )
            current["status"] = "online"
            current["last_seen"] = time.time()

    async def _handle_edit_start(self, user: str, data: Dict):
        field = data.get("field", "document")
        cursor = data.get("cursor", {})
        region = cursor.get("region", [cursor.get("pos", 0), cursor.get("pos", 0)])
        async with self.lock:
            self.editing[field] = {
                "user": user,
                "cursor": cursor,
                "region": region,
                "timestamp": time.time(),
            }
            self._detect_conflict(field, user, region)
            self.presence.setdefault(user, {}).update(
                {"status": "online", "last_seen": time.time(), "color": self._assign_color(user)}
            )

    async def _handle_cursor_move(self, user: str, data: Dict):
        cursor = data.get("cursor", {})
        async with self.lock:
            self.cursors[user] = {
                "pos": cursor.get("pos", 0),
                "color": self._assign_color(user),
                "timestamp": time.time(),
            }

    async def _handle_edit_commit(self, user: str, data: Dict):
        field = data.get("field")
        async with self.lock:
            if field in self.editing and self.editing[field]["user"] == user:
                del self.editing[field]
            if self.conflict and self.conflict.get("field") == field:
                self.conflict = None

    def _detect_conflict(self, field: str, user: str, region: list):
        current = self.editing.get(field)
        if current and current["user"] != user:
            other_region = current.get("region", [0, 0])
            if self._regions_overlap(region, other_region):
                self.conflict = {
                    "field": field,
                    "users": [current["user"], user],
                    "hint": f"Merge {current['user']}'s additions with {user}'s edits.",
                }
                self.editing[field]["hint"] = "⚠️ Conflict detected"
                return
        self.conflict = None

    @staticmethod
    def _regions_overlap(a: list, b: list) -> bool:
        return not (a[1] < b[0] or b[1] < a[0])

    def _snapshot(self) -> Dict:
        presence = []
        editing = []
        cursors = []
        snapshot_ts = time.time()
        for user, info in self.presence.items():
            presence.append(
                {
                    "user": user,
                    "status": info["status"],
                    "color": info.get("color", self._assign_color(user)),
                    "last_seen": info["last_seen"],
                }
            )
        for field, meta in self.editing.items():
            editing.append(
                {
                    "field": field,
                    "user": meta["user"],
                    "description": f"🖊 {meta['user']} is editing {field}",
                    "region": meta.get("region"),
                }
            )
        for user, cursor in self.cursors.items():
            cursors.append({"user": user, "pos": cursor["pos"], "color": cursor["color"]})
        state = {
            "type": "state",
            "timestamp": snapshot_ts,
            "presence": presence,
            "editing": editing,
            "cursors": cursors,
            "conflict": self.conflict,
        }
        return state

    async def _broadcast_state(self):
        async with self.lock:
            state = self._snapshot()
            sockets = list(self.connections.keys())
        for socket in sockets:
            try:
                await socket.send_json(state)
            except RuntimeError:
                continue

    async def shutdown(self):
        self.cleanup_task.cancel()
        try:
            await self.cleanup_task
        except asyncio.CancelledError:
            pass


manager = CollaborationManager()


@app.on_event("shutdown")
async def on_shutdown():
    await manager.shutdown()


@app.get("/", response_class=HTMLResponse)
async def get_page():
    return HTMLResponse(INDEX_HTML.read_text())


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    user = websocket.query_params.get("user", f"guest-{uuid.uuid4().hex[:6]}")
    await manager.connect(user, websocket)
    try:
        while True:
            raw = await websocket.receive_text()
            payload = json.loads(raw)
            await manager.handle_action(user, payload)
    except WebSocketDisconnect:
        pass
    finally:
        await manager.disconnect(websocket)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("src.server:app", host="127.0.0.1", port=8100, reload=False)
