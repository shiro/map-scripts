"""Primitives for the GW2 automation: input, screenshots, window geometry, template matching.

A thin adapter over `lib.kit`; the other modules star-import this one, so the public names here
(including `sleep`, `np`, `cv2`, `time`) are part of the package's internal API. `sleep` is the
cancellable `lib.kit.tasks.sleep`, so every loop built on it stops when its task is cancelled.
"""

import logging
import math
import os
import pathlib
import time
import json
from typing import *

import cv2
import numpy as np
from numpy import interp, clip

from lib.kit import hypr as _hypr
from lib.kit import io as _io
from lib.kit import screen as _screen
from lib.kit import vision as _vision
from lib.kit.notify import notify as _notify
from lib.kit.proc import sh as _sh
from lib.kit.tasks import check, sleep


log = logging.getLogger("mappings")

type Pos = Tuple[int, int]

ROOT = pathlib.Path(__file__).parent.resolve()
ASSETS = ROOT / "assets"
GAME_TITLE = "Guild Wars 2"
screenshot = None

IDENTITY_HEALTH_CIRCLE_SIZE = 172
HEALTH_CIRCLE_SIZE = 172
UI_SCALE = HEALTH_CIRCLE_SIZE / IDENTITY_HEALTH_CIRCLE_SIZE

# how long a click keeps the button down (ms, random in range)
CLICK_HOLD = (10, 40)


def _input():
    return _io.get()


def notify(message):
    _notify(message, title="drebin")


def get_screenshot():
    return screenshot


# window geometry -------------------------------------------------------------------------------
window_rect = None


def _game_client():
    client = _hypr.find_client(title=GAME_TITLE)
    if not client:
        raise RuntimeError("Guild Wars 2 window not found")
    return client


def get_window_rect():
    if window_rect != None:
        return window_rect
    return _hypr.window_rect(_game_client())


monitor_scale = None
monitor_name = None


def update_monitor_info():
    global monitor_scale
    global monitor_name
    monitor = _hypr.monitor_of(_game_client())
    monitor_scale = monitor.get("scale")
    monitor_name = monitor.get("name")


def get_monitor_scale():
    if monitor_scale == None:
        update_monitor_info()
    return monitor_scale


def get_monitor_name():
    if monitor_name == None:
        update_monitor_info()
    return monitor_name


def screen_space(x, y):
    return int(x * UI_SCALE), int(y * UI_SCALE)


def hyprland_space(x, y):
    scale = (1 / get_monitor_scale()) * UI_SCALE
    window_x, window_y, w, h = get_window_rect()
    x = window_x + clip(x * scale, 0, w)
    y = window_y + clip(y * scale, 0, y)
    return int(x), int(y)


def from_hyprland_space(x, y):
    scale = get_monitor_scale() * (1 / UI_SCALE)
    window_x, window_y, w, h = get_window_rect()
    x = interp(x, [window_x, window_x + w], [0, w]) * scale
    y = interp(y, [window_y, window_y + h], [0, h]) * scale
    return int(x), int(y)


def get_image_pixel(image, x: int, y: int):
    return image[y, x]


def avg_pixel(px: Tuple[int, int, int]):
    return np.sum(px, dtype=np.float64) / 3


# mouse -----------------------------------------------------------------------------------------
def get_mouse_pos():
    return from_hyprland_space(*_hypr.cursor_pos())


def move_mouse(x, y):
    # also nudges the mouse: moving the cursor with hyprland alone doesn't make gw2 pick it up
    _input().move_to(*hyprland_space(x, y))


def move_mouse_rel(dx, dy):
    mouse_pos = get_mouse_pos()
    move_mouse(*offset(mouse_pos, (dx, dy)))


def left_down():
    _input().mouse_down("left")


def left_up():
    _input().mouse_up("left")


def left_click():
    _input().click("left", hold=CLICK_HOLD)


def double_click():
    _input().click("left", hold=CLICK_HOLD, count=2, interval=0.025)


def right_click():
    _input().click("right", hold=CLICK_HOLD)


def scroll_up(delta=1):
    _input().scroll(delta)


def scroll_down(delta=1):
    _input().scroll(-delta)


# keyboard --------------------------------------------------------------------------------------
def _tap(key):
    _input().tap(key)


def key_mouse3():
    _tap("up")


def ctrl_down():
    _input().press("leftctrl")


def ctrl_up():
    _input().release("leftctrl")


def shift_down():
    _input().press("leftshift")


def shift_up():
    _input().release("leftshift")


def key_shift():
    _tap("leftshift")


def key_a():
    _tap("a")


def key_f():
    _tap("f")


def key_i():
    _tap("i")


def key_o():
    _tap("o")


def key_v():
    _tap("v")


def key_8():
    _tap("8")


def key_up():
    _tap("up")


def key_down():
    _tap("down")


def key_esc():
    _tap("esc")


def key_backspace():
    _tap("backspace")


def type_text(text):
    _input().type(text)


def get_clipboard():
    return _sh("wl-paste").stdout.strip()


def select_all_input():
    ctrl_down()
    sleep(0.5)
    type_text("a")
    sleep(0.2)
    ctrl_up()
    sleep(0.5)


def clear_input():
    select_all_input()
    key_backspace()
    sleep(0.5)


def offset(pos: tuple[int, int], offset: tuple[int, int]) -> tuple[int, int]:
    return (pos[0] + offset[0], pos[1] + offset[1])


# screenshots and matching ----------------------------------------------------------------------
def update():
    """Take a fresh screenshot of the game's monitor (BGR, kept for `get_screenshot()`)."""
    global screenshot
    check()
    screenshot = _screen.grab_output(get_monitor_name())


def confidence(img, template, mask=None, threshold=0.0):
    return _vision.confidence(img, template, mask, threshold)


def make_mask(img):
    return _vision.make_mask(img)


def find_subimage(needle_img, mask=None, **kwargs) -> Pos | None:
    if not kwargs.pop("skip_update", False):
        update()
    target_img = kwargs.pop("slice", get_screenshot())

    pos = _vision.find(
        needle_img,
        target_img,
        mask,
        kwargs.pop("min_conf", 0.9),
        kwargs.pop("anchor", "center"),
    )
    if pos is None:
        return None
    x, y = pos

    if kwargs.pop("hover", False) is True:
        move_mouse(x, y)
        sleep(0.2)

    return x, y


def find_all_subimages(needle_img, mask=None, **kwargs) -> List[Pos]:
    if not kwargs.pop("skip_update", False):
        update()
    target_img = kwargs.pop("slice", get_screenshot())
    return _vision.find_all(
        needle_img, target_img, mask, kwargs.pop("min_conf", 0.9), kwargs.pop("anchor", "center")
    )


def sort_pos_top_to_bottom_left_to_right(list: List[Pos]):
    list.sort(key=lambda pos: (pos[1], pos[0]))


def find_subimage_loop(img, **kwargs):
    timeout = kwargs.pop("timeout", 2000)

    pos = None
    start_time = time.time()

    timeout_reached = lambda: (time.time() - start_time) >= timeout / 1000
    while pos is None and not timeout_reached():
        if timeout_reached():
            return None
        pos = find_subimage(img, **kwargs)

    pos = find_subimage(img, **kwargs)
    return pos


def read_img(path):
    """Load an asset (path relative to `assets/`) with its alpha channel."""
    return _vision.load(os.path.join(ASSETS, path))


def slice_img(img, a: Pos, b: Pos):
    return _vision.slice_img(img, a, b)


def write_img(path, img):
    cv2.imwrite(os.path.join(ROOT, path), img)


def diff_images(img1, img2):
    return _vision.diff(img1, img2)
