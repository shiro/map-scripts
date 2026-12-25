"""Discord."""

from lib.keys import combo, hold_tap

MATCH = "discord"


def setup(app):
    # mouse side buttons: next/previous channel (ctrl stays down while held)
    app.mouse.map("%mouse1", hold_tap("^pagedown", repeat=False))
    app.mouse.map("%mouse2", hold_tap("^pageup", repeat=False))

    app.space.map("i", combo("^pageup"))
    app.space.map("o", combo("^pagedown"))
