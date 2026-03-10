import os
import json
import numpy as np
import pygame
from PIL import Image


class SpriteSheet:
    def __init__(self, sprite_dir: str):
        self.sprite_dir = sprite_dir
        with open(os.path.join(sprite_dir, "config.json")) as f:
            cfg = json.load(f)

        self.cell_w      = cfg["cell_w"]
        self.cell_h      = cfg["cell_h"]
        self.cols        = cfg["cols"]
        self.rows        = cfg["rows"]
        self.scale       = cfg.get("scale", 0.44)
        self.bg_tol      = cfg.get("bg_tolerance", 28)
        self._anim_cfgs  = cfg["animations"]

        self._frames: dict[tuple, pygame.Surface] = {}
        self._load_all()
        self.animations = self._build_animations()

    # ── loading ────────────────────────────────────────────────────────────

    def _load_all(self):
        sheet_path = os.path.join(self.sprite_dir, "sheet.png")
        pil = Image.open(sheet_path).convert("RGB")

        sw = int(self.cell_w * self.scale)
        sh = int(self.cell_h * self.scale)

        for row in range(self.rows):
            for col in range(self.cols):
                x = col * self.cell_w
                y = row * self.cell_h
                cell = pil.crop((x, y, x + self.cell_w, y + self.cell_h))
                cell = self._remove_bg(cell)
                cell = cell.resize((sw, sh), Image.LANCZOS)
                self._frames[(row, col)] = self._to_surface(cell)

    def _remove_bg(self, img: Image.Image) -> Image.Image:
        """Corner-sample background → transparent."""
        rgba = img.convert("RGBA")
        data = np.array(rgba, dtype=np.int32)

        # Average of 4 corners (avoid pure-edge artefacts by using 4px inset)
        corners = [
            data[4,  4,  :3],
            data[4,  -5, :3],
            data[-5, 4,  :3],
            data[-5, -5, :3],
        ]
        bg = np.mean(corners, axis=0)

        rgb  = data[:, :, :3]
        dist = np.sqrt(np.sum((rgb - bg) ** 2, axis=2))
        mask = dist < self.bg_tol
        data[mask, 3] = 0

        return Image.fromarray(data.astype(np.uint8))

    @staticmethod
    def _to_surface(img: Image.Image) -> pygame.Surface:
        raw  = img.tobytes()
        surf = pygame.image.fromstring(raw, img.size, "RGBA")
        return surf.convert_alpha()

    # ── animation ──────────────────────────────────────────────────────────

    def _build_animations(self) -> dict:
        anims = {}
        for name, cfg in self._anim_cfgs.items():
            frames = []
            for row, col in cfg["frames"]:
                s = self._frames.get((row, col))
                if s:
                    frames.append(s)
            fps = cfg.get("fps", 6)
            anims[name] = {
                "frames":         frames,
                "fps":            fps,
                "loop":           cfg.get("loop", True),
                "frame_duration": 1.0 / fps if fps > 0 else 9999,
            }
        return anims

    def get_animation(self, name: str) -> dict:
        return self.animations.get(name) or self.animations.get("idle") or {}

    @property
    def sprite_size(self) -> tuple[int, int]:
        return int(self.cell_w * self.scale), int(self.cell_h * self.scale)
