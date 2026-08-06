import os
import sys
import ctypes

# HiDPI対応（Windowsの拡大率に関わらず実ピクセルで描画）
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    try:
        ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass

# ウィンドウを画面右上に配置（エージェント監視用オーバーレイ）
os.environ.setdefault("SDL_VIDEO_WINDOW_POS", "80,40")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pygame
from engine.app import App


def set_always_on_top(hwnd: int, on_top: bool):
    HWND_TOPMOST    = -1
    HWND_NOTOPMOST  = -2
    SWP_NOSIZE      = 0x0001
    SWP_NOMOVE      = 0x0002
    flag = HWND_TOPMOST if on_top else HWND_NOTOPMOST
    ctypes.windll.user32.SetWindowPos(hwnd, flag, 0, 0, 0, 0,
                                      SWP_NOSIZE | SWP_NOMOVE)


if __name__ == "__main__":
    app = App("config.json")

    # 起動直後に常時最前面を設定
    try:
        hwnd = pygame.display.get_wm_info()["window"]
        set_always_on_top(hwnd, True)
        app.set_topmost_hook(hwnd, set_always_on_top)
    except Exception:
        pass

    app.run()
