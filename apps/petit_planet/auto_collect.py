"""Auto collect: while on, press f shortly after a "Pick Up" or "Harvest" bubble appears."""

import contextlib
import logging
import os
import random
import threading

from lib.kit.screen import X11Window
from lib.kit.tasks import Cancelled, Task, sleep
from lib.kit.vision import MATCH_SCALE, Template

log = logging.getLogger("mappings")

ASSETS = os.path.join(os.path.dirname(__file__), "assets")
TITLE = b"PetitPlanet"

# bubble actions to press f on; all gray, so one prepared capture serves every template
TEMPLATES = (
    Template(os.path.join(ASSETS, "pick_up.png"), gray=True),
    Template(os.path.join(ASSETS, "harvest.png"), gray=True),
)
SEARCH_REGION = (0.5, 0.35, 1.0, 0.85)  # x0, y0, x1, y1 window fractions
ROI_MARGIN = (0.25, 1.0)  # x, y in template sizes
PRESS_DELAY = (0.0, 0.09)
POLL = 0.05
SEARCH_POLL = 0.2  # before the first hit, which scans all UI scales of every template (~100ms)
COOLDOWN = 0.5


class PickupDetector(object):
    """The first hit of any template searches SEARCH_REGION at all UI scales and
    pins the scale and position (every action shares the same bubble); later
    checks capture and match only a small box around it."""

    def __init__(self, window):
        self.window = window
        self.scaled = None  # [(template, [(scale, scaled template)])] at the pinned scale
        self.roi = None  # (x, y, w, h) window px

    def visible(self):
        w = self.window
        if self.roi is not None:
            img = w.grab(*self.roi)
            if img is None:
                return False
            img = TEMPLATES[0].prepare(img, w.height)
            return any(t.find(img, scaled) is not None for t, scaled in self.scaled)

        img, (ox, oy) = w.grab_region(SEARCH_REGION)
        if img is None:
            return False
        img = TEMPLATES[0].prepare(img, w.height)
        match = next(filter(None, (t.find(img) for t in TEMPLATES)), None)
        if match is None:
            return False
        k = w.height / (MATCH_SCALE * 2160)  # match px -> window px
        self.scaled = [(t, [s for s in t.scaled if s[0] == match.scale]) for t in TEMPLATES]
        # box fits the largest template, so any action matches inside it
        th, tw = (max(s[0][1].shape[i] for _, s in self.scaled) * k for i in (0, 1))
        mx, my = (ROI_MARGIN[0] * tw, ROI_MARGIN[1] * th)
        self.roi = (ox + match.x * k - mx, oy + match.y * k - my, tw + 2 * mx, th + 2 * my)
        return True


class AutoCollect(object):
    def __init__(self, press, notify):
        self.press, self.notify = press, notify
        # one Event per run, so a quick off/on never leaves two loops running
        self.running = threading.Event()
        self.pauses = 0  # nested paused() blocks, e.g. overlapping tool actions
        self.lock = threading.Lock()
        self.task = None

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
            self.task = Task(self._loop, self.running, name="petit_planet auto collect")
            self.notify("auto collect: on")

    def stop(self):
        self.running.clear()
        if self.task is not None:
            self.task.cancel()  # wakes it from sleep() / the hold of a key press
            self.task = None

    def _loop(self, running):
        try:
            window = X11Window(TITLE)
        except Exception as e:
            running.clear()
            self.notify("auto collect failed: {}".format(e))
            return
        with window:
            detector = PickupDetector(window)
            while running.is_set():
                try:
                    if self.active(running) and detector.visible():
                        sleep(random.uniform(*PRESS_DELAY))
                        if self.active(running) and detector.visible():
                            self.press()
                            sleep(COOLDOWN)
                            continue
                except Cancelled:
                    raise
                except Exception as e:
                    log.error("petit planet auto collect: %s", e)
                    sleep(1)
                sleep(POLL if detector.roi else SEARCH_POLL)
