"""MacBook (2018, Intel) internal keyboard."""

import re
import subprocess

from lib.keys import edge

FILTER = {"name": re.compile("Apple Internal Keyboard"), "kind": "keyboard"}

_touchpad_on = True


def toggle_touchpad():
    global _touchpad_on
    _touchpad_on = not _touchpad_on
    on = "true" if _touchpad_on else "false"
    subprocess.Popen(["hyprctl", "keyword", "$TRACKPAD_ENABLED", on, "-r"], stdout=subprocess.DEVNULL)


def setup(m):
    m.map_key("*fn", "left_ctrl")
    m.map_key("*left_ctrl", "fn")
    m.map_key("*left_meta", "left_alt")
    m.map_key("*left_alt", "left_meta")
    m.map_key("*hanja", "left_alt")
    m.map_key("*hangeul", "right_alt")
    m.map_key("*yen", "grave")  # shift+yen: ~
    m.map_key("*ro", "right_shift")
    m.map_key("*volumeup", "f12")
    m.map_key("*volumedown", "f11")
    m.map_key("*mute", "f10")
    m.map_key("*right_meta", "capslock")
    m.map("right_alt", edge(toggle_touchpad))
