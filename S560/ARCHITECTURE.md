Architecture notes

- Server push vs polling:
  - This demo uses WebSocket server push for presence, editing status, cursor updates, and conflict notifications.
  - Real systems can scale with pub/sub brokers and presence TTL stored in fast in-memory stores (Redis).

- Conflict detection:
  - Demo uses a simple overlapping range detection on edit commits to detect conflicts.
  - For production, consider OT (operational transforms) or CRDTs for conflict-free synchronised editing at the character/operation level.

- Cursor encoding:
  - Cursor messages are JSON: {"type":"cursor","user":"maria","pos":12, "color":"#4caf50"}
  - A mapping from user to color is kept on the client for visual difference.

- Presence heartbeats and TTL:
  - Clients send heartbeat messages every 5 seconds. Server tracks last heartbeat and marks users as offline after a TTL (e.g., 2x interval).

- Security:
  - In the demo, WebSocket endpoints are unauthenticated; production must use authenticated WS connections, TLS, and signed tokens.
  - Rate-limiting and message size validation are recommended.

- Pitfalls & limits:
  - False conflict detection when edits are near but not overlapping — mitigate with smarter heuristics or merging hints.
  - Clock skew on distributed systems may affect message order — use server generated timestamps or vector clocks.
  - UI clutter when many users online — aggregate presence into 'X online' and show top avatars.
  - Accessibility: provide ARIA announcements when collaborators join/leave and when editing starts.
