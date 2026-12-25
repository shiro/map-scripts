"""Global mappings, active everywhere (apps add to them while focused, see apps/).

Layers, in pipeline order (lib/runtime.py):
    router  tab/space/capslock -> the virtual layer keys %tab/%space/%caps (exact matching, so
            shift+tab, ctrl+tab, shift+space ... stay plain keys)
    chord   symbols/digits by chording, capslock+letter -> capital (not while a layer key is held)
    hyper   tab held: key -> alt+meta+shift+key (Hyprland binds); tap types tab
    space   space held: workspaces (asdqwerzxc), arrows (hjkl), backspace (f), enter (;)
    caps    capslock held: ctrl (+ hjkl -> focus), tap -> esc
    keys    alt+hjkl arrows, quit, ...
    text    hotstrings for characters the layout can't type
"""

import string
import subprocess
import time

import map2

from lib.keys import edge, hyper, paced, send_paced

HYPR_PREVIOUS_WORKSPACE = 'hl.dispatch(hl.dsp.focus({ workspace = "previous" }))'

# tab+space = hyper+space; other virtual keys (%caps, %mouse1, ...) pass through the hyper layer
_LAYER_KEYS = {"%space": "space"}


def setup(p):
    _router(p.router)
    _hyper(p.hyper)
    _space(p.space)
    _chords(p.chord)
    _caps(p.caps)
    _keys(p.keys)
    _text(p.text, p)


def _router(m):
    m.map_key("tab", "%tab")
    m.map_key("space", "%space")
    m.map_key("*capslock", "%caps")


def _hyper(m):
    m.map_click("{tab}")

    def fallback(key, state):
        if key.startswith("%") and key not in _LAYER_KEYS:
            return True
        if state == "down":  # Hyprland binds can move focus: paced (see lib.keys.paced)
            send_paced(hyper(_LAYER_KEYS.get(key, key)))
        return None

    m.map_fallback(fallback)


def _space(m):
    m.map_click("{space}")
    for key in "asdqwerzxc":
        m.map(key, paced(hyper(key)))  # moves focus: paced (see lib.keys.paced)
    # arrows etc. keep extra modifiers: space+shift+h selects left
    m.map_key("*h", "left")
    m.map_key("*j", "down")
    m.map_key("*k", "up")
    m.map_key("*l", "right")
    m.map_key("*f", "backspace")
    m.map_key("*;", "enter")


def _chords(m):
    # capslock+letter -> capital, but two within 200 ms are typed plainly (fast typing rolls)
    last_call = [None]

    def capital(letter):
        def fn():
            now = time.monotonic() * 1000
            if last_call[0] is None:
                last_call[0] = now
            delta, last_call[0] = now - last_call[0], now
            return letter.upper() if delta > 200 else letter

        return fn

    for ch in string.ascii_lowercase:
        m.map(["%caps", ch], capital(ch))
    for num in range(1, 10):
        m.map(["%caps", str(num)], "{f%d}" % num)

    def previous_workspace():
        subprocess.Popen(["hyprctl", "dispatch", HYPR_PREVIOUS_WORKSPACE], stdout=subprocess.DEVNULL)

    m.map(["d", "f"], previous_workspace)
    m.map(["f", "j"], "=")
    m.map(["f", "h"], "-")

    for keys, out in {
        "y": "_", "u": "|", "i": "[", "o": "]", "p": r"\\", "h": "+", "j": ":", "k": "*",
        "l": "&", "n": "#", "m": r"\{", ",": r"\}", ".": "^",
    }.items():
        m.map(["z", keys], out)

    for keys, out in {
        "q": "@", "w": "?", "e": "!", "r": "$", "t": "%", "a": "(", "s": ")", "d": '"',
        "f": "'", "g": "~", "c": "<", "v": ">",
    }.items():
        m.map([";", keys], out)

    for keys, out in {
        "f": "0", "d": "1", "s": "2", "a": "3", "r": "4", "e": "5", "w": "6", "v": "7",
        "c": "8", "x": "9", "q": "`",
    }.items():
        m.map([",", keys], out)


def _caps(m):
    # held: ctrl for everything without a mapping; tapped: esc
    m.map("%caps down", "{left_ctrl down}")
    m.map("%caps up", "{left_ctrl up}")
    m.map_click("{esc}")
    for key in "hjkl":
        m.map(key, "{left_ctrl up}" + hyper(key) + "{left_ctrl down}")


def _keys(m):
    m.map("^+2", edge(lambda: map2.exit(0)))  # restart (systemd brings it back up)
    # alt+hjkl arrows, alt+shift+hjkl selects; not `*`: hyper (alt+meta+shift+h) must pass
    for key, arrow in {"h": "left", "j": "down", "k": "up", "l": "right"}.items():
        m.map_key("!" + key, arrow)
        m.map_key("!+" + key, "+" + arrow)
    m.map_key("%capslock", "capslock")  # devices with a dedicated capslock key send %capslock


def _text(m, p):
    def special(text):
        return lambda: p.type_unicode(text)

    for trigger, text in {
        ";1/4": "¼",
        ";1/2": "½",
        ";3/4": "¾",
        ";1/3": "⅓",
        ";3/6": "⅙",
        ";1/10": "⅒",
        ";;c": "č",
        ";;;c": "Č",
        ";;s": "š",
        ";;;s": "Š",
        ";;z": "ž",
        ";;;z": "Ž",
    }.items():
        m.map(trigger, special(text))

