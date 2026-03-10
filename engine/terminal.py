"""
Phase 3: 組み込みターミナルエミュレータ。
pywinpty (ConPTY) + pyte (VT100) + pygame (描画)
tmux 風スクロールバック履歴付き。
"""

import collections
import os
import queue
import threading
import time
import unicodedata
import pygame
import pyte
import winpty


# ── ANSI カラーパレット（Windows Terminal ダークテーマ）────────────────────

_NAMED = {
    "default":        None,
    "black":          ( 12,  12,  12),
    "red":            (197,  15,  31),
    "green":          ( 19, 161,  14),
    "yellow":         (193, 156,   0),
    "blue":           (  0,  55, 218),
    "magenta":        (136,  23, 152),
    "cyan":           ( 58, 150, 221),
    "white":          (204, 204, 204),
    "bright_black":   (118, 118, 118),
    "bright_red":     (231,  72,  86),
    "bright_green":   ( 22, 198,  12),
    "bright_yellow":  (249, 241, 165),
    "bright_blue":    ( 59, 120, 255),
    "bright_magenta": (180,   0, 158),
    "bright_cyan":    ( 97, 214, 214),
    "bright_white":   (242, 242, 242),
}
_BG_DEFAULT = (20,  20,  28)
_FG_DEFAULT = (204, 204, 204)
_CURSOR_COL = (220, 220, 100)


def _color(raw, is_bg: bool):
    """pyte カラー値 → RGB タプル。"""
    default = _BG_DEFAULT if is_bg else _FG_DEFAULT
    if raw is None or raw == "default":
        return default
    if isinstance(raw, str):
        if raw.startswith("#") and len(raw) == 7:
            try:
                return (int(raw[1:3], 16), int(raw[3:5], 16), int(raw[5:7], 16))
            except ValueError:
                pass
        v = _NAMED.get(raw)
        return v if v is not None else default
    if isinstance(raw, int):
        if raw > 255:          # packed 24-bit true color: 0xRRGGBB
            return ((raw >> 16) & 0xFF, (raw >> 8) & 0xFF, raw & 0xFF)
        if raw < 16:
            keys = list(_NAMED.keys())[1:]
            return _NAMED.get(keys[raw % len(keys)], default)
        if 232 <= raw <= 255:
            v = (raw - 232) * 10 + 8
            return (v, v, v)
        idx = raw - 16
        b = idx % 6; g = (idx // 6) % 6; r = idx // 36
        cv = lambda x: 0 if x == 0 else 55 + x * 40
        return (cv(r), cv(g), cv(b))
    return default


# ── スクロール履歴付き Screen ─────────────────────────────────────────────

class _HistoryScreen(pyte.Screen):
    """スクロールアウトした行を履歴バッファに保存する pyte.Screen サブクラス。"""

    MAX_HIST = 500

    def __init__(self, cols: int, rows: int):
        super().__init__(cols, rows)
        self._hist: collections.deque = collections.deque(maxlen=self.MAX_HIST)

    def index(self):
        """行送り時、スクロールアウトする行を履歴に保存してから親を呼ぶ。"""
        margins = self.margins
        bottom  = margins.bottom if margins else (self.lines - 1)
        top     = margins.top    if margins else 0
        if self.cursor.y == bottom:
            self._hist.append(dict(self.buffer.get(top, {})))
        super().index()

    def resize(self, lines, columns):
        self._hist.clear()
        super().resize(lines, columns)


# ── キーボードマップ ──────────────────────────────────────────────────────

_KEY_MAP = {
    pygame.K_RETURN:    b"\r",
    pygame.K_KP_ENTER:  b"\r",
    pygame.K_BACKSPACE: b"\x7f",
    pygame.K_DELETE:    b"\x1b[3~",
    pygame.K_TAB:       b"\t",
    pygame.K_ESCAPE:    b"\x1b",
    pygame.K_UP:        b"\x1b[A",
    pygame.K_DOWN:      b"\x1b[B",
    pygame.K_RIGHT:     b"\x1b[C",
    pygame.K_LEFT:      b"\x1b[D",
    pygame.K_HOME:      b"\x1b[H",
    pygame.K_END:       b"\x1b[F",
    pygame.K_PAGEUP:    b"\x1b[5~",
    pygame.K_PAGEDOWN:  b"\x1b[6~",
    pygame.K_F1:        b"\x1bOP",  pygame.K_F2:  b"\x1bOQ",
    pygame.K_F3:        b"\x1bOR",  pygame.K_F4:  b"\x1bOS",
    pygame.K_F5:        b"\x1b[15~", pygame.K_F6: b"\x1b[17~",
    pygame.K_F7:        b"\x1b[18~", pygame.K_F8: b"\x1b[19~",
    pygame.K_F9:        b"\x1b[20~", pygame.K_F10:b"\x1b[21~",
    pygame.K_F11:       b"\x1b[23~", pygame.K_F12:b"\x1b[24~",
}


# ── TerminalEmulator ──────────────────────────────────────────────────────

class TerminalEmulator:
    FONT_SIZE = 14

    def __init__(self, pixel_width: int, pixel_height: int,
                 shell: str = "cmd.exe", startup_cmd: str = ""):
        self.pixel_w = pixel_width
        self.pixel_h = pixel_height

        self._font      = pygame.font.SysFont("Consolas",    self.FONT_SIZE)
        self._font_bold = pygame.font.SysFont("Consolas",    self.FONT_SIZE, bold=True)
        # 全角・日本語フォールバック（match_font で実在チェック）
        self._font_fb = self._font
        for _fn in ["Yu Gothic UI", "Meiryo", "MS Gothic", "Yu Gothic"]:
            _path = pygame.font.match_font(_fn)
            if _path:
                self._font_fb = pygame.font.Font(_path, self.FONT_SIZE)
                break

        self._cw = self._font.size("M")[0]
        self._ch = self._font.get_linesize()

        self.cols = max(10, pixel_width  // self._cw)
        self.rows = max(5,  pixel_height // self._ch)

        self._screen = _HistoryScreen(self.cols, self.rows)
        self._stream = pyte.ByteStream(self._screen)

        self._base  = pygame.Surface((pixel_width, pixel_height))
        self._dirty = True

        # カーソルブリンク
        self._cursor_visible = True
        self._cursor_timer   = 0.0
        self.CURSOR_BLINK_HZ = 1.5

        # スクロールモード
        self._scroll_mode   = False
        self._scroll_offset = 0        # 0=現在画面, N=N行前
        self._scroll_buf: list[bytes] = []  # スクロール中に届いたデータ

        # 読み取りキュー
        self._q: queue.Queue[bytes] = queue.Queue()
        self._alive = True

        # PTY 起動（CLAUDECODE 環境変数を除去してネスト検知を回避）
        env = os.environ.copy()
        for k in ("CLAUDECODE", "CLAUDE_CODE_ENTRYPOINT"):
            env.pop(k, None)

        self._pty = winpty.PtyProcess.spawn(
            shell, dimensions=(self.rows, self.cols), env=env
        )
        self._thread = threading.Thread(
            target=self._read_loop, daemon=True, name="PTY"
        )
        self._thread.start()

        if startup_cmd:
            time.sleep(0.3)
            self._write_str(startup_cmd + "\r")

    # ── I/O ──────────────────────────────────────────────────────────────

    _DA_RESP  = "\x1b[?1;0c"
    _DA2_RESP = "\x1b[>0;10;1c"

    def _read_loop(self):
        while self._alive:
            try:
                data = self._pty.read(4096)
                if not data:
                    continue
                if "\x1b[c"  in data or "\x1b[0c" in data:
                    self._write_str(self._DA_RESP)
                if "\x1b[>c" in data or "\x1b[>0c" in data:
                    self._write_str(self._DA2_RESP)
                raw = data.encode("utf-8", errors="replace") \
                      if isinstance(data, str) else data
                self._q.put(raw)
            except EOFError:
                break
            except Exception:
                time.sleep(0.01)

    def _write_str(self, s: str):
        try:
            self._pty.write(s)
        except Exception:
            pass

    def send_key(self, event: pygame.event.Event) -> bool:
        # スクロールモード中は専用キー処理
        if self._scroll_mode:
            if event.key in (pygame.K_PAGEUP, pygame.K_UP):
                self.scroll_by(self.rows // 2)
                return True
            if event.key in (pygame.K_PAGEDOWN, pygame.K_DOWN):
                self.scroll_by(-(self.rows // 2))
                return True
            if event.key in (pygame.K_q, pygame.K_ESCAPE):
                self.exit_scroll_mode()
                return True
            return True  # その他のキーはスクロールモード中無視

        mods = event.mod
        key  = event.key

        # Ctrl+Shift+V: クリップボードからペースト
        if (mods & pygame.KMOD_CTRL) and (mods & pygame.KMOD_SHIFT) and key == pygame.K_v:
            try:
                if not pygame.scrap.get_init():
                    pygame.scrap.init()
                data = pygame.scrap.get(pygame.SCRAP_TEXT)
                if data:
                    text = data.decode("utf-8", errors="replace").rstrip("\x00")
                    self._write_str(text)
            except Exception:
                pass
            return True

        if mods & pygame.KMOD_CTRL:
            if pygame.K_a <= key <= pygame.K_z:
                self._write_str(chr(key - pygame.K_a + 1))
                return True
            if key == pygame.K_LEFTBRACKET:
                self._write_str("\x1b")
                return True

        if key in _KEY_MAP:
            self._write_str(_KEY_MAP[key].decode())
            return True

        # 印字可能文字は TEXTINPUT イベント側で処理するためここでは無視
        # （app.py の TEXTINPUT ハンドラが日本語含むすべての文字を送信する）
        return False

    def send_text(self, text: str):
        self._write_str(text)

    # ── スクロールモード ──────────────────────────────────────────────────

    def enter_scroll_mode(self):
        self._scroll_mode   = True
        self._scroll_offset = 0

    def exit_scroll_mode(self):
        self._scroll_mode   = False
        self._scroll_offset = 0
        # バッファに溜まったデータを流す
        for data in self._scroll_buf:
            self._stream.feed(data)
        self._scroll_buf.clear()
        self._dirty = True

    def scroll_by(self, lines: int):
        """正=過去方向, 負=現在方向。"""
        hist_len = len(self._screen._hist)
        max_off  = max(0, hist_len)
        self._scroll_offset = max(0, min(max_off, self._scroll_offset + lines))
        self._dirty = True

    # ── update ───────────────────────────────────────────────────────────

    def update(self, dt: float = 0.0):
        changed = False
        while True:
            try:
                data = self._q.get_nowait()
                if self._scroll_mode:
                    self._scroll_buf.append(data)  # スクロール中は保留
                else:
                    self._stream.feed(data)
                    changed = True
            except queue.Empty:
                break
        if changed:
            self._dirty = True

        self._cursor_timer += dt
        if self._cursor_timer >= 1.0 / self.CURSOR_BLINK_HZ:
            self._cursor_timer   = 0.0
            self._cursor_visible = not self._cursor_visible

    def resize(self, pixel_width: int, pixel_height: int):
        nc = max(10, pixel_width  // self._cw)
        nr = max(5,  pixel_height // self._ch)
        if nc != self.cols or nr != self.rows:
            self.cols = nc; self.rows = nr
            self.pixel_w = pixel_width; self.pixel_h = pixel_height
            self._screen.resize(nr, nc)
            self._base  = pygame.Surface((pixel_width, pixel_height))
            self._dirty = True
            try:
                self._pty.setwinsize(nr, nc)
            except Exception:
                pass

    # ── 描画 ─────────────────────────────────────────────────────────────

    def get_surface(self, has_focus: bool = True) -> pygame.Surface:
        if self._dirty:
            self._render_base()
            self._dirty = False

        out = self._base.copy()
        if has_focus and self._cursor_visible and not self._scroll_mode:
            self._draw_cursor(out)
        return out

    def _render_base(self):
        self._base.fill(_BG_DEFAULT)

        if self._scroll_mode and self._scroll_offset > 0:
            self._render_scrolled()
        else:
            self._render_screen()

    def _render_screen(self):
        """通常描画：現在の pyte スクリーンバッファを描画。"""
        buf = self._screen.buffer
        for row_idx in range(self.rows):
            row_data = buf.get(row_idx, {})
            for col_idx, ch in row_data.items():
                self._render_cell(self._base, row_idx, col_idx, ch)

    def _render_scrolled(self):
        """スクロールモード描画：履歴 + 現在画面を合成して表示。"""
        hist   = list(self._screen._hist)
        n_hist = len(hist)

        for row_idx in range(self.rows):
            combined = n_hist - self._scroll_offset + row_idx
            if combined < 0:
                line_data = {}
            elif combined < n_hist:
                line_data = hist[combined]
            else:
                screen_row = combined - n_hist
                line_data  = (self._screen.buffer.get(screen_row, {})
                              if 0 <= screen_row < self.rows else {})
            for col_idx, ch in line_data.items():
                self._render_cell(self._base, row_idx, col_idx, ch)

    def _render_cell(self, surf: pygame.Surface,
                     row_idx: int, col_idx: int, ch):
        if ch is None:
            return
        char = ch.data if ch.data else " "

        # ワイド文字プレースホルダー（幅0）はスキップ
        w = getattr(ch, "width", 1) or 1
        if not char:
            return

        fg = _color(ch.fg, is_bg=False)
        bg = _color(ch.bg, is_bg=True)

        # reverse 属性（反転表示）
        if getattr(ch, "reverse", False):
            fg, bg = bg, fg
            if fg == _BG_DEFAULT:
                fg = _FG_DEFAULT
            if bg == _FG_DEFAULT:
                bg = _BG_DEFAULT

        cell_w = self._cw * w   # ワイド文字は2セル分の幅
        px = col_idx * self._cw
        py = row_idx * self._ch

        if bg != _BG_DEFAULT:
            pygame.draw.rect(surf, bg, (px, py, cell_w, self._ch))

        if char == " ":
            return

        bold = getattr(ch, "bold", False)
        # 全角文字はフォールバックフォント優先（Consolas は全角非対応）
        eaw = unicodedata.east_asian_width(char)
        if w == 2 or eaw in ("W", "F"):
            f = self._font_fb
        else:
            f = self._font_bold if bold else self._font
        try:
            glyph = f.render(char, True, fg)
        except Exception:
            try:
                glyph = (self._font_bold if bold else self._font).render(char, True, fg)
            except Exception:
                return

        surf.blit(glyph, (px, py))

        if getattr(ch, "underscore", False):
            pygame.draw.line(surf, fg,
                             (px, py + self._ch - 2),
                             (px + cell_w - 1, py + self._ch - 2))

    def _draw_cursor(self, surf: pygame.Surface):
        cx = self._screen.cursor.x
        cy = self._screen.cursor.y
        if 0 <= cx < self.cols and 0 <= cy < self.rows:
            px = cx * self._cw
            py = cy * self._ch
            cur = pygame.Surface((self._cw, self._ch), pygame.SRCALPHA)
            cur.fill((*_CURSOR_COL, 180))
            surf.blit(cur, (px, py))

    # ── クリーンアップ ────────────────────────────────────────────────────

    def close(self):
        self._alive = False
        try:
            self._pty.terminate()
        except Exception:
            pass
