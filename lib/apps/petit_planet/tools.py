"""Tool wheel: tab opens a radial menu with the cursor centered; tools sit evenly
on a circle, clockwise from the top. The equipped tool shows in a HUD circle at
the bottom right; when it already matches, the wheel is skipped."""

import json
import math
import random
import subprocess
import time

from .vision import Template
from .x11 import GameWindow

TOOLS = [
    "fishing_rod",
    "net",
    "shellfish_tongs",
    "mattock",
    "shovel",
    "watering_bucket",
    "paint_roller",
    "nothing",
    "hand",
]
WHEEL_RADIUS = 0.25  # fraction of screen height
MENU_OPEN_DELAY = 0.1
CLICK_DELAY = 0.1
EQUIP_DELAY = 0.5
USE_DELAY = (1.0, 1.1)

ICONS = {"mattock": Template("mattock.png")}
HUD_REGION = (0.8, 0.55, 1.0, 1.0)  # x0, y0, x1, y1 window fractions


def screen_height():
    """Logical height of the active monitor, the unit of relative mouse moves."""
    hyprctl = lambda *a: json.loads(subprocess.check_output(["hyprctl", *a, "-j"]))
    monitor_id = hyprctl("activewindow")["monitor"]
    m = next(m for m in hyprctl("monitors") if m["id"] == monitor_id)
    # odd transforms are rotated 90/270 degrees
    return (m["width"] if m["transform"] % 2 else m["height"]) / m["scale"]


def is_equipped(tool):
    icon = ICONS.get(tool)
    if icon is None:
        return False
    with GameWindow() as window:
        img, _ = window.grab_region(HUD_REGION)
        return img is not None and icon.find(icon.prepare(img, window.height)) is not None


def wheel_offset(tool):
    angle = 2 * math.pi * TOOLS.index(tool) / len(TOOLS)
    r = WHEEL_RADIUS * screen_height()
    return int(r * math.sin(angle)), int(-r * math.cos(angle))


def select_tool(tool, uses, click, move):
    """Equip tool if needed, then click `uses` times."""
    if not is_equipped(tool):
        x, y = wheel_offset(tool)
        click("{tab}")
        time.sleep(MENU_OPEN_DELAY)
        move(x, y)
        time.sleep(CLICK_DELAY)
        click("{btn_left}")
        time.sleep(EQUIP_DELAY)
    for i in range(uses):
        if i:
            time.sleep(random.uniform(*USE_DELAY))
        click("{btn_left}")
