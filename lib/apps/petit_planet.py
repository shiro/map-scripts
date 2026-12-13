import map2
import cv2
import json
import math
import numpy as np
import os
import random
import subprocess
import threading
import time

# Tool wheel: pressing tab opens a radial menu and centers the cursor on screen.
# Tools sit evenly spaced on a circle, listed clockwise starting from the top.
# Selecting = tab, wait for the menu, move the cursor from the center toward the
# tool's angle by WHEEL_RADIUS (fraction of screen height), wait, left click.
# Holding shift/ctrl (on the keyboard) while pressing a bound mouse key can also
# use the tool N times afterwards: EQUIP_DELAY after equipping (if it was needed),
# then a random delay in USE_DELAY between uses.
# Equipped check: the equipped tool is shown in a HUD circle near the bottom
# right. Tools with an icon in TOOL_ICONS (cropped from a 4K screenshot at
# default UI scale) are template matched inside HUD_REGION (fractions of the
# monitor); if found, the wheel selection is skipped. Matching runs at 1/4 of 4K
# resolution and tries ICON_SCALES to tolerate different in-game UI scales.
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
WHEEL_RADIUS = 0.25
MENU_OPEN_DELAY = 0.1
CLICK_DELAY = 0.1
USE_DELAY = (1.0, 1.1)
EQUIP_DELAY = 0.5
TOOL_ICONS = {"mattock": "petit_planet_mattock.png"}
HUD_REGION = (0.8, 0.55, 1.0, 1.0)  # x0, y0, x1, y1
ICON_SCALES = np.linspace(0.7, 1.3, 13)
ICON_THRESHOLD = 0.8
MATCH_SCALE = 0.25

ICONS = {
    tool: cv2.resize(
        cv2.imread(os.path.join(os.path.dirname(__file__), path)),
        None, fx=MATCH_SCALE, fy=MATCH_SCALE, interpolation=cv2.INTER_AREA,
    )
    for tool, path in TOOL_ICONS.items()
}


def hyprctl_json(*args):
    return json.loads(subprocess.check_output(["hyprctl", *args, "-j"]))


def active_monitor():
    """(x, y, w, h, scale) of the monitor the active (game) window is on, logical px."""
    monitor_id = hyprctl_json("activewindow")["monitor"]
    m = next(m for m in hyprctl_json("monitors") if m["id"] == monitor_id)
    w, h = m["width"] / m["scale"], m["height"] / m["scale"]
    # odd transforms are rotated 90/270 degrees
    if m["transform"] % 2 == 1:
        w, h = h, w
    return m["x"], m["y"], w, h, m["scale"]


def is_equipped(tool, monitor):
    if tool not in ICONS:
        return False
    x, y, w, h, scale = monitor
    x0, y0, x1, y1 = HUD_REGION
    geometry = "{},{} {}x{}".format(
        int(x + x0 * w), int(y + y0 * h), int((x1 - x0) * w), int((y1 - y0) * h)
    )
    ppm = subprocess.check_output(["grim", "-g", geometry, "-t", "ppm", "-"])
    img = cv2.imdecode(np.frombuffer(ppm, np.uint8), cv2.IMREAD_COLOR)
    # grim captures physical px; normalize to MATCH_SCALE of a 2160px tall screen
    k = MATCH_SCALE * 2160 / (h * scale)
    img = cv2.resize(img, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
    for s in ICON_SCALES:
        icon = cv2.resize(ICONS[tool], None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
        if icon.shape[0] > img.shape[0] or icon.shape[1] > img.shape[1]:
            continue
        result = cv2.matchTemplate(img, icon, cv2.TM_CCOEFF_NORMED)
        if cv2.minMaxLoc(result)[1] >= ICON_THRESHOLD:
            return True
    return False


def tool_offset(tool, screen_h):
    """Relative (x, y) cursor offset from the wheel center to the tool."""
    angle = 2 * math.pi * TOOLS.index(tool) / len(TOOLS)
    r = WHEEL_RADIUS * screen_h
    return int(r * math.sin(angle)), int(-r * math.cos(angle))


class app(object):
    name = "petit_planet"

    def focus(window_info):
        return window_info.get("title") == "PetitPlanet"

    def __init__(self, **kwargs):
        self.chain_kbd = kwargs["kbd_chain"]
        self.chain_mouse = kwargs["mouse_chain"]

        mapper_mouse = map2.Mapper()

        # the mouse chain can't see keyboard modifiers, so track them here
        held = set()
        mapper_kbd = map2.Mapper()

        def track_modifiers(key, state):
            for mod in ["shift", "ctrl"]:
                if key.endswith(mod):
                    held.add(mod) if state != "up" else held.discard(mod)
            return True

        mapper_kbd.map_fallback(track_modifiers)
        self.chain_kbd[-1].insert_after(mapper_kbd)

        # release modifiers before every send, so the game never gets shift+tab etc.
        def send(value):
            mapper_kbd.send("{leftshift up}{rightshift up}{leftctrl up}{rightctrl up}")
            mapper_mouse.send(value)

        def select_tool(tool, uses):
            monitor = active_monitor()
            if not is_equipped(tool, monitor):
                x, y = tool_offset(tool, monitor[3])
                send("{tab}")
                time.sleep(MENU_OPEN_DELAY)
                mapper_mouse.send("{relative X " + str(x) + "}")
                mapper_mouse.send("{relative Y " + str(y) + "}")
                time.sleep(CLICK_DELAY)
                send("{btn_left}")
                time.sleep(EQUIP_DELAY)
            for i in range(uses):
                if i:
                    time.sleep(random.uniform(*USE_DELAY))
                send("{btn_left}")

        def bind(key, tool, shift_uses=0, ctrl_uses=0):
            def fn(*args):
                uses = shift_uses if "shift" in held else ctrl_uses if "ctrl" in held else 0
                threading.Thread(target=select_tool, args=(tool, uses)).start()

            mapper_mouse.map(key + " down", fn)
            mapper_mouse.nop(key + " repeat")
            mapper_mouse.nop(key + " up")

        bind("keypad_1", "hand")
        bind("keypad_2", "mattock", shift_uses=3, ctrl_uses=5)
        bind("keypad_3", "fishing_rod")
        bind("keypad_4", "net")
        bind("keypad_5", "shovel")
        bind("keypad_6", "shellfish_tongs")
        bind("keypad_7", "watering_bucket")

        self.chain_mouse[-1].insert_after(mapper_mouse)

    def cleanup(self):
        pass
