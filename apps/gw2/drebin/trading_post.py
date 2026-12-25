
import os

from .util import *
from .general import *
from .common import *


def open_trading_post():
    pos = find_subimage(img_trading_post_header)
    if pos == None:
        key_8()
        sleep(0.5)
        pos = find_subimage_loop(img_trading_post_header)
    if pos == None:
        raise RuntimeError()
    move_mouse(*offset(pos, (0, 250)))
    left_click()


def find_item_trading_post(name):
    pos = get_trading_post_header()
    move_mouse(*offset(pos, (250, 240)))
    sleep(0.1)
    left_click()
    sleep(0.1)
    select_all_input()
    type_text(name)


def sell_current_trading_post(**kwargs):
    pos = kwargs.get("hint", {}).get("trading_post_header", get_trading_post_header())

    # click on top left listing (wiggle mouse until highlighted)
    slice_rect = (offset(pos, (880, 740)), offset(pos, (1050, 760)))
    move_mouse(*offset(pos, (1000, 750)))
    tries = 12
    while tries > 0:
        tries -= 1
        sleep(0.5)
        move_mouse_rel(1, 0)
        update()
        slice = slice_img(get_screenshot(), *slice_rect)
        avg_color = np.mean(slice)
        if avg_color > 100:
            break
    if tries == 0:
        raise RuntimeError()

    left_click()

    # decrease price by a copper
    move_mouse(*offset(pos, (880, 400)))
    sleep(0.2)
    left_click()
    sleep(0.2)
    key_down()
    sleep(0.1)
    # confirm button
    move_mouse(*offset(pos, (640, 550)))
    left_click()
    sleep(1)
    # close dialog
    move_mouse(*offset(pos, (1420, 350)))
    sleep(0.5)
    left_click()


def bump_trading_post(**kwargs):
    quantity = kwargs.pop("quantity", 1)
    pos = kwargs.get("hint", {}).get("header", get_trading_post_header())

    # click on top left listing (wiggle mouse until highlighted)
    slice_rect = (offset(pos, (380, 740)), offset(pos, (550, 760)))
    move_mouse(*offset(pos, (500, 750)))
    tries = 12
    while tries > 0:
        tries -= 1
        sleep(0.5)
        move_mouse_rel(1, 0)
        update()
        slice = slice_img(get_screenshot(), *slice_rect)
        avg_color = np.mean(slice)
        if avg_color > 100:
            break
    if tries == 0:
        raise RuntimeError()

    left_click()

    # set quantity
    if quantity > 1:
        move_mouse(*offset(pos, (620, 345)))
        sleep(0.2)
        left_click()
        sleep(0.1)
        select_all_input()
        type_text(str(quantity))
        sleep(0.2)

    # increase price by a copper
    move_mouse(*offset(pos, (880, 400)))
    sleep(0.2)
    left_click()
    sleep(0.2)
    key_up()
    sleep(0.1)
    # confirm button
    move_mouse(*offset(pos, (640, 550)))
    left_click()
    sleep(1)
    # close dialog, also put mouse on the cancel trade button
    move_mouse(*offset(pos, (1420, 350)))
    sleep(0.5)
    left_click()


def relist_bump_trading_post(**kwargs):
    quantity = kwargs.pop("quantity", 1)
    pos = get_trading_post_header()
    # open top item and bump
    move_mouse(*offset(pos, (800, 350)))
    sleep(0.1)
    left_click()
    sleep(1)
    bump_trading_post(hint={"header": pos}, quantity=quantity)
    sleep(1)
    # click the cancel trade button twice
    left_click()
    sleep(1)
    left_click()
    sleep(0.8)
    # collect items & gold
    move_mouse(*offset(pos, (270, 1050)))
    sleep(0.1)
    left_click()


def buy_item(type, **kwargs):
    quantity = kwargs.pop("quantity", 1)
    pos = kwargs.get("hint", {}).get("header")
    if pos is None:
        pos = get_trading_post_header()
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
            px = (
                np.sum(get_image_pixel(get_screenshot(), x + 11, y + 35), dtype=np.float64)
                / 3
            )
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


def _api_key():
    """GW2 API key from $GW2_API_KEY or ~/.config/drebin/api_key (kept out of the repo)."""
    key = os.environ.get("GW2_API_KEY")
    if key:
        return key.strip()
    path = os.path.expanduser("~/.config/drebin/api_key")
    try:
        with open(path) as f:
            return f.read().strip()
    except OSError:
        raise RuntimeError("no GW2 API key: set GW2_API_KEY or write it to " + path)


cache_dir = os.path.expanduser("~/.cache/drebin")
cache_filepath = os.path.join(cache_dir, "trading-post.json")
legacy_cache_filepath = "/home/shiro/trading-post.json"  # read if the new cache doesn't exist yet

ignored_items = [
    "Piece of Unidentified Gear",
    "Large Bone",
    "Large Claw",
    "Large Fang",
    "Large Scale",
    "Intricate Totem",
    "Vial of Potent Blood",
    "Mithril Ore",
]


def write_cache(objects):
    import json

    try:
        os.makedirs(cache_dir, exist_ok=True)
        with open(cache_filepath, "w") as json_file:
            json.dump(objects, json_file, indent=4)
    except IOError as e:
        log.error("writing %s failed: %s", cache_filepath, e)


def load_cache():
    """Item id -> {"name": ...} cache; empty if there is none yet."""
    import json

    for path in (cache_filepath, legacy_cache_filepath):
        try:
            with open(path, "r") as json_file:
                return json.load(json_file)
        except (IOError, ValueError):
            pass
    return {}


def get_item_name(id):
    import requests

    url = "https://api.guildwars2.com/v2/items?ids={}&lang=en".format(id)
    try:
        response = requests.get(url)
        response.raise_for_status()
        data = response.json()
        item_name = data[0]["name"]
        return item_name
    except (requests.exceptions.RequestException, IndexError, KeyError) as e:
        log.error("fetching item name for %s failed: %s", id, e)
        return None


def get_tp_bids(ids):
    import requests

    url = "https://api.guildwars2.com/v2/commerce/prices?ids={}&page_size=200".format(
        ",".join(map(str, ids))
    )
    try:
        response = requests.get(url)
        response.raise_for_status()
        res = response.json()

        price_map = {item["id"]: item["buys"]["unit_price"] for item in res}
        return price_map
    except requests.exceptions.RequestException as e:
        log.error("fetching item prices for %s failed: %s", ids, e)
        raise RuntimeError("could not fetch trading post prices")


def get_current_buy_listings():
    import requests

    url = (
        "https://api.guildwars2.com/v2/commerce/transactions/current/buys?page_size=200"
    )
    headers = {"Authorization": f"Bearer {_api_key()}"}

    try:
        response = requests.get(url, headers=headers)
        response.raise_for_status()
        data = response.json()

        items = {}
        for item in data:
            item_id = item["item_id"]
            bid_info = {
                "id": item_id,
                "bid": item["price"],
                "quantity": item["quantity"],
            }
            if item_id not in items or item["price"] > items[item_id]["bid"]:
                items[item_id] = bid_info
        return items
    except requests.exceptions.RequestException as e:
        log.error("fetching current buy listings failed: %s", e)
        return {}


def bump_all_trading_post():
    cache = load_cache()
    my_bid_items = get_current_buy_listings()
    if not my_bid_items:
        notify("no buy orders")
        return
    tp_bids = get_tp_bids(list(my_bid_items.keys()))

    for my_bid_item in my_bid_items.values():
        id = my_bid_item["id"]
        my_bid = my_bid_item["bid"]
        quantity = my_bid_item["quantity"]
        tp_bid = tp_bids[id]

        if my_bid >= tp_bid:
            continue

        if str(id) not in cache:
            cache[str(id)] = {"name": get_item_name(id)}
            write_cache(cache)
        name = cache[str(id)]["name"]

        if name in ignored_items:
            continue

        log.debug("bumping item %r (%s): %s -> %s", name, quantity, my_bid, tp_bid)

        ret = find_item_trading_post(name)
        if ret == False:
            notify("aborting")
            return

        relist_bump_trading_post(quantity=quantity)
        sleep(0.1)
    notify("done")
