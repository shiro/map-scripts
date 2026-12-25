from .util import *
from .general import *
from typing import *
from .common import *
from . import trading_post

img_dialog_sell_on_tp = read_img("general/dialog_sell_on_tp.png")


def sell_inventory_item():
    mouse_pos = get_mouse_pos()
    right_click()
    sleep(0.1)

    move_mouse(0, 0)
    sleep(0.1)
    update()
    pos = find_subimage(
        img_dialog_sell_on_tp,
        slice=slice_img(get_screenshot(), mouse_pos, offset(mouse_pos, (400, 400))),
    )
    if pos == None:
        raise RuntimeError()
    move_mouse(*offset(pos, mouse_pos))

    left_click()
    trading_post_header_pos = None
    try:
        trading_post_header_pos = get_trading_post_header()
    except:
        sleep(2)
        trading_post_header_pos = get_trading_post_header()
    # move_mouse(*trading_post_header_pos)
    trading_post.sell_current_trading_post(trading_post_header=trading_post_header_pos)
    move_mouse(*mouse_pos)
