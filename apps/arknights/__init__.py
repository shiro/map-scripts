"""Arknights (Proton; the class is a generic "steam_proton"): mouse extra key 2 and the l key click
once while the screen is moving, and double click while it is static. A newer press cancels whatever an
earlier one still has queued. The touchscreen works as a mouse (touch.py)."""

import time

from lib.keys import edge
from lib.kit.tasks import seconds_to_millis, sleep

MATCH = {"title": "Arknights"}
WATCH = 200  # ms the screen has to stay unchanged to count as static
POLL = 10  # ms between frame reads
GAP = 100  # ms between the two clicks of a double click


def setup(app):
    import numpy as np

    from lib.kit.screen import X11Window

    from . import touch

    touch.setup(app)

    def screen_moving(duration):
        """Whether any frame differs from the first one within `duration` ms; None if it can't be read."""
        with X11Window(MATCH["title"]) as window:
            if not window.find():
                return None

            def frame():
                return window.grab(0, 0, window.width, window.height)

            end = seconds_to_millis(time.monotonic()) + duration
            first = frame()
            while first is not None:
                left = end - seconds_to_millis(time.monotonic())
                sleep(min(POLL, left) / 1000)
                img = frame()
                if img is None:
                    break
                if not np.array_equal(first, img):
                    return True
                if left <= POLL:
                    return False
            return None

    pending = None

    def click():
        # unreadable screen: a single click is the safer guess
        count = 2 if screen_moving(WATCH) is False else 1
        app.io.click("left", count=count, interval=GAP / 1000)

    def press():
        nonlocal pending
        if pending is not None:
            pending.cancel()
        pending = app.task(click)

    def smart_click():
        """Callback: one press() per key down."""
        return edge(press)

    app.mouse.map("%mouse2", smart_click())
    app.kbd.map("l", smart_click())
