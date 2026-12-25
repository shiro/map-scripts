from .util import *
from typing import *

img_blue = read_img("blue_unidentified_gear.png")
img_green = read_img("green_unidentified_gear.png")
img_yellow = read_img("yellow_unidentified_gear.png")
img_crafting_header = read_img("general/crafting_header.png")
img_inventory_header = read_img("general/inventory_header.png")
img_salvage_popup_accept_button = read_img("general/salvage-popup-accept-button.png")
img_trading_post_header = read_img("general/trading-post-header.png")


def get_bank_slice(pos):
    w = get_screenshot().shape[1]
    a = offset(pos, (480, 130))
    b = offset(pos, (w, 1100))
    return a, b


def get_inventory_slice(pos: Pos):
    return (offset(pos, (70, 130)), offset(pos, (480, 1100)))


def get_crafting_header(**kwargs):
    pos = cast(Pos | None, kwargs.get("header_pos"))
    if pos == None:
        pos = find_subimage(img_crafting_header)
    if pos == None:
        raise RuntimeError()
    return pos


def get_inventory_header(**kwargs):
    pos = cast(Pos | None, kwargs.get("header_pos"))
    if pos == None:
        pos = find_subimage(img_inventory_header)
    if pos == None:
        raise RuntimeError()
    return pos


def get_trading_post_header(**kwargs):
    pos = cast(Pos | None, kwargs.get("header_pos"))
    if pos == None:
        update()
        h, w = get_screenshot().shape[:2]
        pos = find_subimage(
            img_trading_post_header,
            slice=slice_img(get_screenshot(), (0, 0), (w - 200, h - 500)),
        )
    if pos == None:
        raise RuntimeError()
    return pos


def open_bank(**kwargs):
    pos = cast(Pos, kwargs.get("header_pos"))
    move_mouse(*offset(pos, (10, 260)))
    left_click()
    sleep(0.5)


def open_crafting(**kwargs):
    pos = cast(Pos, kwargs.get("header_pos"))
    move_mouse(*offset(pos, (10, 200)))
    left_click()
    sleep(0.5)
