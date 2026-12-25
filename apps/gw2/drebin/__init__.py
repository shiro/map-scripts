"""GW2 trading post / bank / crafting automation (the old standalone `drebin` project).

Job functions take no arguments and run until done (call them from a `kit.tasks.Task` so they
can be cancelled; every sleep/input checks for cancellation). They're imported lazily: importing
this package doesn't load OpenCV, the submodule is imported when the job runs.
"""

JOBS = (
    "bump_all_trading_post",
    "green_unindentified_loop",
    "open_trading_post",
    "sell_inventory_item",
    "bump_trading_post",
    "move_bank",
    "collect_luck_from_bank",
    "lucky_bag_loop",
)


def bump_all_trading_post():
    from . import trading_post

    return trading_post.bump_all_trading_post()


def green_unindentified_loop():
    from . import unidentified_loop

    return unidentified_loop.green_unindentified_loop()


def open_trading_post():
    from . import trading_post

    return trading_post.open_trading_post()


def sell_inventory_item():
    from . import inventory

    return inventory.sell_inventory_item()


def bump_trading_post(**kwargs):
    from . import trading_post

    return trading_post.bump_trading_post(**kwargs)


def move_bank():
    from . import bank

    return bank.move_bank()


def collect_luck_from_bank():
    from . import collect_luck_from_bank as m

    return m.collect_luck_from_bank()


def lucky_bag_loop():
    from . import lucky_bag

    return lucky_bag.lucky_bag_loop()
