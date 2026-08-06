import math
import random
import pygame
from engine.sprite_loader import SpriteSheet


class Character:
    SPEED = 72  # px/sec

    DOT_COLORS = {
        "idle":    (100, 210, 100),
        "walk":    (100, 160, 255),
        "work":    (255, 200,  50),
        "wait":    (230, 220,  80),
        "blocked": (255,  70,  70),
    }

    def __init__(self, cfg: dict, room):
        self.id    = cfg.get("id",   "agent")
        self.name  = cfg.get("name", "Agent")
        self.room  = room

        self.x = float(cfg.get("start_x", 300))
        self.y = float(cfg.get("start_y", 400))
        self.tx, self.ty = self.x, self.y
        self._on_arrive        = "idle"
        self._on_arrive_bubble = ""

        self.assigned_desk: tuple | None = None
        self.meeting_pos:   tuple | None = None   # 会議室の席
        self.break_pos:     tuple | None = None   # 休憩室の位置
        self.current_zone:  str          = "work" # 現在の部屋

        self.sheet = SpriteSheet(cfg["sprite_dir"])

        self.anim       = self.sheet.get_animation("idle")
        self.anim_frame = 0
        self.anim_timer = 0.0

        self.state          = "idle"
        self.state_timer    = 0.0
        self.state_duration = random.uniform(1.5, 3.5)
        self.direction      = 1

        self.bob_time  = random.uniform(0, math.tau)
        self.walk_phase = 0.0

        self.bubble_text  = ""
        self.bubble_timer = 0.0

        self._font = pygame.font.SysFont("consolas", 11)
        _jp = pygame.font.match_font("Yu Gothic UI") or pygame.font.match_font("Meiryo")
        self._bubble_font = (pygame.font.Font(_jp, 13) if _jp
                             else pygame.font.SysFont("consolas", 13, bold=True))

        walk_anim = self.sheet.get_animation("walk")
        self._walk_frames_r = walk_anim.get("frames", [])
        self._walk_frames_l = [pygame.transform.flip(f, True, False)
                               for f in self._walk_frames_r]
        self._walk_fps = walk_anim.get("fps", 7)
        self._walk_fd  = 1.0 / self._walk_fps if self._walk_fps > 0 else 9999

        self._shadow = self._make_shadow(
            int(self.sheet.sprite_size[0] * 0.55),
            9
        )

    # ── public API ─────────────────────────────────────────────────────────

    def set_state(self, state: str, bubble: str = ""):
        """
        セッション状態に応じた部屋へ移動してからstateを適用。
        - work    → 仕事部屋のデスク
        - wait    → 会議室の席
        - blocked → デスク（仕事部屋）でそのまま
        """
        target    = None
        dest_zone = self.current_zone

        if state == "work" and self.assigned_desk is not None:
            target    = self.assigned_desk
            dest_zone = "work"
        elif state == "wait" and self.meeting_pos is not None:
            target    = self.meeting_pos
            dest_zone = "meeting"
        elif state == "blocked" and self.assigned_desk is not None:
            target    = self.assigned_desk
            dest_zone = "work"

        if target and math.hypot(self.x - target[0], self.y - target[1]) > 20:
            self.tx, self.ty       = target
            self._on_arrive        = state
            self._on_arrive_bubble = bubble
            self.current_zone      = dest_zone
            self._begin_walk()
            return

        self._apply_state(state, bubble)

    def go_idle_to_break(self, bubble: str = ""):
        """セッション終了時 → 休憩室へ移動してidle。"""
        if self.break_pos and math.hypot(self.x - self.break_pos[0], self.y - self.break_pos[1]) > 20:
            self.tx, self.ty       = self.break_pos
            self._on_arrive        = "idle"
            self._on_arrive_bubble = bubble
            self.current_zone      = "break"
            self._begin_walk()
        else:
            self.current_zone = "break"
            self._apply_state("idle", bubble)

    def _begin_walk(self):
        self.state       = "walk"
        self.state_timer = 0.0
        self.anim_frame  = 0
        self.anim_timer  = 0.0
        self.walk_phase  = 0.0
        dx = self.tx - self.x
        if abs(dx) > 4:
            self.direction = 1 if dx > 0 else -1

    def _apply_state(self, state: str, bubble: str = ""):
        self.state       = state
        self.state_timer = 0.0
        self.anim_frame  = 0
        self.anim_timer  = 0.0
        self.walk_phase  = 0.0

        self.anim = self.sheet.get_animation(state)

        durations = {
            "idle":    random.uniform(1.5, 3.5),
            "work":    random.uniform(5.0, 10.0),
            "wait":    4.0,
            "blocked": 5.0,
            "walk":    999,
        }
        self.state_duration = durations.get(state, 3.0)

        auto_bubble = {"work": "...", "wait": "?", "blocked": "!"}
        self.bubble_text  = bubble or auto_bubble.get(state, "")
        self.bubble_timer = self.state_duration if self.bubble_text else 0.0

    # ── update ─────────────────────────────────────────────────────────────

    def update(self, dt: float):
        self.state_timer += dt
        self.bob_time    += dt * 2.4

        if self.bubble_timer > 0:
            self.bubble_timer -= dt

        if self.state == "idle":
            if self.state_timer >= self.state_duration:
                self._pick_target()

        elif self.state == "walk":
            self._tick_walk(dt)
            self.walk_phase += dt * self._walk_fps
            self._advance_walk_anim(dt)

        elif self.state in ("work", "wait", "blocked"):
            if self.state_timer >= self.state_duration:
                self.set_state("idle")

        if self.state != "walk":
            self._advance_static_anim(dt)

    def _tick_walk(self, dt: float):
        dx = self.tx - self.x
        dy = self.ty - self.y
        dist = math.hypot(dx, dy)

        if dist < 4:
            self.x, self.y = self.tx, self.ty
            arrive_state  = self._on_arrive
            arrive_bubble = self._on_arrive_bubble
            self._on_arrive        = "idle"
            self._on_arrive_bubble = ""
            self._apply_state(arrive_state, arrive_bubble)
            return

        step = min(self.SPEED * dt, dist)
        self.x += dx / dist * step
        self.y += dy / dist * step

        if abs(dx) > 4:
            self.direction = 1 if dx > 0 else -1

    def _advance_walk_anim(self, dt: float):
        frames = (self._walk_frames_r if self.direction == 1
                  else self._walk_frames_l)
        if not frames:
            return
        self.anim_timer += dt
        if self.anim_timer >= self._walk_fd:
            self.anim_timer = 0.0
            self.anim_frame = (self.anim_frame + 1) % len(frames)

    def _advance_static_anim(self, dt: float):
        a = self.anim
        if not a:
            return
        frames = a.get("frames", [])
        fd     = a.get("frame_duration", 9999)
        if not frames:
            return
        self.anim_timer += dt
        if self.anim_timer >= fd:
            self.anim_timer = 0.0
            self.anim_frame = (self.anim_frame + 1) % len(frames)

    def _pick_target(self):
        """ゾーン内をランダム徘徊（自分のゾーンの範囲内に留まる）。"""
        zone = self.current_zone

        if zone == "work":
            # 35%でデスクに戻って作業
            if self.assigned_desk is not None and random.random() < 0.35:
                self.tx, self.ty       = self.assigned_desk
                self._on_arrive        = "work"
                self._on_arrive_bubble = ""
            else:
                bx0, by0, bx1, by1 = self.room.get_walkable_bounds("work")
                self.tx = random.uniform(bx0, bx1)
                self.ty = random.uniform(by0, by1)
                self._on_arrive        = "idle"
                self._on_arrive_bubble = ""
        else:
            # meeting / break ゾーン内を徘徊
            bx0, by0, bx1, by1 = self.room.get_walkable_bounds(zone)
            self.tx = random.uniform(bx0, bx1)
            self.ty = random.uniform(by0, by1)
            self._on_arrive        = "idle"
            self._on_arrive_bubble = ""

        self._begin_walk()

    # ── draw ───────────────────────────────────────────────────────────────

    def draw(self, screen: pygame.Surface):
        if self.state == "walk":
            frames = (self._walk_frames_r if self.direction == 1
                      else self._walk_frames_l)
        else:
            a      = self.anim
            frames = a.get("frames", []) if a else []

        if not frames:
            return

        idx  = min(self.anim_frame, len(frames) - 1)
        surf = frames[idx]
        sw, sh = surf.get_size()

        if self.state == "walk":
            t     = self.walk_phase * math.pi
            bob   = -abs(math.sin(t)) * 5.0
            norm  = abs(bob) / 5.0
            sx    = 1.0 + (1.0 - norm) * 0.04
            sy    = 1.0 - (1.0 - norm) * 0.06
        else:
            bob = math.sin(self.bob_time) * 2.0
            sx, sy = 1.0, 1.0

        shw, shh = self._shadow.get_size()
        screen.blit(self._shadow,
                    (int(self.x - shw // 2), int(self.y - shh // 2)))

        if self.state == "walk" and (abs(sx - 1.0) > 0.001 or abs(sy - 1.0) > 0.001):
            new_w = max(1, int(sw * sx))
            new_h = max(1, int(sh * sy))
            draw_surf = pygame.transform.scale(surf, (new_w, new_h))
            dx = int(self.x - new_w // 2)
            dy = int(self.y - new_h + bob)
        else:
            draw_surf = surf
            dx = int(self.x - sw // 2)
            dy = int(self.y - sh + bob)

        if self.state == "blocked" and int(self.state_timer * 5) % 2 == 0:
            tinted = draw_surf.copy()
            tinted.fill((255, 60, 60, 70), special_flags=pygame.BLEND_RGBA_ADD)
            draw_surf = tinted

        screen.blit(draw_surf, (dx, dy))

        name_s = self._font.render(self.name, True, (45, 45, 45))
        screen.blit(name_s, (int(self.x - name_s.get_width() // 2), dy - 15))

        dot_col = self.DOT_COLORS.get(self.state, (150, 150, 150))
        dot_x   = int(self.x + sw // 2 - 7)
        dot_y   = dy + 6
        pygame.draw.circle(screen, dot_col,   (dot_x, dot_y), 5)
        pygame.draw.circle(screen, (255, 255, 255), (dot_x, dot_y), 5, 1)

        if self.bubble_text and self.bubble_timer > 0:
            self._draw_bubble(screen, int(self.x), dy)

    def _draw_bubble(self, screen: pygame.Surface, cx: int, top_y: int):
        txt = self._bubble_font.render(self.bubble_text, True, (30, 30, 30))
        pad = 7
        bw  = txt.get_width()  + pad * 2
        bh  = txt.get_height() + pad * 2
        bx  = cx - bw // 2
        by  = top_y - bh - 10

        pygame.draw.rect(screen, (255, 255, 255), (bx, by, bw, bh), border_radius=6)
        pygame.draw.rect(screen, (180, 180, 180), (bx, by, bw, bh), 1, border_radius=6)
        pygame.draw.polygon(screen, (255, 255, 255),
                            [(cx - 5, by + bh), (cx + 5, by + bh), (cx, by + bh + 7)])
        pygame.draw.lines(screen, (180, 180, 180), False,
                          [(cx - 5, by + bh), (cx, by + bh + 7), (cx + 5, by + bh)], 1)
        screen.blit(txt, (bx + pad, by + pad))

    @staticmethod
    def _make_shadow(width: int, height: int) -> pygame.Surface:
        s = pygame.Surface((width, height), pygame.SRCALPHA)
        cx, cy = width // 2, height // 2
        for r in range(min(cx, cy), 0, -1):
            alpha = int(55 * (1 - r / min(cx, cy)))
            rx = int(cx * r / min(cx, cy))
            ry = int(cy * r / min(cx, cy))
            pygame.draw.ellipse(s, (0, 0, 0, alpha),
                                (cx - rx, cy - ry, rx * 2, ry * 2))
        return s
