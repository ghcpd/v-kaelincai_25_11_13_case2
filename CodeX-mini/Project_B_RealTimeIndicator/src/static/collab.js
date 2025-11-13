(() => {
  const user = new URLSearchParams(window.location.search).get("user") || `guest-${Math.floor(Math.random() * 9999)}`;
  const presenceAvatars = document.getElementById("presence-avatars");
  const presenceStatus = document.getElementById("presence-status");
  const editingStatus = document.getElementById("editing-status");
  const cursorLayer = document.getElementById("cursor-layer");
  const conflictDialog = document.getElementById("conflict-dialog");
  const conflictText = document.getElementById("conflict-text");
  const conflictMerge = document.getElementById("conflict-merge");
  const documentEditor = document.getElementById("document-editor");
  const documentStatus = document.getElementById("document-status");
  const editableFields = Array.from(document.querySelectorAll(".editable"));
  const colors = ["#4caf50", "#2196f3", "#f44336", "#ff9800", "#9c27b0", "#00bcd4"];

  const clientState = {
    connection: null,
    backoffMs: 1_000,
    trace: [],
    state: null,
  };

  function assignColor(name) {
    let hash = 0;
    for (let i = 0; i < name.length; i++) {
      hash = (hash << 5) - hash + name.charCodeAt(i);
      hash |= 0;
    }
    return colors[Math.abs(hash) % colors.length];
  }

  function renderPresence(presence) {
    presenceAvatars.innerHTML = "";
    presence.forEach((entry) => {
      const pill = document.createElement("div");
      pill.className = "avatar-pill";
      pill.style.borderColor = entry.color;
      pill.innerHTML = `<span>${entry.user}</span>`;
      presenceAvatars.appendChild(pill);
    });
    presenceStatus.textContent =
      presence.length > 0 ? `${presence.length} collaborators online` : "Waiting for collaborators...";
  }

  function renderEditing(editing) {
    if (!editing.length) {
      editingStatus.textContent = "No active edits right now.";
      return;
    }
    const entry = editing[editing.length - 1];
    editingStatus.textContent = entry.description;
  }

  function renderCursors(cursors) {
    cursorLayer.innerHTML = "";
    if (!cursors.length) {
      documentStatus.textContent = "No active cursors.";
      return;
    }
    documentStatus.textContent = `${cursors.length} cursor(s) visible.`;
    cursors.forEach((cursor) => {
      const chip = document.createElement("span");
      chip.className = "cursor-chip";
      chip.style.background = cursor.color;
      chip.textContent = `${cursor.user} • ${cursor.pos}`;
      cursorLayer.appendChild(chip);
    });
  }

  function updateConflict(conflict) {
    if (conflict) {
      conflictText.textContent = `${conflict.hint}`;
      conflictDialog.style.display = "flex";
    } else {
      conflictDialog.style.display = "none";
    }
  }

  function connect() {
    const scheme = location.protocol === "https:" ? "wss" : "ws";
    const socket = new WebSocket(`${scheme}://${location.host}/ws?user=${encodeURIComponent(user)}`);
    clientState.connection = socket;

    socket.addEventListener("open", () => {
      clientState.backoffMs = 1_000;
      clientState.trace.push({ direction: "open", ts: Date.now() });
      sendAction("heartbeat");
    });

    socket.addEventListener("message", (event) => {
      const payload = JSON.parse(event.data);
      clientState.state = payload;
      clientState.trace.push({ direction: "in", payload, ts: Date.now() });
      renderPresence(payload.presence || []);
      renderEditing(payload.editing || []);
      renderCursors(payload.cursors || []);
      updateConflict(payload.conflict);
    });

    socket.addEventListener("close", () => {
      clientState.trace.push({ direction: "close", ts: Date.now() });
      scheduleReconnect();
    });

    socket.addEventListener("error", () => {
      clientState.trace.push({ direction: "error", ts: Date.now() });
    });
  }

  function scheduleReconnect() {
    clientState.trace.push({ direction: "reconnect", delay: clientState.backoffMs, ts: Date.now() });
    setTimeout(() => {
      clientState.backoffMs = Math.min(clientState.backoffMs * 1.5, 10_000);
      connect();
    }, clientState.backoffMs);
  }

  function sendAction(action, payload = {}) {
    const event = { action, payload, ts: Date.now(), user };
    if (clientState.connection && clientState.connection.readyState === WebSocket.OPEN) {
      clientState.trace.push({ direction: "out", payload: event });
      clientState.connection.send(JSON.stringify(event));
    }
  }

  function currentCursor(fieldEl) {
    const text = fieldEl.innerText || "";
    return {
      pos: text.length,
      region: [0, text.length],
    };
  }

  editableFields.forEach((field) => {
    field.addEventListener("focus", () => {
      sendAction("edit_start", { field: field.dataset.field, cursor: currentCursor(field) });
    });
    field.addEventListener("input", () => {
      sendAction("cursor_move", { field: field.dataset.field, cursor: currentCursor(field) });
    });
    field.addEventListener("blur", () => {
      sendAction("edit_commit", { field: field.dataset.field });
    });
  });

  conflictMerge.addEventListener("click", () => {
    console.info("Merge hint acknowledged");
    updateConflict(null);
  });

  window.collabClient = {
    user,
    sendAction,
    getState: () => clientState.state,
    getTrace: () => clientState.trace,
  };

  connect();
})();
