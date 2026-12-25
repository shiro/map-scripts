"""Kinesis Advantage360."""

FILTER = "/dev/input/by-id/usb-Kinesis_Kinesis_Adv360_360555127546-if01-event-kbd"


def setup(m):
    # left side
    m.map_key("*=", "%capslock")  # a real capslock (capslock itself is the caps layer key)
    m.map_key("*-", "backspace")
    m.map_key("*left", "right")
    m.map_key("*right", "down")
    m.map("`", "^")  # exact: shift+` still types ~
    m.nop("<")
    m.nop("esc")  # sits where capslock would be
    # left cluster (top-down, right-left)
    m.map_key("*left_alt", "tab")
    m.map_key("*home", "left_shift")
    m.map_key("*end", "left_meta")
    m.map_key("*left_ctrl", "left_alt")
    m.map_key("*backspace", "capslock")
    m.map_key("*delete", "space")
    # right cluster (top-down, left-right)
    m.map_key("*right_meta", "tab")
    m.map_key("*pageup", "right_shift")
    m.map_key("*pagedown", "right_meta")
    m.map_key("*right_ctrl", "left_alt")
    m.map_key("*enter", "space")
    m.map_key("*space", "capslock")
    # right side (shift+up/down give { and })
    m.map_key("*up", "[")
    m.map_key("*down", "]")
    m.map_key("*[", "delete")
    m.map_key("*]", "enter")
    m.map_key("*scrolllock", "pagedown")
