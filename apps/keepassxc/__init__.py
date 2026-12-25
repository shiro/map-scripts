"""KeePassXC."""

from lib.keys import run

MATCH = "org.keepassxc.KeePassXC"


def setup(app):
    app.hyper.map("y", run("hyprctl", "dispatch", "hl.dsp.window.close()"))
