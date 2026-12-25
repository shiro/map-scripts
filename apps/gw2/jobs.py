"""Background jobs: drebin automation, auto double click, macro replay.

One job runs at a time: starting one stops the running one, its own hotkey again just stops it.
"""

import os

from lib.keys import edge
from lib.kit.tasks import Cancelled, sleep

from . import drebin

MACRO = os.path.expanduser("~/macro1.macro")


class Jobs:
    def __init__(self, app):
        self.app = app
        self.current = None

    def hotkey(self, name, fn, *args):
        """Callback toggling the job `name` (fn(*args)) on key down."""
        return edge(lambda: self.toggle(name, fn, *args))

    def toggle(self, name, fn, *args):
        current = self.current
        if current is not None and current.running:
            current.cancel()
            if current.name == name:
                return
        self.current = self.app.task(self._run, name, fn, args, name=name)

    def _run(self, name, fn, args):
        self.app.notify(f"{name}: start")
        try:
            fn(*args)
        except Cancelled:
            self.app.notify(f"{name}: stopped")
            raise
        except Exception as e:
            self.app.notify(f"{name}: error: {e}")
            raise
        self.app.notify(f"{name}: done")


def drebin_job(name):
    job = getattr(drebin, name)

    def run():
        sleep(1)  # time to let go of the hotkey
        job()

    return run


def double_click(io, interval=1.0):
    while True:
        io.click(count=2)
        sleep(interval)


def play_macro(io, path=MACRO):
    """Replay a macro file: "sleep <s>", "mouse <X|Y> <n>", "key <name> <down|up>" lines."""
    io.release("left_ctrl")  # still held from the hotkey (capslock)
    held = set()
    try:
        with open(path) as file:
            for tokens in map(str.split, file):
                if not tokens:
                    continue
                if tokens[0] == "sleep":
                    sleep(float(tokens[1]))
                elif tokens[0] == "mouse":
                    value = int(tokens[2])
                    if tokens[1].upper() == "X":
                        io.move(dx=value)
                    else:
                        io.move(dy=value)
                elif tokens[0] == "key":
                    key, state = tokens[1], tokens[2]
                    io.send("{%s %s}" % (key, state))
                    (held.add if state == "down" else held.discard)(key)
    finally:
        for key in held:
            io.release(key)
