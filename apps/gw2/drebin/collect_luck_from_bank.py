from .util import *
from .general import *
from typing import *
from .common import *

img_exotic_luck = read_img("exotic-essence-of-luck.png")

def search_bank_for_luck(**kwargs):
    pos = cast(Pos, kwargs.get("header_pos"))
    move_mouse(*offset(pos, (700, 72)))
    left_click()
    ctrl_down()
    type_text("a")
    ctrl_up()
    key_backspace()
    sleep(0.3)
    type_text("Exotic Essence of Luck")
    sleep(0.3)


def get_luck_from_bank(**kwargs):
    pos = cast(Pos, kwargs.get("header_pos"))
    a, b = get_bank_slice(pos)
    update()
    slice = slice_img(get_screenshot(), a, b)
    pos = find_subimage(img_exotic_luck, slice=slice)
    if pos == None: raise RuntimeError()
    pos = offset(pos, a)
    move_mouse(*pos)
    sleep(0.3)
    double_click()

def collect_luck_from_bank():
    pos = get_crafting_header()
    open_bank(header_pos=pos)
    search_bank_for_luck(header_pos=pos)

    while True:
        try:
            move_mouse(0, 0)
            sleep(0.5)
            get_luck_from_bank(header_pos=pos)
        except Exception as e:
            log.debug("no more luck in bank: %s", e)
            break
