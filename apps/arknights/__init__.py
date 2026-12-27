"""Arknights (Proton; the class is a generic "steam_proton"): mouse extra key 2 and the l key click
once while the screen is moving, and double click while it is static."""

import time

from lib.keys import edge
from lib.kit.tasks import sleep_ms

MATCH = {"title": "Arknights"}
WATCH = 200  # ms the screen has to stay unchanged to count as static
POLL = 10  # ms between frame reads


def setup(app):
    import numpy as np

    from lib.kit.screen import X11Window

    def screen_moving():
        """Whether any frame differs from the first one within WATCH; None if it can't be read."""
        with X11Window(MATCH["title"]) as window:
            if not window.find():
                return None

            def frame():
                return window.grab(0, 0, window.width, window.height)

            end = time.monotonic() * 1000 + WATCH
            first = frame()
            while first is not None:
                left = end - time.monotonic() * 1000
                sleep_ms(min(POLL, left))
                img = frame()
                if img is None:
                    break
                if not np.array_equal(first, img):
                    return True
                if left <= POLL:
                    return False
            return None

    def click():
        # unreadable screen: a single click is the safer guess
        count = 2 if screen_moving() is False else 1
        app.io.click("left", count=count, interval=0.05)

    def smart_click():
        """Callback: one click() per press."""
        return edge(lambda: app.task(click))

    app.mouse.map("%mouse2", smart_click())
    app.kbd.map("l", smart_click())
