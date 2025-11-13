import argparse
import asyncio
import json
import random
import time

import websockets


async def handler(websocket, path, latency_ms, loss_rate):
    """Echo incoming messages to Console and optionally drop them (simulates server without indicator)."""
    print(f"[mock] connection from {websocket.remote_address}")
    try:
        async for message in websocket:
            now = time.monotonic()
            if loss_rate and random.random() < loss_rate:
                print(f"[mock] dropping payload for {websocket.remote_address}")
                continue

            if latency_ms:
                await asyncio.sleep(latency_ms / 1000.0)

            try:
                payload = json.loads(message)
            except json.JSONDecodeError:
                payload = {"raw": message}

            print(f"[mock] {now:.3f}s received => {payload}")
            await websocket.send(json.dumps({"ack": payload, "ts": now}))
    except websockets.ConnectionClosedOK:
        pass
    finally:
        print(f"[mock] disconnected {websocket.remote_address}")


async def serve(latency_ms, loss_rate, port):
    print(f"[mock] starting mock server (latency={latency_ms}ms, loss={loss_rate})")
    async with websockets.serve(
        lambda ws, path: handler(ws, path, latency_ms, loss_rate),
        host="127.0.0.1",
        port=port,
    ):
        await asyncio.Future()


def main():
    parser = argparse.ArgumentParser(description="Standalone mock realtime server for Project A baseline.")
    parser.add_argument("--latency-ms", type=int, default=0, help="Artificial latency to add before processing.")
    parser.add_argument("--loss-rate", type=float, default=0.0, help="Probability of dropping an incoming message.")
    parser.add_argument("--port", type=int, default=5678, help="Port to listen on.")
    args = parser.parse_args()

    try:
        asyncio.run(serve(args.latency_ms, args.loss_rate, args.port))
    except KeyboardInterrupt:
        print("[mock] shutting down")


if __name__ == "__main__":
    main()
