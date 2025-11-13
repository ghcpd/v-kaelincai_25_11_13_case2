from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from typing import Dict, List, Any
import asyncio
import uvicorn
import json

app = FastAPI(title="Project B - Real-Time Collaboration Indicator")
app.mount("/static", StaticFiles(directory="./static"), name="static")

# In-memory structures for presence and ephemeral editing state
connected_users: Dict[str, WebSocket] = {}
user_states: Dict[str, Dict[str, Any]] = {}

# Configurable simulation flags
SIM_LATENCY_MS = 0
SIM_PACKET_LOSS = 0.0

@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    with open("src/static/index.html", "r", encoding="utf-8") as f:
        return HTMLResponse(content=f.read())


async def broadcast(payload: Dict[str, Any]):
    body = json.dumps(payload)
    # basic broadcast to all connected clients
    for user, ws in list(connected_users.items()):
        try:
            if SIM_PACKET_LOSS and random.random() < SIM_PACKET_LOSS:
                continue
            if SIM_LATENCY_MS:
                await asyncio.sleep(SIM_LATENCY_MS / 1000.0)
            await ws.send_text(body)
        except Exception:
            pass


@app.websocket('/ws')
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    try:
        # first message should be a 'join' with username
        data = await websocket.receive_text()
        obj = json.loads(data)
        if obj.get('action') == 'join' and obj.get('user'):
            username = obj['user']
            connected_users[username] = websocket
            user_states[username] = {"present": True}
            # notify others
            await broadcast({"type": "presence", "users": list(user_states.keys())})
        else:
            await websocket.send_text(json.dumps({"error":"must send join"}))
            return
        # main loop
        while True:
            message = await websocket.receive_text()
            try:
                payload = json.loads(message)
                if payload.get('action') == 'edit_start':
                    field = payload.get('field')
                    user_states[username]['editing'] = field
                    await broadcast({"type": "editing", "user": username, "field": field})
                elif payload.get('action') == 'cursor_move':
                    # broadcast cursor positions
                    await broadcast({"type": "cursor", "user": username, "pos": payload.get('pos')})
                elif payload.get('action') == 'edit_commit':
                    # detect conflicts simply by checking overlapping ranges if any
                    conflict_info = detect_conflict(username, payload)
                    if conflict_info['conflict']:
                        await broadcast({"type": "conflict", "field": payload.get('field'), "details": conflict_info})
                    else:
                        # apply the change (in-memory)
                        await broadcast({"type": "commit", "user": username, "field": payload.get('field'), "value": payload.get('new_value')})
                elif payload.get('action') == 'heartbeat':
                    user_states[username]['last_heartbeat'] = asyncio.get_event_loop().time()
                elif payload.get('action') == 'leave':
                    break
            except Exception as exc:
                await websocket.send_text(json.dumps({"error":"bad payload", "message": str(exc)}))
    except WebSocketDisconnect:
        pass
    finally:
        # cleanup
        for k, v in list(connected_users.items()):
            if v == websocket:
                connected_users.pop(k, None)
                user_states.pop(k, None)
        await broadcast({"type":"presence","users": list(user_states.keys())})


# Simple conflict detection (in-memory); returns dict with details

def detect_conflict(username: str, commit_payload: Dict[str, Any]):
    field = commit_payload.get('field')
    new_value = commit_payload.get('new_value')
    range_new = commit_payload.get('range')
    # naive detection: if any other user claims they were editing the same field with overlapping range
    for u, st in user_states.items():
        if u == username:
            continue
        if st.get('editing') == field:
            # potential conflict; do a simple range overlap if ranges exist
            range_other = st.get('range')
            if range_other and range_new:
                if ranges_overlap(range_new, range_other):
                    return {"conflict": True, "users": [username, u], "ranges": [range_new, range_other]}
            else:
                # if no ranges are defined, but editing same field — treat as conflict
                return {"conflict": True, "users": [username, u], "note": "no ranges to compare"}
    return {"conflict": False}


def ranges_overlap(a, b):
    if not a or not b:
        return False
    return max(a['start'], b['start']) < min(a['end'], b['end'])


if __name__ == '__main__':
    import random
    uvicorn.run("src.app:app", host="127.0.0.1", port=8002, reload=False)
