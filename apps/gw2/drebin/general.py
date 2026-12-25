import json
from .util import *

img_trading_post_header = read_img("general/trading-post-header.png")

def open_inventory():
    type_text("]")

def collect_items(**kwargs):
    pos = kwargs.get('hint', {}).get('header')
    if pos is None:
        pos = find_subimage(read_img("general/trading-post-header.png"))
    if pos is None: return
    x, y = pos
    # collect items & gold
    move_mouse(x + 7, y + 48)
    sleep(0.1)
    left_click()

def buy_item(type, **kwargs):
    quantity = kwargs.pop("quantity", 1)
    pos = kwargs.get('hint', {}).get('header')
    if pos is None:
        pos = find_subimage(read_img("general/trading-post-header.png"))
    if pos is None: return
    x, y = pos

    if quantity > 1:
        move_mouse(x + 16, y + 16)
        sleep(0.2)
        left_click()
        sleep(0.2)
        left_click()
        sleep(1)
        type_text(str(quantity))
        sleep(0.2)

    if type == "buy":
        # click on top left listing
        move_mouse(x + 12, y + 35)
        start_time = time.time()
        px = 0
        # wait up to 10 seconds
        timeout_reached = lambda: (time.time() - start_time) >= 10
        while px < 100:
            if timeout_reached(): 
                raise RuntimeError("failed to load item listing")
            # shake mouse
            move_mouse_rel(0.1, 0)
            move_mouse_rel(-0.1, 0)
            update()
            # average the pixel RGB values
            px = np.sum(get_image_pixel(get_screenshot(), x + 11, y + 35), dtype=np.float64) / 3
            sleep(0.2)
        left_click()

        # increase price by a copper
        move_mouse(x + 23, y + 19)
        sleep(0.2)
        left_click()
        sleep(0.2)
        key_up()
        sleep(0.1)
    elif type == "sell":
        pass
    else:
        return False

    # confirm button
    move_mouse(x + 17, y + 25.5)
    left_click()
    sleep(1)
    # close dialog, also put mouse on the cancel trade button
    move_mouse(x + 36.5, y + 16.3)
    sleep(0.5)
    left_click()
