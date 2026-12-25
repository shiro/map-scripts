"""MacBook (Apple silicon, Asahi) internal keyboard."""

import os
import subprocess

from lib.keys import edge

FILTER = "/dev/input/by-path/platform-2a9b30000.input-event-kbd"
TRACKPAD = "/dev/input/by-path/platform-2a9b30000.input-event-mouse"


def toggle_trackpad():
    """Grab the trackpad away from the desktop with evtest (and give it back)."""
    pid = subprocess.run(["pgrep", "evtest"], capture_output=True, text=True).stdout.split()
    if pid:
        subprocess.run(["kill", "-9", *pid], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    else:
        subprocess.Popen(["evtest", "--grab", TRACKPAD], stdout=subprocess.DEVNULL, preexec_fn=os.setsid)


def setup(m):
    m.map_key("*left_ctrl", "capslock")
    m.map_key("*capslock", "left_ctrl")
    m.map_key("*hanja", "left_alt")
    m.map_key("*hangeul", "right_alt")
    m.map_key("*yen", "grave")
    m.map_key("*ro", "right_shift")
    m.map_key("*volumeup", "f12")
    m.map_key("*volumedown", "f11")
    m.map_key("*mute", "f10")
    m.map("fn", edge(toggle_trackpad))
