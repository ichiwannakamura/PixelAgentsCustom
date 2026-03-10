"""
オフィスルーム描画。
3部屋構成：仕事部屋・会議室・休憩室。
アニメ調スタイル（明るい・パステル・カラフル）。
"""
import math
import pygame

# ── Palette ──────────────────────────────────────────────────────────────────
# 壁（明るいクリーム〜ラベンダー）
WALL_TOP    = (252, 248, 242)   # 壁上部 ほぼ白
WALL_MID    = (242, 236, 224)   # 壁中央 クリーム
WALL_BTM    = (228, 218, 204)   # 壁下部
WALL_STRIPE = (235, 228, 214)   # 横ライン
WALL_BASE   = (195, 180, 158)   # 幅木
WALL_R_TOP  = (248, 244, 255)   # 右ゾーン壁（うっすらラベンダー）
WALL_R_BTM  = (235, 230, 248)

# 床 仕事部屋（明るい蜂蜜色フローリング）
WOOD_A      = (218, 178, 112)   # 明るい板
WOOD_B      = (205, 162, 96)    # やや暗い板
WOOD_LINE   = (178, 138, 75)    # 板目ライン
WOOD_GRAIN  = (195, 152, 85)    # 節

# 床 会議室・休憩室
FLOOR_MTG   = (240, 236, 228)   # 会議室：明るいアイボリー
FLOOR_BRK   = (248, 240, 225)   # 休憩室：暖かいクリーム
FLOOR_GRID  = (225, 218, 205)

# 仕切り壁（アニメ調、明るいグレー）
PART_BG     = (185, 178, 168)
PART_FRONT  = (158, 150, 138)
PART_TOP    = (205, 198, 188)
PART_TRIM   = (215, 208, 198)   # 上端トリム

TITLE_BG    = (52, 60, 88)      # ネイビー（アニメタイトルバー感）

# デスク（清潔な白）
DESK_WHITE  = (252, 252, 250)
DESK_HILIT  = (255, 255, 255)
DESK_FRONT  = (218, 215, 210)
DESK_FRONT_B= (188, 184, 178)
DESK_EDGE   = (225, 222, 218)
DESK_SHADOW = (165, 155, 138)
DESK_METAL  = (138, 145, 165)   # 明るいブルーグレー金属
DESK_MTL_HL = (175, 182, 205)
DESK_PANEL  = (158, 165, 185)
DESK_PNL_HL = (188, 196, 218)

# 椅子（パステルブルー = アニメオフィス定番）
CHAIR_BLUE  = (72, 148, 215)    # 鮮やかブルー
CHAIR_BLU_H = (105, 178, 245)   # ハイライト
CHAIR_BLU_D = (48, 112, 175)    # シャドウ・前面
CHAIR_BLU_B = (35, 85, 140)     # 最暗
CHAIR_LEG   = (105, 118, 145)

# モニター（アニメの画面は鮮やか）
MON_FRM     = (48, 52, 72)
MON_SCR1    = (62, 155, 225)
MON_SCR2    = (42, 112, 185)
MON_GLOW    = (120, 198, 255)
MON_ICON    = (255, 222, 88)    # 黄色いLED

# 会議テーブル（明るい木材）
MTG_TBL     = (200, 165, 105)
MTG_TBL_HI  = (228, 195, 132)
MTG_TBL_FR  = (158, 125, 72)
# 会議室椅子（コーラル・サーモン）
MTG_CHAIR   = (225, 105, 88)    # コーラル
MTG_CHAIR_H = (248, 142, 125)
MTG_CHAIR_D = (185, 75, 62)

# ソファ（暖かいアンバー/オレンジ = アニメラウンジ）
SOFA_BODY   = (238, 168, 72)    # アンバーオレンジ
SOFA_SEAT   = (248, 185, 95)
SOFA_CUSH   = (255, 200, 115)
SOFA_FRONT  = (195, 132, 48)
SOFA_HI     = (255, 218, 145)

# 観葉植物（ビビッドグリーン）
POT         = (175, 115, 72)
POT_FRONT   = (138, 85, 48)
POT_RIM     = (198, 145, 98)
LEAF_L      = (78, 198, 88)
LEAF_D      = (42, 152, 55)
LEAF_H      = (118, 228, 128)
TREE_TRUNK  = (148, 98, 58)
TREE_L1     = (58, 188, 72)
TREE_L2     = (38, 152, 52)
TREE_L3     = (88, 218, 102)

# アクセントカラー（アニメらしさ）
ACCENT_PINK = (255, 175, 195)   # サクラピンク
ACCENT_BLUE = (148, 198, 252)
ACCENT_MINT = (138, 225, 198)
ACCENT_YELL = (255, 232, 98)

# 窓（明るいブルースカイ）
WIN_SKY     = (162, 215, 252)
WIN_SKY2    = (195, 235, 255)
WIN_FRM     = (175, 165, 148)
WIN_SILL    = (195, 185, 168)
WIN_CURT    = (252, 210, 220)   # カーテン（ピンク）
WIN_CURT_D  = (238, 175, 188)
WIN_LIGHT   = (255, 248, 232)

# ドア
DOOR_FRM    = (168, 148, 118)
DOOR_FLOOR  = (238, 228, 210)

GOLD        = (252, 205, 58)
GOLD_DK     = (198, 155, 28)

# 星・スパークル
SPARK       = (255, 245, 125)


def _shade(col, f):
    return tuple(max(0, min(255, int(c * f))) for c in col)

def _lerp_col(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))

def _alpha_rect(surf, col, alpha, rect, radius=0):
    """アルファ付き矩形描画"""
    s = pygame.Surface((rect[2], rect[3]), pygame.SRCALPHA)
    pygame.draw.rect(s, (*col, alpha), (0, 0, rect[2], rect[3]), border_radius=radius)
    surf.blit(s, (rect[0], rect[1]))


class Room:
    def __init__(self, width: int, height: int, desks_cfg: list = None):
        self.width   = width
        self.height  = height
        self.floor_y = int(height * 0.44)

        self.div_x = int(width * 0.76)
        self.mtg_y = int(height * 0.72)

        if desks_cfg:
            self.desks = [(d["x"], d["y"]) for d in desks_cfg]
        else:
            fy = self.floor_y
            row_a = fy + 55
            row_b = fy + 148
            xs = [int(self.div_x * p) for p in (0.17, 0.35, 0.53, 0.71)]
            self.desks = [(x, row_a) for x in xs] + [(x, row_b) for x in xs]

        row_ys = sorted(set(d[1] for d in self.desks))
        head_y = ((row_ys[0] + row_ys[1]) // 2) if len(row_ys) >= 2 else (row_ys[0] if row_ys else self.floor_y + 100)
        self.head_x = max(d[0] for d in self.desks) + 125
        self.head_y = head_y

        self._door_wm   = (self.floor_y + 38, self.floor_y + 90)
        self._door_wb   = (self.mtg_y + 18,   self.mtg_y + 70)
        self._door_mb_x = (self.div_x + 65,   self.div_x + 125)

        self._bg = self._build_bg()

    # ── Build ─────────────────────────────────────────────────────────────

    def _build_bg(self) -> pygame.Surface:
        surf = pygame.Surface((self.width, self.height))
        fy, dx, my = self.floor_y, self.div_x, self.mtg_y

        # ── 壁グラデーション ─────────────────────────────────────────────
        for y in range(0, fy):
            t = y / fy
            cl = _lerp_col(WALL_TOP, WALL_BTM, t)
            pygame.draw.line(surf, cl, (0, y), (dx, y))
            cr = _lerp_col(WALL_R_TOP, WALL_R_BTM, t)
            pygame.draw.line(surf, cr, (dx, y), (self.width, y))
        for y in range(32, fy, 44):
            pygame.draw.line(surf, WALL_STRIPE, (0, y), (dx, y), 1)
        pygame.draw.rect(surf, WALL_BASE, (0, fy - 8, self.width, 8))

        # ── 床 ───────────────────────────────────────────────────────────
        self._draw_wood_floor(surf, 0, fy, dx, self.height - fy)
        pygame.draw.rect(surf, FLOOR_MTG, (dx, fy, self.width - dx, my - fy))
        pygame.draw.rect(surf, FLOOR_BRK, (dx, my, self.width - dx, self.height - my))
        # 右ゾーン床の柔らかいグリッド
        for x in range(dx, self.width, 22):
            pygame.draw.line(surf, FLOOR_GRID, (x, fy), (x, self.height), 1)
        for y in range(fy, self.height, 22):
            pygame.draw.line(surf, FLOOR_GRID, (dx, y), (self.width, y), 1)

        # ── 窓光スポット ─────────────────────────────────────────────────
        self._draw_window_light(surf, fy, dx)

        # ── 窓 ───────────────────────────────────────────────────────────
        self._draw_windows(surf, fy, dx)

        # ── 壁仕切り ──────────────────────────────────────────────────────
        pygame.draw.line(surf, WALL_BASE, (0, fy), (self.width, fy), 3)
        self._draw_partition_with_doors(surf, dx, fy)
        self._draw_mtg_break_separator(surf, dx, my)

        # ── コーナー植物 ──────────────────────────────────────────────────
        self._draw_corner_plants(surf, fy, dx, my)

        # ── 島デスク ──────────────────────────────────────────────────────
        self._draw_island(surf)

        # ── ブリッジ ──────────────────────────────────────────────────────
        if self.desks:
            xs_all = sorted(set(d[0] for d in self.desks))
            row_ys = sorted(set(d[1] for d in self.desks))
            if xs_all and len(row_ys) >= 2:
                bx  = xs_all[-1] + 58
                bw  = self.head_x - 44 - bx
                bt  = row_ys[0] - 28
                bb  = row_ys[-1] + 28
                if bw > 0:
                    _alpha_rect(surf, DESK_SHADOW, 45, (bx + 5, bt + 8, bw, bb - bt + 10), 3)
                    pygame.draw.rect(surf, DESK_WHITE, (bx, bt, bw, bb - bt))
                    pygame.draw.rect(surf, DESK_FRONT, (bx, bb, bw, 10))
                    pygame.draw.rect(surf, DESK_FRONT_B,(bx, bb + 9, bw, 2))
                    pygame.draw.rect(surf, DESK_EDGE,  (bx, bt, bw, bb - bt), 1)

        # ── ヘッドデスク ─────────────────────────────────────────────────
        self._draw_head_desk(surf, self.head_x, self.head_y)

        # ── 各部屋 ───────────────────────────────────────────────────────
        self._draw_meeting_room(surf, dx, fy, my)
        self._draw_break_room(surf, dx, my)

        # ── タイトルバー ─────────────────────────────────────────────────
        pygame.draw.rect(surf, TITLE_BG, (0, 0, self.width, 26))
        # タイトルバーのグラデーション風ハイライト
        _alpha_rect(surf, (255, 255, 255), 18, (0, 0, self.width, 13))
        try:
            font = pygame.font.SysFont("consolas", 13)
            lbl = font.render("PixelAgents  —  Agent Office", True, (205, 222, 255))
            surf.blit(lbl, (10, 6))
        except Exception:
            pass

        return surf

    # ── 床描画 ────────────────────────────────────────────────────────────

    def _draw_wood_floor(self, surf, rx, ry, rw, rh):
        plank_h = 16
        for y in range(ry, ry + rh, plank_h):
            col = WOOD_A if ((y // plank_h) % 2 == 0) else WOOD_B
            pygame.draw.rect(surf, col, (rx, y, rw, plank_h - 1))
            pygame.draw.line(surf, WOOD_LINE, (rx, y + plank_h - 1), (rx + rw, y + plank_h - 1))
            kx = rx + 20 + ((y * 137 + 42) % max(1, rw - 40))
            ky = y + 6
            if ky < ry + rh:
                pygame.draw.ellipse(surf, WOOD_GRAIN, (kx, ky, 10, 5))
        for x in range(rx + 80, rx + rw, 88):
            pygame.draw.line(surf, WOOD_GRAIN, (x, ry), (x, ry + rh), 1)

    def _draw_window_light(self, surf, floor_y, limit_x):
        n, win_w = 3, 96
        zone_w  = limit_x - 20
        spacing = zone_w // n
        ls = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        for i in range(n):
            wx = 10 + i * spacing + (spacing - win_w) // 2
            if wx + win_w > limit_x - 10:
                break
            cx = wx + win_w // 2
            pts = [(wx, floor_y), (wx + win_w, floor_y),
                   (cx + 85, floor_y + 115), (cx - 85, floor_y + 115)]
            pygame.draw.polygon(ls, (*WIN_LIGHT, 22), pts)
        surf.blit(ls, (0, 0))

    # ── コーナー植物 ─────────────────────────────────────────────────────

    def _draw_corner_plants(self, surf, fy, dx, my):
        self._draw_tree(surf, 28, fy + 8)
        self._draw_tree(surf, dx - 30, fy + 8)
        self._draw_pot_plant(surf, 30, self.height - 40)
        self._draw_pot_plant(surf, dx - 32, self.height - 40)
        self._draw_pot_plant(surf, dx + 18, fy + 16)
        self._draw_pot_plant(surf, self.width - 20, fy + 16)
        self._draw_tree(surf, self.width - 24, my + 14)

    def _draw_tree(self, surf, cx, base_y):
        # 幹
        pygame.draw.rect(surf, TREE_TRUNK, (cx - 4, base_y - 8, 8, 16), border_radius=1)
        pygame.draw.rect(surf, _shade(TREE_TRUNK, 0.72), (cx + 1, base_y - 6, 3, 12))
        # 下葉
        p1 = [(cx, base_y - 30), (cx - 16, base_y - 9), (cx + 16, base_y - 9)]
        pygame.draw.polygon(surf, TREE_L2, p1)
        pygame.draw.polygon(surf, TREE_L1, [(cx, base_y - 28), (cx - 13, base_y - 10), (cx + 13, base_y - 10)])
        # 中葉
        p2 = [(cx, base_y - 44), (cx - 13, base_y - 25), (cx + 13, base_y - 25)]
        pygame.draw.polygon(surf, TREE_L1, p2)
        pygame.draw.polygon(surf, TREE_L3, [(cx, base_y - 42), (cx - 10, base_y - 26), (cx + 10, base_y - 26)])
        # 上葉
        p3 = [(cx, base_y - 56), (cx - 9, base_y - 41), (cx + 9, base_y - 41)]
        pygame.draw.polygon(surf, TREE_L3, p3)
        # 輪郭
        for p in [p1, p2, p3]:
            pygame.draw.polygon(surf, TREE_L2, p, 1)

    def _draw_pot_plant(self, surf, cx, base_y):
        pts = [(cx - 7, base_y - 13), (cx + 7, base_y - 13),
               (cx + 5, base_y + 1),  (cx - 5, base_y + 1)]
        pygame.draw.polygon(surf, POT,       pts)
        pygame.draw.polygon(surf, POT_FRONT, [(cx - 7, base_y - 5), (cx + 7, base_y - 5),
                                              (cx + 5, base_y + 1), (cx - 5, base_y + 1)])
        pygame.draw.ellipse(surf, POT_RIM,   (cx - 8, base_y - 16, 16, 6))
        for ang, r in [(0, 12), (-36, 10), (36, 10)]:
            rad = math.radians(ang)
            lx = cx + int(r * 0.55 * math.sin(rad))
            ly = base_y - 13 + int(-r * math.cos(rad))
            pygame.draw.ellipse(surf, LEAF_L, (lx - 7, ly - 10, 14, 19))
            pygame.draw.ellipse(surf, LEAF_H, (lx - 3, ly - 6,   6,  8))
            pygame.draw.ellipse(surf, LEAF_D, (lx - 7, ly - 10, 14, 19), 1)
            pygame.draw.line(surf, LEAF_D, (lx, ly - 8), (lx, ly + 7), 1)

    # ── 窓 ────────────────────────────────────────────────────────────────

    def _draw_windows(self, surf, floor_y, limit_x):
        n, win_w, win_h = 3, 96, 90
        zone_w  = limit_x - 20
        spacing = zone_w // n
        for i in range(n):
            wx = 10 + i * spacing + (spacing - win_w) // 2
            wy = 44
            if wx + win_w > limit_x - 10:
                break
            # 外枠（ちょっと浮き出た感じ）
            pygame.draw.rect(surf, _shade(WIN_FRM, 0.7), (wx - 6, wy - 6, win_w + 12, win_h + 12))
            pygame.draw.rect(surf, WIN_FRM,  (wx - 4, wy - 4, win_w + 8,  win_h + 8))
            # ガラス
            pygame.draw.rect(surf, WIN_SKY,  (wx, wy,              win_w, win_h // 2))
            pygame.draw.rect(surf, WIN_SKY2, (wx, wy + win_h // 2, win_w, win_h // 2))
            # クロスバー
            pygame.draw.line(surf, WIN_FRM, (wx + win_w // 2, wy), (wx + win_w // 2, wy + win_h), 2)
            pygame.draw.line(surf, WIN_FRM, (wx, wy + win_h // 2), (wx + win_w, wy + win_h // 2), 2)
            # ガラスハイライト
            pygame.draw.line(surf, (225, 245, 255), (wx + 2, wy + 2), (wx + win_w - 4, wy + 2))
            # カーテン（ピンク、両端）
            pygame.draw.rect(surf, WIN_CURT,  (wx - 4, wy - 3, 8,  win_h + 4), border_radius=2)
            pygame.draw.rect(surf, WIN_CURT_D,(wx - 4, wy - 3, 3,  win_h + 4), border_radius=2)
            pygame.draw.rect(surf, WIN_CURT,  (wx + win_w - 4, wy - 3, 8, win_h + 4), border_radius=2)
            pygame.draw.rect(surf, WIN_CURT_D,(wx + win_w + 1, wy - 3, 3, win_h + 4), border_radius=2)
            # 窓台
            pygame.draw.rect(surf, WIN_SILL,           (wx - 10, wy + win_h, win_w + 20, 8))
            pygame.draw.rect(surf, _shade(WIN_SILL, 0.82),(wx - 10, wy + win_h + 6, win_w + 20, 3))

    # ── 仕切り壁 ──────────────────────────────────────────────────────────

    def _draw_partition_with_doors(self, surf, dx, fy):
        d1_top, d1_bot = self._door_wm
        d2_top, d2_bot = self._door_wb
        ww = 7

        for seg_top, seg_bot in [(fy, d1_top), (d1_bot, d2_top), (d2_bot, self.height)]:
            if seg_bot <= seg_top:
                continue
            h = seg_bot - seg_top
            pygame.draw.rect(surf, PART_BG,    (dx,      seg_top, ww, h))
            pygame.draw.rect(surf, PART_FRONT, (dx + ww, seg_top, 2,  h))
            pygame.draw.line(surf, PART_TRIM,  (dx, seg_top), (dx + ww + 1, seg_top))

        for d_top, d_bot in [(d1_top, d1_bot), (d2_top, d2_bot)]:
            dh = d_bot - d_top
            pygame.draw.rect(surf, DOOR_FLOOR, (dx - 14, d_top, ww + 18, dh))
            pygame.draw.rect(surf, DOOR_FRM,   (dx - 8, d_top,     ww + 12, 4), border_radius=1)
            pygame.draw.rect(surf, DOOR_FRM,   (dx - 8, d_bot - 4, ww + 12, 4), border_radius=1)
            pygame.draw.rect(surf, DOOR_FRM,   (dx - 4, d_top, 4, dh))
            # ドア内側影
            sh = pygame.Surface((4, dh), pygame.SRCALPHA)
            for i in range(4):
                a = 45 - i * 10
                if a > 0:
                    pygame.draw.line(sh, (0, 0, 0, a), (i, 0), (i, dh))
            surf.blit(sh, (dx + ww, d_top))

    def _draw_mtg_break_separator(self, surf, dx, my):
        mb_l, mb_r = self._door_mb_x
        wh = 5
        if mb_l > dx:
            pygame.draw.rect(surf, PART_BG,    (dx,   my,    mb_l - dx, wh))
            pygame.draw.rect(surf, PART_FRONT, (dx,   my+wh, mb_l - dx, 2))
        if self.width > mb_r:
            pygame.draw.rect(surf, PART_BG,    (mb_r, my,    self.width - mb_r, wh))
            pygame.draw.rect(surf, PART_FRONT, (mb_r, my+wh, self.width - mb_r, 2))
        dw = mb_r - mb_l
        pygame.draw.rect(surf, DOOR_FLOOR, (mb_l, my - 4, dw, wh + 6))
        pygame.draw.rect(surf, DOOR_FRM,   (mb_l - 3,  my - 2, 4, wh + 3), border_radius=1)
        pygame.draw.rect(surf, DOOR_FRM,   (mb_r - 1,  my - 2, 4, wh + 3), border_radius=1)

    # ── 島デスク ──────────────────────────────────────────────────────────

    def _draw_island(self, surf):
        if not self.desks:
            return
        row_ys = sorted(set(d[1] for d in self.desks))
        if len(row_ys) < 2:
            return

        row_a_y, row_b_y = row_ys[0], row_ys[1]
        row_a = sorted([d for d in self.desks if d[1] == row_a_y], key=lambda d: d[0])
        row_b = sorted([d for d in self.desks if d[1] == row_b_y], key=lambda d: d[0])
        xs    = sorted(set(d[0] for d in self.desks))
        if not xs:
            return

        min_x  = xs[0]  - 58
        max_x  = xs[-1] + 58
        top_y  = row_a_y - 28
        bot_y  = row_b_y + 28
        tbl_w  = max_x - min_x
        tbl_h  = bot_y - top_y
        face_h = 12

        # 柔らかい影
        _alpha_rect(surf, DESK_SHADOW, 42, (min_x + 7, top_y + 9, tbl_w + 12, tbl_h + face_h + 10), 8)

        # 天板
        pygame.draw.rect(surf, DESK_WHITE, (min_x, top_y, tbl_w, tbl_h), border_radius=7)
        # 天板ハイライト（左上コーナー）
        _alpha_rect(surf, (255, 255, 255), 80, (min_x + 6, top_y + 3, tbl_w - 12, 7), 3)
        pygame.draw.rect(surf, DESK_EDGE,  (min_x, top_y, tbl_w, tbl_h), 1, border_radius=7)

        # 前面エッジ
        pygame.draw.rect(surf, DESK_FRONT,   (min_x + 1, bot_y, tbl_w - 2, face_h), border_radius=3)
        pygame.draw.rect(surf, DESK_FRONT_B, (min_x + 1, bot_y + face_h - 2, tbl_w - 2, 2))

        # 金属脚（明るいブルーグレー）
        leg_h, leg_y = tbl_h - 14, top_y + 7
        for lx in [min_x, max_x - 14]:
            pygame.draw.rect(surf, DESK_METAL,   (lx, leg_y, 14, leg_h), border_radius=2)
            pygame.draw.rect(surf, DESK_MTL_HL,  (lx, leg_y, 14, 4), border_radius=1)
            pygame.draw.rect(surf, _shade(DESK_METAL, 0.7), (lx + 10, leg_y, 4, leg_h))

        for i in range(len(xs) - 1):
            gx = (xs[i] + xs[i + 1]) // 2
            if min_x + 20 < gx < max_x - 20:
                pygame.draw.rect(surf, DESK_METAL,  (gx - 7, leg_y, 14, leg_h), border_radius=2)
                pygame.draw.rect(surf, DESK_MTL_HL, (gx - 7, leg_y, 14, 3))

        # 縦パーティション（アニメ調パステルブルー）
        for i in range(len(xs) - 1):
            px = (xs[i] + xs[i + 1]) // 2
            ph = (bot_y - 5) - (top_y + 5)
            if ph > 4:
                pygame.draw.rect(surf, DESK_PANEL,  (px - 2, top_y + 5, 4, ph))
                pygame.draw.rect(surf, DESK_PNL_HL, (px - 2, top_y + 5, 4, 2))

        # 椅子（パステルブルー）
        for x in xs:
            self._draw_chair_north(surf, x, top_y - 4)
            self._draw_chair_south(surf, x, bot_y + face_h + 3)

        # ワークステーション
        for dx, dy in row_a:
            self._draw_ws_top(surf, dx, dy)
        for dx, dy in row_b:
            self._draw_ws_bot(surf, dx, dy)

    # ── 椅子（パステルブルー）────────────────────────────────────────────

    def _draw_chair_north(self, surf, cx, bottom_y):
        cw, seat_h, back_h = 22, 11, 7
        bx, sy = cx - cw // 2, bottom_y - seat_h
        # 背もたれ
        by2 = sy - back_h + 2
        pygame.draw.rect(surf, CHAIR_BLUE,  (bx, by2, cw, back_h), border_radius=3)
        pygame.draw.rect(surf, CHAIR_BLU_D, (bx, by2 + back_h - 3, cw, 3), border_radius=1)
        pygame.draw.rect(surf, CHAIR_BLU_H, (bx + 2, by2 + 2, cw - 4, 3), border_radius=1)
        # シート
        pygame.draw.rect(surf, CHAIR_BLUE,  (bx, sy, cw, seat_h), border_radius=3)
        pygame.draw.rect(surf, CHAIR_BLU_H, (bx + 2, sy + 2, cw - 4, 4), border_radius=2)
        # 脚
        for lx in [bx + 2, bx + cw - 4]:
            pygame.draw.circle(surf, CHAIR_LEG, (lx, sy + seat_h), 2)

    def _draw_chair_south(self, surf, cx, top_y):
        cw, seat_h, back_h, fh = 22, 12, 7, 5
        bx = cx - cw // 2
        # シート
        pygame.draw.rect(surf, CHAIR_BLUE,  (bx, top_y, cw, seat_h), border_radius=3)
        pygame.draw.rect(surf, CHAIR_BLU_H, (bx + 2, top_y + 2, cw - 4, 5), border_radius=2)
        # 前面エッジ
        pygame.draw.rect(surf, CHAIR_BLU_D, (bx, top_y + seat_h, cw, fh), border_radius=1)
        pygame.draw.rect(surf, CHAIR_BLU_B, (bx, top_y + seat_h + fh - 2, cw, 2))
        # 背もたれ
        pygame.draw.rect(surf, CHAIR_BLUE,  (bx, top_y - back_h + 2, cw, back_h - 2), border_radius=3)
        pygame.draw.rect(surf, CHAIR_BLU_H, (bx + 2, top_y - back_h + 3, cw - 4, 3), border_radius=1)
        # 脚
        for lx in [bx + 2, bx + cw - 4]:
            pygame.draw.circle(surf, CHAIR_LEG, (lx, top_y + seat_h + fh - 1), 2)

    def _draw_chair_west(self, surf, right_x, cy):
        """西向き椅子（島に向かって座る）。right_x = デスク左端"""
        seat_w, seat_h, back_w, front_w = 13, 22, 6, 5
        bx = right_x - back_w - seat_w - front_w
        by = cy - seat_h // 2
        # 背もたれ（右側 = デスク側）
        pygame.draw.rect(surf, CHAIR_BLUE,  (right_x - back_w, by, back_w, seat_h), border_radius=3)
        pygame.draw.rect(surf, CHAIR_BLU_H, (right_x - back_w + 1, by + 2, back_w - 2, 4), border_radius=1)
        # シート
        pygame.draw.rect(surf, CHAIR_BLUE,  (bx + front_w, by, seat_w, seat_h), border_radius=3)
        pygame.draw.rect(surf, CHAIR_BLU_H, (bx + front_w + 2, by + 2, seat_w - 4, 7), border_radius=2)
        # 前面エッジ（左側 = 外側）
        pygame.draw.rect(surf, CHAIR_BLU_D, (bx, by, front_w, seat_h), border_radius=1)
        pygame.draw.rect(surf, CHAIR_BLU_B, (bx, by + seat_h - 2, front_w, 2))
        # 脚
        for ly in [by + 3, by + seat_h - 5]:
            pygame.draw.circle(surf, CHAIR_LEG, (bx + 2, ly), 2)

    # ── ワークステーション ────────────────────────────────────────────────

    def _draw_ws_top(self, surf, x, y):
        lw = 30
        # キーボード
        pygame.draw.rect(surf, (215, 215, 212), (x - lw // 2, y - 10, lw, 9), border_radius=2)
        pygame.draw.rect(surf, (192, 192, 188), (x - lw // 2, y - 10, lw, 9), 1, border_radius=2)
        for kx in range(x - lw // 2 + 2, x + lw // 2 - 1, 4):
            pygame.draw.rect(surf, (195, 195, 190), (kx, y - 9, 3, 4), border_radius=1)
        # モニター（鮮やか）
        pygame.draw.rect(surf, MON_FRM,  (x - lw // 2 - 1, y - 34, lw + 2, 22), border_radius=2)
        pygame.draw.rect(surf, MON_SCR1, (x - lw // 2 + 1, y - 32, lw - 2, 12))
        pygame.draw.rect(surf, MON_SCR2, (x - lw // 2 + 1, y - 20, lw - 2,  8))
        # グロー
        _alpha_rect(surf, MON_GLOW, 55, (x - lw // 2, y - 35, lw, 25), 2)
        pygame.draw.line(surf, MON_GLOW, (x - lw // 2 + 2, y - 31), (x + lw // 2 - 3, y - 31))
        pygame.draw.circle(surf, MON_ICON, (x + lw // 2 - 4, y - 14), 2)

    def _draw_ws_bot(self, surf, x, y):
        lw = 30
        pygame.draw.rect(surf, (215, 215, 212), (x - lw // 2, y + 2,  lw, 9), border_radius=2)
        pygame.draw.rect(surf, (192, 192, 188), (x - lw // 2, y + 2,  lw, 9), 1, border_radius=2)
        for kx in range(x - lw // 2 + 2, x + lw // 2 - 1, 4):
            pygame.draw.rect(surf, (195, 195, 190), (kx, y + 3, 3, 4), border_radius=1)
        pygame.draw.rect(surf, MON_FRM,  (x - lw // 2 - 1, y - 18, lw + 2, 22), border_radius=2)
        pygame.draw.rect(surf, MON_SCR1, (x - lw // 2 + 1, y - 16, lw - 2, 12))
        pygame.draw.rect(surf, MON_SCR2, (x - lw // 2 + 1, y - 4,  lw - 2,  8))
        _alpha_rect(surf, MON_GLOW, 55, (x - lw // 2, y - 19, lw, 25), 2)
        pygame.draw.line(surf, MON_GLOW, (x - lw // 2 + 2, y - 15), (x + lw // 2 - 3, y - 15))
        pygame.draw.circle(surf, MON_ICON, (x + lw // 2 - 4, y + 4), 2)

    # ── ヘッドデスク（横置き・西向き＝頂点のお誕生日席） ────────────────

    def _draw_head_desk(self, surf, x, y):
        dw, dh, fh = 88, 60, 10   # landscape: 幅広・低め
        left  = x - dw // 2
        top   = y - dh // 2
        bot   = y + dh // 2

        # ゴールドグロー（特別感）
        _alpha_rect(surf, GOLD, 22, (left - 5, top - 5, dw + 10, dh + fh + 10), 10)

        # 柔らかい影
        _alpha_rect(surf, DESK_SHADOW, 52, (left + 5, top + 8, dw + 10, dh + fh + 8), 8)

        # 天板
        pygame.draw.rect(surf, DESK_WHITE,  (left, top, dw, dh), border_radius=7)
        _alpha_rect(surf, (255, 255, 255), 82, (left + 5, top + 4, dw - 10, 6), 2)
        pygame.draw.rect(surf, DESK_EDGE,   (left, top, dw, dh), 1, border_radius=7)

        # 前面エッジ（南側）
        pygame.draw.rect(surf, DESK_FRONT,   (left + 1, bot, dw - 2, fh), border_radius=3)
        pygame.draw.rect(surf, DESK_FRONT_B, (left + 1, bot + fh - 2, dw - 2, 2))

        # 金属脚
        for lx in [left + 4, x + dw // 2 - 16]:
            pygame.draw.rect(surf, DESK_METAL,   (lx, top + 6, 12, dh - 12), border_radius=2)
            pygame.draw.rect(surf, DESK_MTL_HL,  (lx, top + 6, 12, 4), border_radius=1)

        # ゴールドアクセント（上・下・左端）
        pygame.draw.rect(surf, GOLD,    (left, top,     dw, 4),  border_radius=3)
        pygame.draw.rect(surf, GOLD_DK, (left, top + 3, dw, 1))
        pygame.draw.rect(surf, GOLD,    (left, bot - 4, dw, 4),  border_radius=3)
        # 左端（チームに向かう面 = フロント）
        pygame.draw.rect(surf, GOLD,    (left,     top, 5, dh + fh), border_radius=2)
        pygame.draw.rect(surf, GOLD_DK, (left + 4, top, 1, dh + fh))

        # ワークステーション（右寄り配置）
        mx = x + 14
        lw = 28
        pygame.draw.rect(surf, (215, 215, 210), (mx - lw // 2, y + 4,  lw, 8), border_radius=2)
        pygame.draw.rect(surf, MON_FRM,  (mx - lw // 2 - 1, y - 13, lw + 2, 19), border_radius=2)
        pygame.draw.rect(surf, MON_SCR1, (mx - lw // 2 + 1, y - 11, lw - 2,  9))
        pygame.draw.rect(surf, MON_SCR2, (mx - lw // 2 + 1, y - 2,  lw - 2,  5))
        _alpha_rect(surf, MON_GLOW, 60, (mx - lw // 2, y - 14, lw, 21), 2)
        pygame.draw.circle(surf, GOLD, (mx + lw // 2 - 2, y + 5), 3)

        # 西向き椅子（チームを向く ← ）
        self._draw_chair_west(surf, left, y)

        # 王冠（頂点マーカー）
        cy2 = top - 7
        pts = [(x - 11, cy2), (x - 6, cy2 - 11), (x, cy2 - 7),
               (x + 6, cy2 - 11), (x + 11, cy2)]
        pygame.draw.lines(surf, GOLD_DK, False, [(p[0]+1, p[1]+1) for p in pts], 2)
        pygame.draw.lines(surf, GOLD,    False, pts, 2)
        for px2, py2 in [(x - 6, cy2 - 11), (x, cy2 - 7), (x + 6, cy2 - 11)]:
            pygame.draw.circle(surf, GOLD,    (px2, py2), 3)
            pygame.draw.circle(surf, GOLD_DK, (px2, py2), 3, 1)
        # スパークル（★）
        for sx, sy, sr in [(x + 16, cy2 - 13, 3), (x - 16, cy2 - 9, 2), (x + 2, cy2 - 17, 2)]:
            pygame.draw.line(surf, SPARK, (sx - sr, sy), (sx + sr, sy), 1)
            pygame.draw.line(surf, SPARK, (sx, sy - sr), (sx, sy + sr), 1)
            pygame.draw.line(surf, SPARK, (sx-sr+1, sy-sr+1), (sx+sr-1, sy+sr-1), 1)
            pygame.draw.line(surf, SPARK, (sx+sr-1, sy-sr+1), (sx-sr+1, sy+sr-1), 1)

    # ── 会議室 ────────────────────────────────────────────────────────────

    def _draw_meeting_room(self, surf, div_x, floor_y, mid_y):
        rx  = div_x + 8
        rw  = self.width - div_x - 8
        ry  = floor_y + 8
        rh  = mid_y - floor_y - 10
        cx  = rx + rw // 2
        cy  = ry + rh // 2 + 8
        tw  = min(rw - 22, 115)
        th  = min(rh - 44, 48)
        fh  = 9

        self._draw_zone_label(surf, "会議室", cx, ry + 5)

        # 大型スクリーン（アニメ風 明るいUI表示）
        sv_w, sv_h = min(rw - 28, 82), 28
        pygame.draw.rect(surf, (38, 38, 50), (cx - sv_w // 2 - 3, ry + 20, sv_w + 6, sv_h + 5), border_radius=4)
        pygame.draw.rect(surf, (18, 18, 28), (cx - sv_w // 2,     ry + 22, sv_w,     sv_h), border_radius=3)
        # 画面内容
        pygame.draw.rect(surf, (28, 65, 120), (cx - sv_w // 2 + 2, ry + 24, sv_w - 4, sv_h - 4))
        pygame.draw.line(surf, (62, 128, 215), (cx - sv_w // 2 + 3, ry + 25), (cx - sv_w // 2 + sv_w // 3, ry + 25))
        pygame.draw.rect(surf, (82, 178, 255), (cx - sv_w // 2 + 4, ry + 28, sv_w // 3, 4), border_radius=1)
        pygame.draw.rect(surf, (58, 148, 225), (cx - sv_w // 2 + 4, ry + 34, sv_w * 2 // 3, 3), border_radius=1)
        pygame.draw.rect(surf, (48, 118, 185), (cx - sv_w // 2 + 4, ry + 39, sv_w // 2, 3), border_radius=1)
        # グロー
        _alpha_rect(surf, (82, 148, 255), 25, (cx - sv_w // 2 - 2, ry + 21, sv_w + 4, sv_h + 2), 3)

        # テーブル
        _alpha_rect(surf, (0, 0, 0), 35, (cx - tw // 2 + 4, cy - th // 2 + 6, tw + 8, th + fh + 8), 10)
        pygame.draw.rect(surf, MTG_TBL,    (cx - tw // 2, cy - th // 2, tw, th), border_radius=8)
        pygame.draw.rect(surf, MTG_TBL_HI, (cx - tw // 2 + 4, cy - th // 2 + 4, tw - 8, 7), border_radius=4)
        pygame.draw.rect(surf, _shade(MTG_TBL, 0.82), (cx - tw // 2, cy - th // 2, tw, th), 1, border_radius=8)

        bot = cy + th // 2
        pygame.draw.rect(surf, MTG_TBL_FR,            (cx - tw // 2 + 1, bot, tw - 2, fh), border_radius=2)
        pygame.draw.rect(surf, _shade(MTG_TBL_FR, 0.8),(cx - tw // 2 + 1, bot + fh - 2, tw - 2, 2))

        # コーラル椅子
        self._draw_mtg_chair(surf, cx,              cy - th // 2 - 13, "n")
        self._draw_mtg_chair(surf, cx,              bot + fh + 5,      "s")
        self._draw_mtg_chair(surf, cx - tw // 2 - 13, cy,              "w")
        self._draw_mtg_chair(surf, cx + tw // 2 + 13, cy,              "e")

    def _draw_mtg_chair(self, surf, cx, cy, direction):
        cw, ch = (24, 13) if direction in ("n", "s") else (13, 24)
        bx, by = cx - cw // 2, cy - ch // 2
        pygame.draw.rect(surf, MTG_CHAIR,   (bx, by, cw, ch), border_radius=3)
        pygame.draw.rect(surf, MTG_CHAIR_H, (bx + 2, by + 2, cw - 4, ch // 2), border_radius=2)
        if direction == "s":
            pygame.draw.rect(surf, MTG_CHAIR_D, (bx, by + ch, cw, 5), border_radius=1)
        pygame.draw.rect(surf, MTG_CHAIR_D, (bx, by, cw, ch), 1, border_radius=3)

    # ── 休憩室 ────────────────────────────────────────────────────────────

    def _draw_break_room(self, surf, div_x, mid_y):
        rx  = div_x + 8
        rw  = self.width - div_x - 8
        cx  = rx + rw // 2
        fh  = 9

        self._draw_zone_label(surf, "休憩室", cx, mid_y + 5)

        sx, sy = rx + 4, mid_y + 26
        sw, sh_s = rw - 8, 46

        # 丸テーブル（アニメ風）
        tr = 18
        tx, ty = cx - 18, mid_y + 70
        _alpha_rect(surf, (0, 0, 0), 32, (tx - tr + 2, ty - tr + 4, tr * 2, tr * 2))
        pygame.draw.ellipse(surf, MTG_TBL,    (tx - tr, ty - tr, tr * 2, tr * 2))
        pygame.draw.ellipse(surf, MTG_TBL_HI, (tx - tr + 3, ty - tr + 3, tr - 2, 9))
        pygame.draw.ellipse(surf, _shade(MTG_TBL, 0.85), (tx - tr, ty - tr, tr * 2, tr * 2), 1)
        # テーブル上の飾り（小さな花瓶風）
        pygame.draw.rect(surf, ACCENT_PINK, (tx - 3, ty - 8, 6, 10), border_radius=2)
        pygame.draw.ellipse(surf, ACCENT_PINK, (tx - 6, ty - 12, 12, 8))
        pygame.draw.ellipse(surf, (255, 215, 225), (tx - 4, ty - 11, 8, 5))

        # ソファ（アンバーオレンジ）
        _alpha_rect(surf, (0, 0, 0), 42, (sx + 3, sy + 5, sw + 8, sh_s + fh + 8), 8)

        # 背もたれ
        pygame.draw.rect(surf, SOFA_BODY, (sx, sy, sw, 17), border_radius=5)
        pygame.draw.rect(surf, SOFA_HI,   (sx + 4, sy + 3, sw - 8, 7), border_radius=3)
        # シート
        pygame.draw.rect(surf, SOFA_SEAT, (sx, sy + 17, sw, sh_s - 17), border_radius=4)
        # クッション
        cw2 = (sw - 12) // 3
        for i in range(3):
            cx2 = sx + 6 + i * (cw2 + 3)
            pygame.draw.rect(surf, SOFA_CUSH, (cx2, sy + 19, cw2, sh_s - 26), border_radius=4)
            pygame.draw.rect(surf, SOFA_HI,   (cx2 + 2, sy + 21, cw2 - 4, 4), border_radius=2)
        # アームレスト
        pygame.draw.rect(surf, SOFA_BODY, (sx, sy, 13, sh_s), border_radius=4)
        pygame.draw.rect(surf, SOFA_HI,   (sx + 2, sy + 2, 9, 7), border_radius=2)
        pygame.draw.rect(surf, SOFA_BODY, (sx + sw - 13, sy, 13, sh_s), border_radius=4)
        pygame.draw.rect(surf, SOFA_HI,   (sx + sw - 11, sy + 2, 9, 7), border_radius=2)
        # 前面エッジ
        bot = sy + sh_s
        pygame.draw.rect(surf, SOFA_FRONT,            (sx + 1, bot, sw - 2, fh), border_radius=2)
        pygame.draw.rect(surf, _shade(SOFA_FRONT, 0.78),(sx + 1, bot + fh - 2, sw - 2, 2))

    # ── ゾーンラベル ──────────────────────────────────────────────────────

    def _draw_zone_label(self, surf, text, cx, ty):
        try:
            fp = pygame.font.match_font("Yu Gothic UI") or pygame.font.match_font("Meiryo")
            font = pygame.font.Font(fp, 11) if fp else pygame.font.SysFont("consolas", 10)
            lbl = font.render(text, True, (148, 135, 115))
            surf.blit(lbl, (cx - lbl.get_width() // 2, ty))
        except Exception:
            pass

    # ── Public API ────────────────────────────────────────────────────────

    def draw(self, screen: pygame.Surface):
        screen.blit(self._bg, (0, 0))

    def get_desk_positions(self) -> list:
        return [(dx, dy + 52) for dx, dy in self.desks]

    def get_orchestrator_desk(self) -> tuple:
        # 西向き椅子のシート中央（チームを向いて座る）
        # desk left = head_x - 44, chair 25px wide → center x = head_x - 44 - 13
        return (self.head_x - 57, self.head_y + 11)

    def get_meeting_positions(self) -> list[tuple]:
        fy, dx, my = self.floor_y, self.div_x, self.mtg_y
        rx, rw = dx + 8, self.width - dx - 8
        cy = (fy + 8) + (my - fy - 10) // 2 + 8
        tw, th = min(rw - 22, 115), min((my - fy - 10) - 44, 48)
        cx = rx + rw // 2
        return [
            (cx - tw // 4, cy - th // 2 - 24), (cx + tw // 4, cy - th // 2 - 24),
            (cx - tw // 4, cy + th // 2 + 24), (cx + tw // 4, cy + th // 2 + 24),
            (cx - tw // 2 - 24, cy),            (cx + tw // 2 + 24, cy),
        ]

    def get_break_positions(self) -> list[tuple]:
        dx, my = self.div_x, self.mtg_y
        cx = dx + 8 + (self.width - dx - 8) // 2
        sy = my + 26 + 46 + 18
        return [(cx - 40, sy), (cx, sy), (cx + 40, sy),
                (cx - 40, sy + 28), (cx, sy + 28), (cx + 40, sy + 28)]

    def get_walkable_bounds(self, zone: str = "work") -> tuple:
        if zone == "meeting":
            return (self.div_x + 12, self.floor_y + 12, self.width - 12, self.mtg_y - 12)
        elif zone == "break":
            return (self.div_x + 12, self.mtg_y + 12, self.width - 12, self.height - 12)
        else:
            return (50, self.floor_y + 50, self.div_x - 30, self.height - 25)
