"""Petit Planet: mouse side buttons pick tools, the wheel click toggles auto collect."""

from lib.keys import edge
from lib.kit.notify import notify

MATCH = {"title": "PetitPlanet"}

# mouse side button -> (tool, number of uses after equipping)
TOOL_BINDINGS = {
    "%mouse2": ("mattock", 0),
    "%mouse3": ("fishing_rod", 0),
    "%mouse4": ("net", 0),
    "%mouse5": ("shovel", 0),
    "%mouse6": ("shellfish_tongs", 0),
    "%mouse7": ("mattock", 3),
    "%mouse8": ("mattock", 5),
}
STASH = "%mouse1"  # taps r

HOLD = (10, 100)  # human-like key/button hold, ms
# keys that would make the game see e.g. shift+tab while opening the tool wheel
MODIFIERS_UP = "{left_shift up}{right_shift up}{left_ctrl up}{right_ctrl up}"


def setup(app):
    from .auto_collect import AutoCollect
    from .tools import select_tool

    io = app.io
    auto_collect = AutoCollect(
        lambda: io.tap("f", hold=HOLD),
        lambda msg: notify(msg, title="Petit Planet", ms=2000),
    )
    app.defer(auto_collect.stop)

    def on_press(fn, *args, **kwargs):
        """Mouse callback: fn(...) once per press; repeats and the release are swallowed."""

        def run():
            fn(*args, **kwargs)

        return edge(run)

    def click(value):
        io.send(MODIFIERS_UP)
        name = value.strip("{}")
        if name.startswith("btn_"):
            io.click(name, hold=HOLD)
        else:
            io.tap(name, hold=HOLD)

    def use_tool(tool, uses):
        if not uses:
            return select_tool(tool, uses, click, io.move)
        # keep auto collect from pressing f in between repeated uses
        with auto_collect.paused():
            select_tool(tool, uses, click, io.move)

    for key, (tool, uses) in TOOL_BINDINGS.items():
        app.mouse.map(key, on_press(app.task, use_tool, tool, uses))
    app.mouse.map(STASH, on_press(app.task, io.tap, "r", hold=HOLD))
    app.mouse.map("btn_middle", on_press(auto_collect.toggle))
