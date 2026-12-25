"""Kinesis Advantage (2)."""

import re

FILTER = {"uniq": re.compile("kinesis"), "kind": "keyboard"}  # its serial number says "kinesis"


def setup(m):
    # left side
    m.map_key("*=", "%capslock")  # a real capslock (capslock itself is the caps layer key)
    m.map_key("*-", "backspace")
    m.map_key("*left", "'")
    m.map_key("*right", '"')
    m.map("`", "^")  # exact: shift+` still types ~
    m.nop("<")
    # left cluster
    m.map_key("*end", "left_alt")
    m.map_key("*home", "left_shift")
    m.map_key("*delete", "space")
    m.map_key("*left_ctrl", "left_alt")
    m.map_key("*backspace", "capslock")
    # right cluster
    m.map_key("*pagedown", "left_meta")
    m.map_key("*pageup", "right_ctrl")
    m.map_key("*enter", "space")
    # right side (shift+up/down give { and })
    m.map_key("*up", "[")
    m.map_key("*down", "]")
    m.map_key("*[", "delete")
    m.map_key("*]", "enter")
    m.map_key("*scrolllock", "pagedown")
