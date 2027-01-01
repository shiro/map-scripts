"""ASUS ProArt keyboard (ITE 8910)."""

import subprocess

from lib.keys import edge

FILTER = "/dev/input/by-id/usb-ITE_Tech._Inc._ITE_Device_8910_-event-mouse"

# for the output keyboard: libinput knows these as a built-in keyboard and disables the touchpad while typing
IDS = {"bustype": 3, "vendor": 0x0B05, "product": 0x19B6}

_touchpad_on = True


def toggle_touchpad():
    global _touchpad_on
    _touchpad_on = not _touchpad_on
    on = "true" if _touchpad_on else "false"
    lua = f'hl.device({{ name = "ascp1a01:00-093a:3014-touchpad", enabled = {on} }})'
    subprocess.Popen(["hyprctl", "eval", lua], stdout=subprocess.DEVNULL)


def setup(m):
    # top
    m.map_key("*yen", "a")
    m.map_key("*delete", "a")  # was the "\x7f" fallback in 2.x
    # left
    m.map_key("*muhenkan", "left_alt")
    # right
    m.map_key("*henkan", "right_alt")
    m.map_key("*katakanahiragana", "right_ctrl")
    m.map_key("*ro", "backslash")
    m.map("#+f23", edge(toggle_touchpad))  # copilot key
