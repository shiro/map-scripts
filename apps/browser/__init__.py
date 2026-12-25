"""Firefox / Chromium."""

from lib.keys import combo

MATCH = {"class": ("firefox", "Chromium", "chromium")}


def setup(app):
    # mouse side buttons
    app.mouse.map_key("%mouse1", "^tab")  # hold to cycle tabs
    app.mouse.map_key("%mouse2", "^t")
    app.mouse.map_key("%mouse4", "f5")
    app.mouse.map_key("%mouse9", "^w")

    # space+i/o: previous/next tab
    app.space.map("i", combo("^+tab"))
    app.space.map("o", combo("^tab"))

    app.chord.map(["w", "e"], combo("!d"))  # address bar
    app.chord.map(["w", "r"], combo("^t"))
    app.chord.map(["w", "q"], combo("^w"))
