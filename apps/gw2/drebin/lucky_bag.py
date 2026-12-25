from .util import *
from .general import *
from typing import *

img_lucky_bag = read_img("lucky_red_bag.png")


def lucky_bag_loop():
    try:
        while True:
            sleep(1)

            pos = find_subimage(img_lucky_bag)
            if pos == None:
                notify("done")
                return
            
            move_mouse(*pos)
            sleep(0.5)
            right_click()
            sleep(0.5)
            move_mouse_rel(40, 170)
            sleep(0.5)
            left_click()
            sleep(0.5)
            move_mouse(0, 0)
            sleep(11)
    except Exception as e:
        log.error("lucky bag loop aborted: %s", e)
        notify("aborted")
