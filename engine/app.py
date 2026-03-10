"""
PixelAgents メインアプリ。
3部屋システム：仕事部屋・会議室・休憩室。
セッション状態に応じてキャラクターが部屋を移動する。
"""
import base64
import json
import os
import subprocess
import pygame
from engine.room       import Room
from engine.character  import Character
from engine.watcher    import StateWatcher, StateUpdate
from engine.info_panel import InfoPanel


class SessionMapper:
    def __init__(self, n: int):
        self._n    = n
        self._slot: dict[str, int] = {}
        self._used: set[int]       = set()

    def assign(self, sid: str) -> int | None:
        if sid in self._slot:
            return self._slot[sid]
        for i in range(self._n):
            if i not in self._used:
                self._slot[sid] = i
                self._used.add(i)
                return i
        return None

    def release(self, sid: str):
        i = self._slot.pop(sid, None)
        if i is not None:
            self._used.discard(i)

    def get(self, sid: str) -> int | None:
        return self._slot.get(sid)

    def session_for(self, idx: int) -> str | None:
        for sid, i in self._slot.items():
            if i == idx:
                return sid
        return None


class App:
    _DIV_W   = 0
    _DIV_COL = (48, 58, 78)

    def __init__(self, config_path: str):
        with open(config_path) as f:
            self.cfg = json.load(f)

        pygame.init()
        pygame.key.start_text_input()

        self.room_w = self.cfg.get("window_width",  960)
        self.win_h  = self.cfg.get("window_height", 550)
        self.fps    = self.cfg.get("fps", 15)

        panel_cfg      = self.cfg.get("info_panel", {})
        self._panel_on = panel_cfg.get("enabled", True)
        self._panel_w  = panel_cfg.get("width", 320) if self._panel_on else 0

        total_w = self.room_w + (self._DIV_W + self._panel_w if self._panel_on else 0)
        self.screen = pygame.display.set_mode((total_w, self.win_h))
        pygame.display.set_caption(self.cfg.get("title", "PixelAgents"))
        self.clock = pygame.time.Clock()

        self._room_surf = pygame.Surface((self.room_w, self.win_h))
        self.room  = Room(self.room_w, self.win_h, self.cfg.get("desks"))
        self.chars = [Character(c, self.room) for c in self.cfg.get("characters", [])]

        self._assign_desks()
        self._assign_room_positions()  # 会議室・休憩室ポジション配布

        projects_dir   = os.path.expanduser("~/.claude/projects")
        self._watcher  = StateWatcher(projects_dir)
        self._mapper   = SessionMapper(len(self.chars))
        self._watching = os.path.isdir(projects_dir)
        if self._watching:
            self._watcher.start()

        if self._panel_on:
            px = self.room_w + self._DIV_W
            self._panel = InfoPanel(px, 0, self._panel_w, self.win_h)
        else:
            self._panel = None

        self._font_sm = pygame.font.SysFont("consolas", 11)
        self._font_xs = pygame.font.SysFont("consolas", 10)

        self._always_on_top = True
        self._hwnd          = None
        self._topmost_fn    = None

        self._orchestrators:     set[str] = set()
        self._notified_blocked:  set[str] = set()
        self._selected_char_idx: int | None = None

    def set_topmost_hook(self, hwnd: int, fn):
        self._hwnd       = hwnd
        self._topmost_fn = fn

    def _toggle_topmost(self):
        if self._topmost_fn and self._hwnd:
            self._always_on_top = not self._always_on_top
            self._topmost_fn(self._hwnd, self._always_on_top)

    def _assign_desks(self):
        desks = self.room.get_desk_positions()
        for i, ch in enumerate(self.chars):
            ch.assigned_desk = desks[i] if i < len(desks) else None

    def _assign_room_positions(self):
        """各キャラクターに会議室・休憩室のポジションを割り当てる。"""
        meeting_spots = self.room.get_meeting_positions()
        break_spots   = self.room.get_break_positions()
        for i, ch in enumerate(self.chars):
            ch.meeting_pos = meeting_spots[i % len(meeting_spots)]
            ch.break_pos   = break_spots[i % len(break_spots)]

    def run(self):
        running = True
        while running:
            dt = min(self.clock.tick(self.fps) / 1000.0, 0.1)

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_F12:
                        self._toggle_topmost()
                    elif event.key == pygame.K_ESCAPE:
                        running = False
                elif event.type == pygame.MOUSEBUTTONDOWN:
                    self._handle_click(event.pos)

            if self._watching:
                self._apply_updates(self._watcher.get_updates())
                if self._panel:
                    self._panel.update_sessions(self._watcher.active_sessions)

            for ch in self.chars:
                ch.update(dt)

            self._draw()
            pygame.display.flip()

        self._watcher.stop()
        pygame.quit()

    def _handle_click(self, pos):
        mx, my = pos

        if self._panel:
            sid = self._panel.handle_click(mx, my)
            if sid is not None:
                self._selected_char_idx = self._mapper.get(sid)
                return

        if mx < self.room_w:
            for i, ch in enumerate(self.chars):
                if abs(mx - ch.x) < 30 and abs(my - ch.y) < 55:
                    self._selected_char_idx = i
                    if self._panel:
                        sid = self._mapper.session_for(i)
                        self._panel.select(sid)
                    return
            self._selected_char_idx = None
            if self._panel:
                self._panel.select(None)

    def _draw(self):
        self.screen.fill((22, 25, 35))

        self._room_surf.fill((22, 25, 35))
        self.room.draw(self._room_surf)
        for i, ch in enumerate(self.chars):
            ch.draw(self._room_surf)
            if i == self._selected_char_idx:
                pygame.draw.circle(self._room_surf, (80, 160, 255),
                                   (int(ch.x), int(ch.y)), 18, 2)
        self._draw_legend(self._room_surf)
        self.screen.blit(self._room_surf, (0, 0))

        if self._panel_on and self._panel:
            if self._DIV_W > 0:
                pygame.draw.rect(self.screen, self._DIV_COL,
                                 (self.room_w, 0, self._DIV_W, self.win_h))
            self._panel.draw(self.screen)

    def _draw_legend(self, surf):
        top = "最前面 ON [F12]" if self._always_on_top else "最前面 OFF [F12]"
        watch = (f"  {len(self._watcher.active_sessions)} sessions monitored"
                 if self._watching else "  demo mode")
        line = f"{watch}  │  ESC: 終了  │  {top}"
        lbl = self._font_sm.render(line, True, (72, 80, 96))
        surf.blit(lbl, (8, surf.get_height() - 18))

    def _apply_updates(self, updates: list[StateUpdate]):
        for u in updates:
            idx = self._mapper.assign(u.session_id)
            if idx is None:
                continue
            ch = self.chars[idx]
            ch.name = u.session_id[:8]

            if u.tool_name == "Task":
                self._orchestrators.add(u.session_id)
                ch.assigned_desk = self.room.get_orchestrator_desk()
            elif u.session_id not in self._orchestrators:
                desks = self.room.get_desk_positions()
                if idx < len(desks) and ch.assigned_desk != self.room.get_orchestrator_desk():
                    ch.assigned_desk = desks[idx]

            # state → 部屋ルーティング
            if u.state == "work":
                bubble = u.last_message or u.tool_name or "Working..."
                ch.set_state("work", bubble)
            elif u.state == "wait":
                bubble = u.last_message or "Waiting..."
                ch.set_state("wait", bubble)
            elif u.state == "blocked":
                ch.set_state("blocked", "Blocked!")
            else:  # idle
                ch.go_idle_to_break()

            # ブロック時 Windows 通知（重複防止）
            if u.state == "blocked" and u.session_id not in self._notified_blocked:
                self._notified_blocked.add(u.session_id)
                self._send_notification(
                    f"Agent Blocked – {ch.name}",
                    u.last_message or "エージェントがブロックされました。"
                )
            elif u.state != "blocked":
                self._notified_blocked.discard(u.session_id)

    def _send_notification(self, title: str, message: str):
        script = "\n".join([
            "Add-Type -AssemblyName System.Windows.Forms",
            "Add-Type -AssemblyName System.Drawing",
            "$title = [Environment]::GetEnvironmentVariable('PIXELAGENTS_NOTIFY_TITLE', 'Process')",
            "$message = [Environment]::GetEnvironmentVariable('PIXELAGENTS_NOTIFY_MESSAGE', 'Process')",
            "$n = New-Object System.Windows.Forms.NotifyIcon",
            "$n.Icon = [System.Drawing.SystemIcons]::Warning",
            "$n.BalloonTipTitle = $title",
            "$n.BalloonTipText = $message",
            "$n.Visible = $True",
            "$n.ShowBalloonTip(5000)",
            "Start-Sleep -Milliseconds 5500",
            "$n.Dispose()",
        ])
        encoded_script = base64.b64encode(script.encode("utf-16le")).decode("ascii")
        env = os.environ.copy()
        env["PIXELAGENTS_NOTIFY_TITLE"] = title.replace("\0", " ")[:128]
        env["PIXELAGENTS_NOTIFY_MESSAGE"] = message.replace("\0", " ")[:512]
        try:
            subprocess.Popen(
                [
                    "powershell.exe",
                    "-NoProfile",
                    "-NonInteractive",
                    "-WindowStyle",
                    "Hidden",
                    "-EncodedCommand",
                    encoded_script,
                ],
                env=env,
                creationflags=subprocess.CREATE_NO_WINDOW,
            )
        except Exception:
            pass
