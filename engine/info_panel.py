"""
エージェント情報パネル。
参考画像スタイル：セッション名・CMD>表示・プログレスバー・ステータスバッジ。
"""
import os
import time
import math
import pygame

# ── Palette ──────────────────────────────────────────────────────────────────
BG        = (12,  15,  22)    # 最暗背景
HDR_BG    = (16,  20,  32)    # ヘッダー
CARD_BG   = (20,  26,  40)    # カード通常
CARD_SEL  = (24,  36,  58)    # カード選択中
CARD_HVR  = (22,  30,  46)    # カードホバー
BORDER    = (32,  42,  62)    # カード枠
DIV_LINE  = (28,  36,  52)    # 区切り線
FOOTER_BG = (14,  18,  28)    # フッター

# ステータスバッジ（参考画像スタイル）
STATUS = {
    "idle":    {"label": "IDLE",    "fg": (180, 185, 195), "bg": (32,  36,  50),  "bar": (68,  78,  98)},
    "work":    {"label": "WORKING", "fg": (255, 255, 255), "bg": (188,  48,  52),  "bar": (225,  78,  72)},
    "wait":    {"label": "WAITING", "fg": (255, 245, 180), "bg": ( 88,  72,  18),  "bar": (218, 175,  52)},
    "blocked": {"label": "BLOCKED", "fg": (255, 180, 180), "bg": (128,  28,  28),  "bar": (255,  62,  62)},
}
STATUS_DEFAULT = {"label": "???", "fg": (155, 165, 175), "bg": (28, 32, 45), "bar": (55, 65, 85)}

ORC_STYLE = {"label": "ORCHESTR", "fg": (255, 235, 128), "bg": (75, 52, 8), "bar": (215, 168, 48)}
ORC_TOOLS = {"Task", "dispatch_agent", "computer_use"}

# MAIN バッジ（プロジェクトバッジ）
MAIN_BADGE_BG = (28, 58, 125)
MAIN_BADGE_FG = (145, 185, 255)

# テキストカラー
TXT_NAME  = (210, 228, 255)   # セッション名
TXT_PROJ  = (105, 130, 165)   # プロジェクト名
TXT_CMD   = (88,  188, 118)   # CMD> 出力
TXT_CMD_K = (62,  148,  88)   # CMD> プレフィックス
TXT_TIME  = (52,   72,  98)   # 経過時間
TXT_DIM   = (45,   62,  88)   # 暗めのテキスト
TXT_MSG   = (118, 148, 178)   # メッセージ

# プログレスバー背景
BAR_BG    = (22,  28,  42)


def _alpha_surf(w, h, col, alpha, radius=0):
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    pygame.draw.rect(s, (*col, alpha), (0, 0, w, h), border_radius=radius)
    return s


class InfoPanel:
    def __init__(self, x: int, y: int, width: int, height: int):
        self.x = x
        self.y = y
        self.w = width
        self.h = height

        self._sessions = []
        self._selected: str | None = None
        self._scroll   = 0

        self._f_hdr  = pygame.font.SysFont("consolas", 13, bold=True)
        self._f_name = pygame.font.SysFont("consolas", 11, bold=True)
        self._f_mid  = pygame.font.SysFont("consolas", 10)
        self._f_sm   = pygame.font.SysFont("consolas", 9)
        self._f_cmd  = pygame.font.SysFont("consolas", 10)

        jp = pygame.font.match_font("Yu Gothic UI") or pygame.font.match_font("Meiryo")
        self._f_jp  = pygame.font.Font(jp, 10) if jp else self._f_sm
        self._f_jp2 = pygame.font.Font(jp, 11) if jp else self._f_mid

    # ── public ───────────────────────────────────────────────────────────────

    def update_sessions(self, sessions):
        self._sessions = sessions

    def select(self, session_id: str | None):
        self._selected = session_id

    def selected_id(self) -> str | None:
        return self._selected

    def handle_click(self, mx: int, my: int) -> str | None:
        if not (self.x <= mx <= self.x + self.w and self.y <= my <= self.y + self.h):
            return None
        cy = self.y + 36
        for sess in self._sessions:
            ch = self._card_h(sess)
            if cy <= my <= cy + ch:
                self._selected = sess.session_id
                return sess.session_id
            cy += ch + 4
            if cy > self.y + self.h:
                break
        return None

    def draw(self, surf: pygame.Surface):
        # 背景
        pygame.draw.rect(surf, BG, (self.x, self.y, self.w, self.h))

        self._draw_header(surf)

        # カード描画エリア（フッター分を除く）
        footer_h = 38
        content_h = self.h - 36 - footer_h

        # クリッピング用サーフェス
        content = pygame.Surface((self.w, content_h), pygame.SRCALPHA)
        cy = 0
        for sess in self._sessions:
            ch = self._card_h(sess)
            if cy + ch > content_h:
                break
            self._draw_card(content, sess, cy, ch)
            cy += ch + 4

        if not self._sessions:
            self._draw_empty(content, content_h)

        surf.blit(content, (self.x, self.y + 36))

        # フッター
        self._draw_footer(surf, footer_h)

    # ── ヘッダー ─────────────────────────────────────────────────────────────

    def _draw_header(self, surf):
        hh = 36
        pygame.draw.rect(surf, HDR_BG, (self.x, self.y, self.w, hh))
        pygame.draw.line(surf, DIV_LINE,
                         (self.x, self.y + hh - 1), (self.x + self.w, self.y + hh - 1), 1)

        n_work  = sum(1 for s in self._sessions if s.state == "work")
        n_wait  = sum(1 for s in self._sessions if s.state == "wait")
        n_total = len(self._sessions)

        # タイトル
        title = self._f_hdr.render("AGENT MONITOR", True, (155, 185, 225))
        surf.blit(title, (self.x + 10, self.y + 5))

        # カウンター
        count_txt = f"{n_work}W {n_wait}I / {n_total}"
        count = self._f_sm.render(count_txt, True, (72, 95, 128))
        surf.blit(count, (self.x + 10, self.y + 22))

        # パルスドット
        t = time.time()
        pulse = int(t * 2) % 2
        dot_col = (48, 225, 118) if pulse else (28, 155, 78)
        pygame.draw.circle(surf, dot_col, (self.x + self.w - 14, self.y + 14), 5)
        pygame.draw.circle(surf, (255, 255, 255), (self.x + self.w - 14, self.y + 14), 5, 1)
        # グロー
        glow = _alpha_surf(16, 16, dot_col, 40, 8)
        surf.blit(glow, (self.x + self.w - 22, self.y + 6))

    # ── カード ───────────────────────────────────────────────────────────────

    def _card_h(self, sess) -> int:
        base = 80
        if sess.session_id == self._selected:
            lm = getattr(sess, "last_message", "")
            if lm:
                base += 16
        return base

    def _draw_card(self, surf, sess, cy: int, ch: int):
        is_sel = sess.session_id == self._selected
        is_orc = getattr(sess, "tool_name", "") in ORC_TOOLS
        state  = sess.state

        st     = ORC_STYLE if is_orc else STATUS.get(state, STATUS_DEFAULT)
        bg_col = CARD_SEL  if is_sel else CARD_BG

        cx2 = 4
        cw  = self.w - 8

        # カード背景
        pygame.draw.rect(surf, bg_col, (cx2, cy, cw, ch), border_radius=6)
        if is_sel:
            pygame.draw.rect(surf, (42, 88, 168), (cx2, cy, cw, ch), 1, border_radius=6)
        else:
            pygame.draw.rect(surf, BORDER, (cx2, cy, cw, ch), 1, border_radius=6)

        # 左アクセントバー（状態カラー）
        bar_col = st["bar"]
        pygame.draw.rect(surf, bar_col, (cx2, cy + 2, 3, ch - 4), border_radius=2)

        # ── Row 1: セッション名 + MAIN バッジ + ステータスバッジ ──────────
        proj = _project_name(sess.path)
        name_lbl = self._f_name.render(proj[:18], True,
                                       (255, 220, 128) if is_orc else TXT_NAME)
        surf.blit(name_lbl, (cx2 + 10, cy + 7))

        # MAIN バッジ（プロジェクト名の右）
        badge_main = self._f_sm.render("MAIN", True, MAIN_BADGE_FG)
        bm_x = cx2 + 10 + name_lbl.get_width() + 5
        bm_w = badge_main.get_width() + 8
        pygame.draw.rect(surf, MAIN_BADGE_BG, (bm_x, cy + 8, bm_w, 13), border_radius=3)
        surf.blit(badge_main, (bm_x + 4, cy + 9))

        # ステータスバッジ（右端）
        st_lbl = self._f_sm.render(st["label"], True, st["fg"])
        st_w   = st_lbl.get_width() + 10
        st_x   = cx2 + cw - st_w - 3
        pygame.draw.rect(surf, st["bg"], (st_x, cy + 7, st_w, 14), border_radius=3)
        surf.blit(st_lbl, (st_x + 5, cy + 8))

        # ── Row 2: CMD> 表示 ──────────────────────────────────────────────
        tool = getattr(sess, "tool_name", "")
        lm   = getattr(sess, "last_message", "")
        cmd_text = tool or (lm[:28] if lm else "Idling...")
        cmd_text = cmd_text[:30]

        cmd_prefix = self._f_cmd.render("CMD>", True, TXT_CMD_K)
        cmd_body   = self._f_cmd.render(f" {cmd_text}", True, TXT_CMD)
        surf.blit(cmd_prefix, (cx2 + 10, cy + 26))
        surf.blit(cmd_body,   (cx2 + 10 + cmd_prefix.get_width(), cy + 26))

        # ── Row 3: プログレスバー ─────────────────────────────────────────
        bar_x  = cx2 + 10
        bar_y  = cy + 42
        bar_w  = cw - 20
        bar_h  = 5

        pygame.draw.rect(surf, BAR_BG, (bar_x, bar_y, bar_w, bar_h), border_radius=2)

        fill_w = self._bar_fill(sess, bar_w)
        if fill_w > 0:
            # グラデーションバー
            self._draw_gradient_bar(surf, bar_x, bar_y, fill_w, bar_h,
                                    bar_col, _lighter(bar_col, 1.4))

        # ── Row 4: セッションID + 経過時間 ───────────────────────────────
        sid_lbl = self._f_sm.render(sess.session_id[:14], True, TXT_PROJ)
        surf.blit(sid_lbl, (cx2 + 10, cy + 52))

        elapsed = time.time() - sess.last_mod
        t_lbl   = self._f_sm.render(_time_str(elapsed), True, TXT_TIME)
        surf.blit(t_lbl, (cx2 + cw - t_lbl.get_width() - 6, cy + 52))

        # ── 選択時展開：最後のメッセージ ─────────────────────────────────
        if is_sel and lm:
            lm_short = lm[:34] + ("…" if len(lm) > 34 else "")
            pygame.draw.line(surf, BORDER,
                             (cx2 + 8, cy + ch - 18), (cx2 + cw - 8, cy + ch - 18), 1)
            lm_lbl = self._f_jp.render(f'"{lm_short}"', True, TXT_MSG)
            surf.blit(lm_lbl, (cx2 + 10, cy + ch - 14))

    def _bar_fill(self, sess, max_w: int) -> int:
        """状態に応じたプログレスバーの幅を返す"""
        t = time.time()
        state = sess.state
        if state == "work":
            # 時間経過でゆっくり増減するアニメーション
            phase = (t * 0.3 + hash(sess.session_id) * 0.01) % 1.0
            return int(max_w * (0.35 + 0.55 * abs(math.sin(phase * math.pi))))
        elif state == "wait":
            return int(max_w * 0.45)
        elif state == "blocked":
            # 点滅
            return max_w if int(t * 3) % 2 else int(max_w * 0.9)
        else:  # idle
            return int(max_w * 0.08)

    def _draw_gradient_bar(self, surf, x, y, w, h, col_l, col_r):
        """左右グラデーションのバー"""
        if w <= 0:
            return
        bar_s = pygame.Surface((w, h), pygame.SRCALPHA)
        for i in range(w):
            t = i / max(w - 1, 1)
            col = tuple(int(col_l[c] + (col_r[c] - col_l[c]) * t) for c in range(3))
            pygame.draw.line(bar_s, (*col, 230), (i, 0), (i, h))
        # 上部ハイライト
        pygame.draw.line(bar_s, (255, 255, 255, 60), (0, 0), (w, 0))
        surf.blit(bar_s, (x, y))

    def _draw_empty(self, surf, content_h: int):
        m = self._f_mid.render("No active sessions", True, (48, 68, 95))
        surf.blit(m, (self.w // 2 - m.get_width() // 2, content_h // 2 - 16))
        h = self._f_sm.render("~/.claude/projects/ 監視中", True, (36, 52, 75))
        surf.blit(h, (self.w // 2 - h.get_width() // 2, content_h // 2 + 2))

    # ── フッター ─────────────────────────────────────────────────────────────

    def _draw_footer(self, surf, footer_h: int):
        fy = self.y + self.h - footer_h
        pygame.draw.rect(surf, FOOTER_BG, (self.x, fy, self.w, footer_h))
        pygame.draw.line(surf, DIV_LINE, (self.x, fy), (self.x + self.w, fy), 1)

        # セッションミニドット（最大8個）
        dot_r  = 5
        dot_sp = 14
        start_x = self.x + 10
        for i, sess in enumerate(self._sessions[:8]):
            is_orc = getattr(sess, "tool_name", "") in ORC_TOOLS
            st = ORC_STYLE if is_orc else STATUS.get(sess.state, STATUS_DEFAULT)
            col = st["bar"]
            dx = start_x + i * dot_sp
            dy = fy + footer_h // 2

            # グロー
            glow = _alpha_surf(dot_r * 4, dot_r * 4, col, 35, dot_r * 2)
            surf.blit(glow, (dx - dot_r * 2, dy - dot_r * 2))

            pygame.draw.circle(surf, col, (dx, dy), dot_r)
            if sess.session_id == self._selected:
                pygame.draw.circle(surf, (255, 255, 255), (dx, dy), dot_r, 1)
            else:
                pygame.draw.circle(surf, _lighter(col, 0.5), (dx, dy), dot_r, 1)

        # ゲートウェイステータス
        gw = self._f_sm.render("● Gateway Online", True, (48, 198, 108))
        surf.blit(gw, (self.x + self.w - gw.get_width() - 8, fy + footer_h // 2 - 5))


# ── helpers ──────────────────────────────────────────────────────────────────

def _lighter(col, f):
    return tuple(max(0, min(255, int(c * f))) for c in col)


def _project_name(path: str) -> str:
    try:
        parts = path.replace("\\", "/").split("/")
        for i, p in enumerate(parts):
            if p == "projects" and i + 1 < len(parts):
                encoded = parts[i + 1]
                decoded = encoded.replace("--", "/").replace("-", "/")
                segments = [s for s in decoded.split("/") if s]
                for seg in reversed(segments):
                    if seg and seg not in ("", "dev", "src"):
                        return seg[:22] if len(seg) <= 22 else seg[:10] + "…" + seg[-9:]
    except Exception:
        pass
    return os.path.basename(os.path.dirname(path))[:22]


def _time_str(elapsed: float) -> str:
    if elapsed < 5:
        return "just now"
    if elapsed < 60:
        return f"{int(elapsed)}s ago"
    if elapsed < 3600:
        return f"{int(elapsed / 60)}m ago"
    return f"{int(elapsed / 3600)}h ago"
