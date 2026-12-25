"""Synthetic keyboard/mouse input for automation, written straight to map2's virtual devices.

Unlike ydotool, everything goes through the map2 Writers: no extra daemon, and keys still held
when map2 stops (Ctrl+C, `systemctl stop`, crash of a task) are released by map2's shutdown.
Delays use `kit.tasks.sleep`, so a cancelled task stops between steps.

    from lib import kit
    io = kit.io.get()
    io.tap("{f5}")
    io.click("left", hold=(10, 100))
    io.move(15, -3)
"""

import random

from . import tasks

_default = None


def get():
    """The Input of the running mappings (set by the runtime)."""
    if _default is None:
        raise RuntimeError("no Input yet: the runtime sets it up in lib.runtime.start()")
    return _default


def set_default(inp):
    global _default
    _default = inp


BUTTONS = {
    "left": "btn_left",
    "right": "btn_right",
    "middle": "btn_middle",
    "side": "btn_side",
    "extra": "btn_extra",
}


def _key_name(key):
    """'a', '{a}', 'f5', '{f5}' -> name usable inside braces."""
    key = key.strip()
    if key.startswith("{") and key.endswith("}"):
        key = key[1:-1]
    return key


def _hold_ms(hold):
    if hold is None:
        return None
    if isinstance(hold, (tuple, list)):
        return random.uniform(hold[0], hold[1])
    return hold


class Input:
    """Keyboard + mouse output. `kbd`/`mouse` are map2 Writers, `text` an optional VirtualWriter."""

    def __init__(self, kbd, mouse, text=None):
        self.kbd = kbd
        self.mouse = mouse
        self.text_writer = text

    # keyboard ------------------------------------------------------------------------------------
    def send(self, seq):
        """Write a map2 key sequence to the keyboard device, e.g. "{ctrl down}a{ctrl up}"."""
        tasks.check()
        self.kbd.send(seq)

    def press(self, key):
        self.send("{%s down}" % _key_name(key))

    def release(self, key):
        self.kbd.send("{%s up}" % _key_name(key))

    def tap(self, key, hold=None):
        """Tap one key. `hold` keeps it down for ms (number) or a random ms in (lo, hi)."""
        name = _key_name(key)
        ms = _hold_ms(hold)
        if ms is None:
            self.send("{%s}" % name)
            return
        self.press(name)
        try:
            tasks.sleep(ms / 1000)
        finally:
            self.release(name)

    def combo(self, spec, hold=None):
        """Tap a key with modifier prefixes: "^a", "^+tab", "!{f4}"."""
        from ..keys import split_mods

        mods, key = split_mods(spec)
        for m in mods:
            self.press(m)
        try:
            self.tap(key, hold)
        finally:
            for m in reversed(mods):
                self.release(m)

    def type(self, text, delay=None):
        """Type text with the keyboard layout (`delay` seconds between characters, optional)."""
        if delay is None:
            self.send(_escape(text))
            return
        for ch in text:
            self.send(_escape(ch))
            tasks.sleep(delay)

    def type_unicode(self, text):
        """Type any unicode text through the compositor (falls back to `type`)."""
        tasks.check()
        if self.text_writer is not None:
            self.text_writer.send(text)
        else:
            self.type(text)

    # mouse ---------------------------------------------------------------------------------------
    def mouse_down(self, button="left"):
        tasks.check()
        self.mouse.send("{%s down}" % BUTTONS.get(button, button))

    def mouse_up(self, button="left"):
        self.mouse.send("{%s up}" % BUTTONS.get(button, button))

    def click(self, button="left", hold=None, count=1, interval=0.025):
        """Click a mouse button `count` times; `hold` as in `tap`."""
        btn = BUTTONS.get(button, button)
        for i in range(count):
            if i:
                tasks.sleep(interval)
            ms = _hold_ms(hold)
            if ms is None:
                tasks.check()
                self.mouse.send("{%s}" % btn)
            else:
                self.mouse_down(btn)
                try:
                    tasks.sleep(ms / 1000)
                finally:
                    self.mouse_up(btn)

    def double_click(self, button="left"):
        self.click(button, count=2)

    def move(self, dx=0, dy=0):
        """Relative pointer motion."""
        tasks.check()
        seq = ""
        if dx:
            seq += "{relative X %d}" % int(dx)
        if dy:
            seq += "{relative Y %d}" % int(dy)
        if seq:
            self.mouse.send(seq)

    def scroll(self, notches):
        """Scroll the wheel; positive = up."""
        tasks.check()
        self.mouse.send("{relative WHEEL %d}" % int(notches))

    def move_to(self, x, y):
        """Move the pointer to absolute global (compositor) coordinates.

        Uses Hyprland's movecursor, then nudges the virtual mouse so games that only listen to
        relative motion (e.g. Guild Wars 2) notice.
        """
        from . import hypr

        tasks.check()
        hypr.move_cursor(x, y)
        self.mouse.send("{relative X 1}")
        self.mouse.send("{relative X -1}")

    # misc ----------------------------------------------------------------------------------------
    def release_all(self):
        for w in (self.kbd, self.mouse):
            try:
                w.release_all()
            except Exception:
                pass


def _escape(text):
    out = []
    for ch in text:
        if ch in "{}\\":
            out.append("\\" + ch)
        else:
            out.append(ch)
    return "".join(out)
