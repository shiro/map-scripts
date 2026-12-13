import map2
import json
import math
import subprocess
import threading
import time

# Tool wheel: pressing tab opens a radial menu and centers the cursor on screen.
# Tools sit evenly spaced on a circle, listed clockwise starting from the top.
# Selecting = tab, wait for the menu, move the cursor from the center toward the
# tool's angle by WHEEL_RADIUS (fraction of screen height), wait, left click.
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


def hyprctl_json(*args):
    return json.loads(subprocess.check_output(["hyprctl", *args, "-j"]))


def active_monitor_size():
    """Logical size of the monitor the active (game) window is on."""
    monitor_id = hyprctl_json("activewindow")["monitor"]
    monitor = next(m for m in hyprctl_json("monitors") if m["id"] == monitor_id)
    w = monitor["width"] / monitor["scale"]
    h = monitor["height"] / monitor["scale"]
    # odd transforms are rotated 90/270 degrees
    if monitor["transform"] % 2 == 1:
        w, h = h, w
    return w, h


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

        def select_tool(tool):
            _, h = active_monitor_size()
            x, y = tool_offset(tool, h)
            mapper_mouse.send("{tab}")
            time.sleep(MENU_OPEN_DELAY)
            mapper_mouse.send("{relative X " + str(x) + "}")
            mapper_mouse.send("{relative Y " + str(y) + "}")
            time.sleep(CLICK_DELAY)
            mapper_mouse.send("{btn_left}")

        def bind(key, tool):
            mapper_mouse.map(
                key + " down",
                lambda *args: threading.Thread(target=select_tool, args=(tool,)).start(),
            )
            mapper_mouse.nop(key + " repeat")
            mapper_mouse.nop(key + " up")

        bind("keypad_1", "hand")
        bind("keypad_2", "mattock")
        bind("keypad_3", "fishing_rod")
        bind("keypad_4", "net")
        bind("keypad_5", "shovel")
        bind("keypad_6", "shellfish_tongs")
        bind("keypad_7", "watering_bucket")

        self.chain_mouse[-1].insert_after(mapper_mouse)

    def cleanup(self):
        pass
