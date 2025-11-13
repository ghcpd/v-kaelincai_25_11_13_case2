"""Websocket Relay that can inject latency, jitter, and packet loss for testing
"""
import asyncio
import websockets
import json
import random
import argparse

async def handle_client(ws, path, remote_uri, latency_ms, jitter_ms, loss):
    async with websockets.connect(remote_uri) as remote:
        async def forward(src, dst, direction):
            async for msg in src:
                if random.random() < loss:
                    print(f"DROPPED {direction}: {msg}")
                    continue
                wait = latency_ms / 1000.0 + (random.random() * (jitter_ms/1000.0))
                await asyncio.sleep(wait)
                await dst.send(msg)
        await asyncio.gather(forward(ws, remote, 'client->server'), forward(remote, ws, 'server->client'))

async def main(local_port, remote_uri, latency_ms, jitter_ms, loss):
    print(f"Relay starting on :{local_port} -> {remote_uri} latency {latency_ms} jitter {jitter_ms} loss {loss}")
    async with websockets.serve(lambda ws, p: handle_client(ws, p, remote_uri, latency_ms, jitter_ms, loss), '127.0.0.1', local_port):
        await asyncio.Future()

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--local-port', type=int, default=8003)
    parser.add_argument('--remote-uri', type=str, default='ws://127.0.0.1:8002/ws')
    parser.add_argument('--latency-ms', type=int, default=0)
    parser.add_argument('--jitter-ms', type=int, default=0)
    parser.add_argument('--loss', type=float, default=0.0)
    args = parser.parse_args()
    asyncio.run(main(args.local_port, args.remote_uri, args.latency_ms, args.jitter_ms, args.loss))
