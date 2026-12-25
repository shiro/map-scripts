"""MoErgo Glove80."""

import re

FILTER = {"name": re.compile("Glove80"), "kind": "keyboard"}


def setup(m):
    # left side
    m.map_key("*esc", "capslock")
    m.map_key("*`", "left_shift")
    # left thumb cluster
    m.map_key("*backspace", "left_alt")
    m.map_key("*left_meta", "space")
    m.map_key("*left_ctrl", "capslock")
    m.map_key("*delete", "left_shift")
    # right thumb cluster
    m.map_key("*right_alt", "left_ctrl")
    m.map_key("*enter", "space")
    # right side (shift+up/down give { and })
    m.map_key("*up", "[")
    m.map_key("*down", "]")
    m.map_key("*[", "delete")
    m.map_key("*]", "enter")
