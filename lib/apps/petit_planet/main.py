import subprocess
import threading

import map2

from .auto_collect import AutoCollect
from .tools import select_tool

# mouse keypad key -> (tool, uses with shift, uses with ctrl)
TOOL_BINDINGS = {
    "keypad_1": ("hand", 0, 0),
    "keypad_2": ("mattock", 3, 5),
    "keypad_3": ("fishing_rod", 0, 0),
    "keypad_4": ("net", 0, 0),
    "keypad_5": ("shovel", 0, 0),
    "keypad_6": ("shellfish_tongs", 0, 0),
    "keypad_7": ("watering_bucket", 0, 0),
}
AUTO_COLLECT_KEY = "keypad_6"  # with shift


def notify(msg):
    subprocess.Popen(["notify-send", "-t", "2000", "Petit Planet", msg])


class app(object):
    name = "petit_planet"

    def focus(window_info):
        return window_info.get("title") == "PetitPlanet"

    def __init__(self, **kwargs):
        kbd = map2.Mapper()
        mouse = map2.Mapper()

        # the mouse chain can't see keyboard modifiers, so track them here
        held = set()

        def track_modifiers(key, state):
            for mod in ("shift", "ctrl"):
                if key.endswith(mod):
                    held.add(mod) if state != "up" else held.discard(mod)
            return True

        kbd.map_fallback(track_modifiers)

        def click(value):
            # release modifiers so the game never gets shift+tab etc.
            kbd.send("{leftshift up}{rightshift up}{leftctrl up}{rightctrl up}")
            mouse.send(value)

        def move(x, y):
            mouse.send("{relative X " + str(x) + "}")
            mouse.send("{relative Y " + str(y) + "}")

        self.auto_collect = AutoCollect(lambda: kbd.send("{f}"), notify)

        def use_tool(tool, uses):
            if not uses:
                return select_tool(tool, uses, click, move)
            # no auto collect presses while repeating uses
            with self.auto_collect.paused():
                select_tool(tool, uses, click, move)

        def on_key(key, tool, shift_uses, ctrl_uses):
            def fn(*args):
                if key == AUTO_COLLECT_KEY and "shift" in held:
                    return self.auto_collect.toggle()
                uses = shift_uses if "shift" in held else ctrl_uses if "ctrl" in held else 0
                threading.Thread(target=use_tool, args=(tool, uses)).start()

            return fn

        for key, binding in TOOL_BINDINGS.items():
            mouse.map(key + " down", on_key(key, *binding))
            mouse.nop(key + " repeat")
            mouse.nop(key + " up")

        kwargs["kbd_chain"][-1].insert_after(kbd)
        kwargs["mouse_chain"][-1].insert_after(mouse)

    def cleanup(self):
        # also called when the game loses focus
        self.auto_collect.stop()
