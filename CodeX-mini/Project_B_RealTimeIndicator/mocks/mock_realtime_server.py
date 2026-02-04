import argparse
import asyncio
import json
import random
import time
from pathlib import Path

import websockets


async def send_sequence(uri, case, latency_ms, jitter_ms, packet_loss):
    async with websockets.connect(uri) as ws:
        for event in case["events"]:
            delay = latency_ms / 1000 + random.uniform(-jitter_ms, jitter_ms) / 1000
            await asyncio.sleep(max(delay, 0))
            if packet_loss and random.random() < packet_loss:
                continue
            payload = {
                "action": event["action"],
                "payload": {
                    "field": event.get("field"),
                    "cursor": event.get("cursor"),
                    "text": event.get("text"),
                },
                "ts": event["timestamp_ms"],
                "user": event["user"],
            }
            await ws.send(json.dumps(payload))
            await ws.send(json.dumps({"action": "heartbeat", "payload": {}, "user": event["user"], "ts": time.time()}))


def load_case(data_path, test_id):
    data = json.loads(Path(data_path).read_text())
    for case in data["tests"]:
        if case["test_id"] == test_id:
            return case
    raise ValueError(f"{test_id} not found")


def main():
    parser = argparse.ArgumentParser(description="Inject synthetic realtime traffic for Project B.")
    parser.add_argument("--test-id", required=True, help="Test scenario to replay.")
    parser.add_argument("--server", default="ws://127.0.0.1:8100/ws", help="WebSocket target.")
    parser.add_argument("--latency-ms", type=int, default=20)
    parser.add_argument("--jitter-ms", type=int, default=5)
    parser.add_argument("--packet-loss", type=float, default=0.0)
    args = parser.parse_args()

    case = load_case(Path(__file__).resolve().parent.parent / "data" / "test_data.json", args.test_id)
    asyncio.run(send_sequence(args.server, case, args.latency_ms, args.jitter_ms, args.packet_loss))


if __name__ == "__main__":
    main()
