"""Hyprland helpers on top of `hyprctl`. Coordinates are global logical (compositor) pixels."""

import json as _json
import re
import subprocess


def hyprctl(*args, json=True):
    """Run `hyprctl [-j] *args`; returns parsed JSON (or the raw text with json=False)."""
    cmd = ["hyprctl"] + (["-j"] if json else []) + [str(a) for a in args]
    out = subprocess.run(cmd, capture_output=True, text=True, check=True).stdout
    return _json.loads(out) if json else out


def dispatch(*args):
    return hyprctl("dispatch", *args, json=False)


def clients():
    return hyprctl("clients")


def active_window():
    return hyprctl("activewindow")


def monitors():
    return hyprctl("monitors")


def _matches(pattern, value):
    value = (value or "").strip()
    if isinstance(pattern, re.Pattern):
        return pattern.search(value) is not None
    return value == pattern.strip()


def find_client(title=None, cls=None):
    """First client whose title/class match (str = exact, compiled regex = search), or None."""
    for c in clients():
        if title is not None and not _matches(title, c.get("title")):
            continue
        if cls is not None and not _matches(cls, c.get("class")):
            continue
        return c
    return None


def window_rect(client):
    """(x, y, w, h) of a client in global logical coordinates."""
    return (*client["at"], *client["size"])


def monitor_of(client=None):
    """The monitor dict a client is on (default: the active window)."""
    client = client or active_window()
    monitor_id = client["monitor"]
    for m in monitors():
        if m["id"] == monitor_id:
            return m
    raise RuntimeError("monitor %r not found" % monitor_id)


def logical_size(monitor):
    """(w, h) of a monitor in logical pixels (rotation and scale applied)."""
    w, h = monitor["width"], monitor["height"]
    if monitor["transform"] % 2:  # odd transforms are rotated 90/270 degrees
        w, h = h, w
    return w / monitor["scale"], h / monitor["scale"]


def screen_height():
    """Logical height of the active window's monitor, the unit of relative mouse moves."""
    return logical_size(monitor_of())[1]


def cursor_pos():
    """(x, y) of the cursor in global logical coordinates."""
    x, y = hyprctl("cursorpos", json=False).strip().split(",")
    return int(float(x)), int(float(y))


def move_cursor(x, y):
    dispatch("movecursor", int(x), int(y))
