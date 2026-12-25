"""Tool wheel: tab opens a radial menu with the cursor centered; tools sit evenly
on a circle, clockwise from the top. The equipped tool shows in a HUD circle at
the bottom right; when it already matches, the wheel is skipped."""

import math
import os
import random

from lib.kit import hypr
from lib.kit.screen import X11Window
from lib.kit.tasks import sleep
from lib.kit.vision import Template

ASSETS = os.path.join(os.path.dirname(__file__), "assets")
TITLE = b"PetitPlanet"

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

ICONS = {"mattock": Template(os.path.join(ASSETS, "mattock.png"))}
HUD_REGION = (0.8, 0.55, 1.0, 1.0)  # x0, y0, x1, y1 window fractions


def is_equipped(tool):
    icon = ICONS.get(tool)
    if icon is None:
        return False
    with X11Window(TITLE) as window:
        img, _ = window.grab_region(HUD_REGION)
        return img is not None and icon.find(icon.prepare(img, window.height)) is not None


def wheel_offset(tool):
    angle = 2 * math.pi * TOOLS.index(tool) / len(TOOLS)
    r = WHEEL_RADIUS * hypr.screen_height()
    return int(r * math.sin(angle)), int(-r * math.cos(angle))


def select_tool(tool, uses, click, move):
    """Equip tool if needed, then click `uses` times."""
    if not is_equipped(tool):
        x, y = wheel_offset(tool)
        click("{tab}")
        sleep(MENU_OPEN_DELAY)
        move(x, y)
        sleep(CLICK_DELAY)
        click("{btn_left}")
        sleep(EQUIP_DELAY)
    for i in range(uses):
        if i:
            sleep(random.uniform(*USE_DELAY))
        click("{btn_left}")
