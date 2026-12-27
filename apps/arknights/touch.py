"""Touchscreen as a mouse: the game ignores the clicks and drags of touches, so while it is focused
the screen is grabbed and one finger drives the left button of a virtual mouse."""

import time

import map2

from lib.kit import hypr

from .pointer import Pointer

FILTER = {"name": "WDHT1F01:00 2575:0E00"}  # the stylus is a separate "... Stylus" device
RANGE = 32767  # of both touch screen axes
HOME = 10000  # further than any screen is wide: pins the game's cursor to the top left corner
SETTLE = 0.05  # s the game gets to see the new position before the button goes down
MIN_HOLD = 0.06  # s; shorter presses can fall between two frames


class Touch(object):
    """Turns the events of one finger (multitouch slot 0) into pointer input."""

    def __init__(self, pointer, size):
        self.pointer = pointer
        self.size = size  # (w, h) of the touched monitor, physical px
        self.slot = 0
        self.pos = [0, 0]  # touch device units; the kernel only reports changes
        self.cursor = (0, 0)  # where the game's cursor is, physical px
        self.down = False
        self.pressed_at = 0.0

    def absolute(self, axis, value):
        """map_absolute handler."""
        if axis == "abs_mt_slot":
            self.slot = value
        elif self.slot == 0 and axis in ("abs_mt_position_x", "abs_mt_position_y"):
            self.pos[axis.endswith("y")] = value
            if self.down:
                self.follow()

    def button(self, key, state):
        """btn_touch callback; the kernel reports it after the finger's position."""
        if state == "down":
            self.down = True
            # start from the corner every time: a real mouse may have moved the cursor
            self.pointer.move(-HOME, -HOME)
            self.cursor = (0, 0)
            self.follow()
            time.sleep(SETTLE)
            self.pointer.button(True)
            self.pressed_at = time.monotonic()
        elif state == "up" and self.down:
            self.down = False
            time.sleep(max(0.0, self.pressed_at + MIN_HOLD - time.monotonic()))
            self.pointer.button(False)

    def follow(self):
        target = tuple(round(self.pos[i] / RANGE * (self.size[i] - 1)) for i in (0, 1))
        self.pointer.move(target[0] - self.cursor[0], target[1] - self.cursor[1])
        self.cursor = target


def setup(app):
    """Grab the touchscreen until the app loses focus."""
    monitor = next((m for m in hypr.monitors() if m["name"].startswith("eDP")), None)
    if monitor is None:  # a host without the touch screen
        return

    pointer = Pointer()
    app.defer(pointer.close)  # deferred first, so it closes after the reader
    touch = Touch(pointer, (monitor["width"], monitor["height"]))

    mapper = map2.Mapper(name="arknights touch")
    mapper.map_absolute(touch.absolute)
    mapper.map("btn_touch", touch.button)
    mapper.map_fallback(lambda key, state: None)
    reader = map2.Reader(filter=FILTER, name="arknights touch")
    reader.link_to(mapper)
    app.defer(reader.close)  # releases a held touch and ungrabs
