"""Guild Wars 2: gamepad -> keyboard/mouse (controller.py) and automation hotkeys (jobs.py).

Hotkeys are capslock+key (capslock is ctrl in the caps layer); each toggles its job.
"""

MATCH = {"title": "Guild Wars 2"}

DREBIN_HOTKEYS = {
    "^r": "bump_all_trading_post",
    "^u": "green_unindentified_loop",
    "^f": "open_trading_post",
    "^e": "sell_inventory_item",
    "^t": "bump_trading_post",
    "^i": "move_bank",
}


def setup(app):
    from . import controller, jobs

    j = jobs.Jobs(app)
    for key, name in DREBIN_HOTKEYS.items():
        app.kbd.map(key, j.hotkey(name, jobs.drebin_job(name)))
    app.kbd.map("^7", j.hotkey("double click", jobs.double_click, app.io))
    app.kbd.map("^o", j.hotkey("macro", jobs.play_macro, app.io))

    controller.setup(app)
