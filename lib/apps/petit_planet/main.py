import subprocess
import threading

import map2

from .auto_collect import AutoCollect
from .input import click
from .tools import select_tool

# mouse keypad key -> (tool, number of uses after equipping)
TOOL_BINDINGS = {
    "keypad_2": ("mattock", 0),
    "keypad_3": ("fishing_rod", 0),
    "keypad_4": ("net", 0),
    "keypad_5": ("shovel", 0),
    "keypad_6": ("shellfish_tongs", 0),
    "keypad_7": ("mattock", 3),
    "keypad_8": ("mattock", 5),
}

# keys that would make the game see e.g. shift+tab while opening the tool wheel
MODIFIERS_UP = "{leftshift up}{rightshift up}{leftctrl up}{rightctrl up}"


def notify(msg):
    subprocess.Popen(["notify-send", "-t", "2000", "Petit Planet", msg])


def map_press(mapper, key, fn):
    """Call fn once per press of key, swallowing repeat and release events."""
    mapper.map(key + " down", lambda *args: fn())
    mapper.nop(key + " repeat")
    mapper.nop(key + " up")


class app(object):
    name = "petit_planet"

    def focus(window_info):
        return window_info.get("title") == "PetitPlanet"

    def __init__(self, **kwargs):
        self.kbd = map2.Mapper()
        self.mouse = map2.Mapper()
        self.auto_collect = AutoCollect(lambda: click(self.kbd, "f"), notify)

        for key, (tool, uses) in TOOL_BINDINGS.items():
            map_press(self.mouse, key, self._tool_action(tool, uses))

        # stash tool
        map_press(
            self.mouse,
            "keypad_1",
            lambda: threading.Thread(target=click, args=(self.kbd, "r")).start(),
        )
        # mouse wheel click toggles auto collect
        map_press(self.mouse, "btn_middle", self.auto_collect.toggle)

        kwargs["kbd_chain"][-1].insert_after(self.kbd)
        kwargs["mouse_chain"][-1].insert_after(self.mouse)

    def cleanup(self):
        # also called when the game loses focus
        self.auto_collect.stop()

    def _click(self, value):
        self.kbd.send(MODIFIERS_UP)
        click(self.mouse, value)

    def _move(self, x, y):
        self.mouse.send("{relative X " + str(x) + "}")
        self.mouse.send("{relative Y " + str(y) + "}")

    def _use_tool(self, tool, uses):
        if not uses:
            return select_tool(tool, uses, self._click, self._move)
        # keep auto collect from pressing f in between repeated uses
        with self.auto_collect.paused():
            select_tool(tool, uses, self._click, self._move)

    def _tool_action(self, tool, uses):
        # run off the input thread, tool selection sleeps
        return lambda: threading.Thread(target=self._use_tool, args=(tool, uses)).start()
