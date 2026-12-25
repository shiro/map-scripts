"""Terminals (kitty, Alacritty)."""

from lib.keys import combo

MATCH = {"class": ("kitty", "Alacritty")}


def setup(app):
    app.kbd.map("^+p", "{f12}")
    # space+i/o: word left/right
    app.space.map("i", combo("!left"))
    app.space.map("o", combo("!right"))
