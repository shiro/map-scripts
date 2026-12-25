from .util import *
from .general import *
from typing import *
from .common import *
import math

img_frame_green = read_img("frame_green.png")
img_frame_blank = read_img("frame_blank.png")

img_exotic_luck = read_img("exotic-essence-of-luck.png")

def is_in_slice(pos, slice_pos):
    return slice_pos[0][0] <= pos[0] <= slice_pos[1][0] and slice_pos[0][1] <= pos[1] <= slice_pos[1][1]

def find_frame(slice):
    pos = find_subimage(img_frame_blank, slice=slice, min_conf=0.89)
    if pos != None: return pos
    pos = find_subimage(img_frame_green, slice=slice, min_conf=0.89)
    if pos != None: return pos
    return None

def search_bank(query, **kwargs):
    pos = cast(Pos, kwargs.get("header_pos"))
    move_mouse(*offset(pos, (700, 90)))
    left_click()
    sleep(0.3)
    select_all_input()
    key_backspace()
    sleep(0.2)
    type_text(query)
    sleep(0.2)

def search_inventory(query, **kwargs):
    pos = cast(Pos, kwargs.get("header_pos"))
    move_mouse(*offset(pos, (250, 90)))
    left_click()
    sleep(0.3)
    select_all_input()
    key_backspace()
    sleep(0.2)
    type_text(query)
    sleep(0.2)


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

def move_bank():
    mouse_pos = get_mouse_pos()
    header_pos = get_crafting_header()

    move_mouse(0, 0)
    sleep(0.5)
    update()
    frame_size = math.ceil((84 / 2) * 0.85)
    tmp_img_pos = ((mouse_pos[0] - frame_size, mouse_pos[1] - frame_size), (mouse_pos[0] + frame_size, mouse_pos[1] + frame_size))
    item_img = slice_img(get_screenshot(), *tmp_img_pos)

    move_mouse(*mouse_pos)
    shift_down()
    left_click()
    shift_up()
    ctrl_down()
    type_text("a")
    sleep(0.1)
    type_text("x")
    sleep(0.1)
    ctrl_up()

    bank_slice = get_bank_slice(header_pos)
    inventory_slice = get_inventory_slice(header_pos)
    
    text = get_clipboard().strip("[]").lstrip("0123456789 ")
    slice_rect = None

    scroll_up(200)

    scroll_detla = None
    scroll_steps = None

    if is_in_slice(mouse_pos, bank_slice):
        search_bank(text, header_pos=header_pos)
        slice_rect = bank_slice
        scroll_detla = 2
        scroll_steps = 2
    elif inventory_slice[0][0] <= mouse_pos[0] <= inventory_slice[1][0] and inventory_slice[0][1] <= mouse_pos[1] <= inventory_slice[1][1]:
        search_inventory(text, header_pos=header_pos)
        slice_rect = inventory_slice
        scroll_detla = 3
        scroll_steps = 2
    else:
        raise RuntimeError('Mouse position is not within bank or inventory slice')

    for _ in range(scroll_steps):
        while True:
            move_mouse(0, 0)
            sleep(0.4)
            update()
            slice=slice_img(get_screenshot(), *slice_rect)

            positions = find_all_subimages(item_img, slice=slice)
            if not positions: break

            sort_pos_top_to_bottom_left_to_right(positions)
            for pos in reversed(positions):
                pos = offset(pos, slice_rect[0])
                move_mouse(*pos)
                sleep(0.3)
                double_click()
                sleep(0.2)
        move_mouse(*mouse_pos)
        sleep(0.2)
        scroll_down(scroll_detla)
        sleep(0.3)
    
    move_mouse(*mouse_pos)
    scroll_up(200)
