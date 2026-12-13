"""Auto collect: while on, press f shortly after the "Pick Up" bubble appears."""

import contextlib
import random
import threading
import time

from .vision import MATCH_SCALE, Template
from .x11 import GameWindow

PICKUP = Template("pick_up.png", gray=True)
SEARCH_REGION = (0.5, 0.35, 1.0, 0.85)  # x0, y0, x1, y1 window fractions
ROI_MARGIN = (0.25, 1.0)  # x, y in template sizes
PRESS_DELAY = (0.0, 0.1)
POLL = 0.05
SEARCH_POLL = 0.2  # before the first hit, which scans all UI scales (~50ms)
COOLDOWN = 0.5


class PickupDetector(object):
    """The first hit searches SEARCH_REGION at all UI scales and pins the scale
    and position; later checks capture and match only a small box around it."""

    def __init__(self, window):
        self.window = window
        self.scaled = None  # [(scale, template)] of the first hit
        self.roi = None  # (x, y, w, h) window px

    def visible(self):
        w = self.window
        if self.roi is not None:
            img = w.grab(*self.roi)
            return img is not None and PICKUP.find(PICKUP.prepare(img, w.height), self.scaled) is not None

        img, (ox, oy) = w.grab_region(SEARCH_REGION)
        if img is None:
            return False
        match = PICKUP.find(PICKUP.prepare(img, w.height))
        if match is None:
            return False
        k = w.height / (MATCH_SCALE * 2160)  # match px -> window px
        th, tw = (d * k for d in match.template.shape[:2])
        mx, my = (ROI_MARGIN[0] * tw, ROI_MARGIN[1] * th)
        self.scaled = [(match.scale, match.template)]
        self.roi = (ox + match.x * k - mx, oy + match.y * k - my, tw + 2 * mx, th + 2 * my)
        return True


class AutoCollect(object):
    def __init__(self, press, notify):
        self.press, self.notify = press, notify
        # one Event per run, so a quick off/on never leaves two loops running
        self.running = threading.Event()
        self.pauses = 0  # nested paused() blocks, e.g. overlapping tool actions
        self.lock = threading.Lock()

    @contextlib.contextmanager
    def paused(self):
        """Silently skip collecting for the duration; no-op while off."""
        with self.lock:
            self.pauses += 1
        try:
            yield
        finally:
            with self.lock:
                self.pauses -= 1

    def active(self, running):
        return running.is_set() and not self.pauses

    def toggle(self):
        if self.running.is_set():
            self.stop()
            self.notify("auto collect: off")
        else:
            self.running = threading.Event()
            self.running.set()
            threading.Thread(target=self._loop, args=(self.running,), daemon=True).start()
            self.notify("auto collect: on")

    def stop(self):
        self.running.clear()

    def _loop(self, running):
        try:
            window = GameWindow()
        except Exception as e:
            running.clear()
            self.notify("auto collect failed: {}".format(e))
            return
        with window:
            detector = PickupDetector(window)
            while running.is_set():
                try:
                    if self.active(running) and detector.visible():
                        time.sleep(random.uniform(*PRESS_DELAY))
                        if self.active(running) and detector.visible():
                            self.press()
                            time.sleep(COOLDOWN)
                            continue
                except Exception as e:
                    print("petit_planet auto collect:", e)
                    time.sleep(1)
                time.sleep(POLL if detector.roi else SEARCH_POLL)
