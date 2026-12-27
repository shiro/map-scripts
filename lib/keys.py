"""Small helpers for building map2 key sequences.

In map2 3.x a mapping *destination* is a key sequence: named keys need braces and `^!+#` are
literal characters there. These helpers turn the compact key syntax into sequences:

    combo("^+tab")  -> "{ctrl down}{shift down}{tab}{shift up}{ctrl up}"
    hyper("a")      -> alt+meta+shift+a (the window-manager chord)
    token("f1")     -> "{f1}",  token("a") -> "a",  token("{") -> "\\{"
"""

import re
import time

MOD_PREFIXES = {"^": "ctrl", "!": "alt", "+": "shift", "#": "meta"}
HYPER_MODS = ("alt", "meta", "shift")


def split_mods(spec):
    """"^+tab" -> (["ctrl", "shift"], "tab"). A lone prefix char ("+") is the key itself."""
    mods = []
    i = 0
    while i < len(spec) - 1 and spec[i] in MOD_PREFIXES:
        mods.append(MOD_PREFIXES[spec[i]])
        i += 1
    key = spec[i:]
    if key.startswith("{") and key.endswith("}"):
        key = key[1:-1]
    return mods, key


def token(key):
    """A key name or character (as passed to callbacks) as one sequence token."""
    if key.startswith("{") and key.endswith("}") and len(key) > 2:
        return key
    if len(key) == 1:
        return "\\" + key if key in "{}\\" else key
    return "{" + key + "}"


def held(mods, key):
    """Sequence tapping `key` while `mods` are held."""
    return (
        "".join("{%s down}" % m for m in mods)
        + token(key)
        + "".join("{%s up}" % m for m in reversed(mods))
    )


def combo(spec):
    """"^+tab" -> sequence that taps tab with ctrl+shift held."""
    mods, key = split_mods(spec)
    return held(mods, key)


def hyper(key):
    """alt+meta+shift+key, the chord Hyprland binds workspaces/focus/etc. to."""
    return held(HYPER_MODS, key)


def hold_tap(spec, repeat=True):
    """Callback for "^pagedown"-style specs: ctrl held while the source is, pagedown tapped on
    press (and on every repeat if `repeat`)."""
    mods, key = split_mods(spec)
    tap = token(key)

    def cb(_key, state):
        if state == "down":
            return "".join("{%s down}" % m for m in mods) + tap
        if state == "repeat":
            return tap if repeat else None
        return "".join("{%s up}" % m for m in reversed(mods))

    return cb


def edge(fn):
    """Wrap `fn()` so it only runs on key down (map2 calls callbacks for down/repeat/up).
    Its return value is discarded: map2 rejects anything but None/str/True, and callers
    routinely return things like the Task from `app.task(...)`."""

    def cb(key, state):
        if state == "down":
            fn()

    cb.__name__ = getattr(fn, "__name__", "edge")
    return cb


def write_into(writer, target):
    """Callback writing straight into a map2 Writer, skipping every node after the mapping
    (router, chords, layers, app mappings, hotstrings):

        mapper.map("*backspace", write_into(app.output_keyboard, "space"))  # held while the source is
        mapper.map("f13", write_into(app.output_keyboard, "{ctrl down}b{ctrl up}"))  # sent on press

    A key name follows the source key (down/repeat/up); a sequence (with braces) is sent on
    press. Modifiers held on the way in still apply: they already reached the writer.

    Works as the target of `map` on any node and of `map_fallback`/`map_click` (not `map_key`,
    which only takes key names). Nodes that call once: `map_click` (only "up": the key is
    tapped / the sequence sent then), chords and hotstrings (only "down": use a sequence such
    as "{space}", a key name would stay held).
    """
    is_seq = "{" in target
    pressed = set()  # source keys seen going down (one callback can serve several)

    def cb(key, state):
        if state == "down":
            pressed.add(key)
            writer.send(target if is_seq else "{%s down}" % target)
        elif state == "repeat":
            if not is_seq:
                writer.send("{%s repeat}" % target)
        elif state == "up":
            if key in pressed:
                pressed.discard(key)
                if not is_seq:
                    writer.send("{%s up}" % target)
            else:  # map_click: the release is the only call
                writer.send(target if is_seq else "{%s}" % target)

    cb.__name__ = f"write_into({target!r})"
    return cb


def paced(seq, ms=1):
    """Callback sending `seq` on press straight to the keyboard output, one key event per frame,
    `ms` apart (repeat/release do nothing). For chords that move focus (Hyprland binds):

        m.map("a", paced(hyper("a")))

    map2 writes a mapping's presses and releases as two frames microseconds apart; when the
    chord moves focus, the new window can miss the releases (a game entering with alt held
    stays in alt/cursor mode). Spacing the events, as map2 v2 did, lets the focus change land.
    """

    def cb(_key, state):
        if state == "down":
            send_paced(seq, ms)

    return cb


def send_paced(seq, ms=1):
    """Write `seq` to the keyboard output one key event per frame, `ms` apart (see `paced`)."""
    from .kit import io

    writer = io.get().kbd
    for i, event in enumerate(_key_events(seq)):
        if i:
            time.sleep(ms / 1000)
        writer.send(event)


def _key_events(seq):
    """ "{alt down}a{alt up}" -> ["{alt down}", "{a down}", "{a up}", "{alt up}"]"""
    events = []
    for tok in re.findall(r"\{[^}]*\}|\\.|.", seq):
        if tok.startswith("{") and " " in tok:
            events.append(tok)
        else:
            name = tok[1:-1] if tok.startswith("{") else tok
            events += ["{%s down}" % name, "{%s up}" % name]
    return events


def run(*cmd):
    """Callback that starts a command on key down without waiting for it."""
    import subprocess

    argv = list(cmd[0]) if len(cmd) == 1 and not isinstance(cmd[0], str) else list(cmd)

    def cb(key, state):
        if state == "down":
            subprocess.Popen(argv, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    return cb
