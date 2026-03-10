"""
Phase 2: Claude Code JSONL state watcher.
Polls ~/.claude/projects/**/*.jsonl every second,
detects agent state, pushes updates via a thread-safe queue.
"""

import os
import json
import time
import glob
import queue
import threading
from pathlib import Path
from dataclasses import dataclass, field


# ── state constants ────────────────────────────────────────────────────────────

class S:
    IDLE    = "idle"
    WORK    = "work"
    WAIT    = "wait"
    BLOCKED = "blocked"


# ── data classes ───────────────────────────────────────────────────────────────

@dataclass
class SessionInfo:
    path:         str
    session_id:   str   = ""
    state:        str   = S.IDLE
    tool_name:    str   = ""
    last_mod:     float = 0.0
    last_seen:    float = field(default_factory=time.time)
    last_message: str   = ""

    def __post_init__(self):
        self.session_id = Path(self.path).stem[:12]


@dataclass
class StateUpdate:
    session_id:   str
    path:         str
    state:        str
    tool_name:    str
    last_message: str = ""


# ── watcher ────────────────────────────────────────────────────────────────────

class StateWatcher:
    POLL_SEC      = 1.0
    STALE_SEC     = 300.0   # drop session after 5 min no change
    ACTIVE_SEC    = 8.0     # "file just changed" window
    IDLE_AFTER    = 60.0    # force-idle if no change for this long while WORK

    def __init__(self, projects_dir: str):
        self.projects_dir = os.path.expanduser(projects_dir)
        self.updates: queue.Queue[StateUpdate] = queue.Queue()
        self._sessions: dict[str, SessionInfo] = {}
        self._running = False
        self._thread: threading.Thread | None = None

    # ── lifecycle ──────────────────────────────────────────────────────────

    def start(self):
        self._running = True
        self._thread = threading.Thread(target=self._loop, daemon=True, name="StateWatcher")
        self._thread.start()

    def stop(self):
        self._running = False

    def get_updates(self) -> list[StateUpdate]:
        out = []
        while True:
            try:
                out.append(self.updates.get_nowait())
            except queue.Empty:
                break
        return out

    @property
    def active_sessions(self) -> list[SessionInfo]:
        return sorted(self._sessions.values(), key=lambda s: s.last_mod, reverse=True)

    # ── internal loop ──────────────────────────────────────────────────────

    def _loop(self):
        while self._running:
            try:
                self._scan()
            except Exception:
                pass
            time.sleep(self.POLL_SEC)

    def _scan(self):
        now = time.time()
        pattern = os.path.join(self.projects_dir, "**", "*.jsonl")
        paths = glob.glob(pattern, recursive=True)

        # Build mtime map; drop truly ancient files
        live: dict[str, float] = {}
        for p in paths:
            try:
                mt = os.path.getmtime(p)
                if now - mt < self.STALE_SEC:
                    live[p] = mt
            except OSError:
                pass

        # Remove stale sessions
        for p in list(self._sessions.keys()):
            if p not in live:
                self._push(self._sessions[p], S.IDLE, "", "")
                del self._sessions[p]

        # Process live files (most-recent first, limit 16)
        for p, mt in sorted(live.items(), key=lambda x: x[1], reverse=True)[:16]:
            if p not in self._sessions:
                self._sessions[p] = SessionInfo(path=p)
            sess = self._sessions[p]
            sess.last_seen = now

            if mt == sess.last_mod:
                # No change – but force-idle if stuck working too long
                if sess.state == S.WORK and now - mt > self.IDLE_AFTER:
                    self._push(sess, S.IDLE, "", "")
                continue

            sess.last_mod = mt
            new_state, tool, last_msg = self._detect(p, mt, now)
            if new_state != sess.state or tool != sess.tool_name:
                self._push(sess, new_state, tool, last_msg)

    def _push(self, sess: SessionInfo, state: str, tool: str, last_message: str = ""):
        sess.state        = state
        sess.tool_name    = tool
        if last_message:
            sess.last_message = last_message
        self.updates.put(StateUpdate(
            session_id=sess.session_id,
            path=sess.path,
            state=state,
            tool_name=tool,
            last_message=last_message,
        ))

    # ── state detection ────────────────────────────────────────────────────

    def _detect(self, path: str, mtime: float, now: float) -> tuple[str, str, str]:
        lines   = self._tail(path, 20)
        records = []
        for ln in lines:
            ln = ln.strip()
            if not ln:
                continue
            try:
                records.append(json.loads(ln))
            except json.JSONDecodeError:
                pass

        if not records:
            return S.IDLE, "", ""

        fresh = (now - mtime) < self.ACTIVE_SEC

        # アシスタントの最後のテキストメッセージを抽出
        last_msg = ""
        for rec in reversed(records):
            if rec.get("type") == "assistant":
                content = rec.get("message", {}).get("content", [])
                for c in content:
                    if isinstance(c, dict) and c.get("type") == "text":
                        txt = c.get("text", "").strip()
                        if txt:
                            # 最初の行だけ取得して50文字に切り詰め
                            first_line = txt.split("\n")[0][:50]
                            last_msg = first_line
                            break
                if last_msg:
                    break

        for rec in reversed(records):
            t = rec.get("type", "")

            if t == "assistant":
                msg     = rec.get("message", {})
                stop    = msg.get("stop_reason")
                content = msg.get("content", [])

                if stop == "tool_use":
                    tool = next(
                        (c.get("name", "") for c in content
                         if isinstance(c, dict) and c.get("type") == "tool_use"),
                        ""
                    )
                    return S.WORK, tool, last_msg

                if stop == "end_turn":
                    # Check for question / permission request
                    for c in content:
                        if isinstance(c, dict) and c.get("type") == "text":
                            txt = c.get("text", "")
                            tail = txt[-400:]
                            if (tail.rstrip().endswith("?")
                                    or "permission" in tail.lower()
                                    or "would you like" in tail.lower()
                                    or "shall i" in tail.lower()):
                                return S.WAIT, "", last_msg
                    return S.IDLE, "", last_msg

                if stop is None and fresh:
                    return S.WORK, "", last_msg

            elif t == "user":
                content = rec.get("message", {}).get("content", [])
                if isinstance(content, list):
                    types = [c.get("type") for c in content if isinstance(c, dict)]
                    if "tool_result" in types and fresh:
                        return S.WORK, "", last_msg
                if fresh:
                    return S.WORK, "", last_msg

            elif t == "progress" and fresh:
                return S.WORK, "", last_msg

        if fresh:
            return S.WORK, "", last_msg
        return S.IDLE, "", last_msg

    @staticmethod
    def _tail(path: str, n: int) -> list[str]:
        try:
            with open(path, "rb") as f:
                f.seek(0, 2)
                size = f.tell()
                if size == 0:
                    return []
                chunk = min(size, 12288)
                f.seek(-chunk, 2)
                raw = f.read()
            return raw.decode("utf-8", errors="replace").splitlines()[-n:]
        except Exception:
            return []
