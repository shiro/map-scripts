"""Global mappings, active everywhere (apps add to them while focused, see apps/).

Layers, in pipeline order (lib/runtime.py):
    router  tab/space/capslock -> the virtual layer keys %tab/%space/%caps (exact matching, so
            shift+tab, ctrl+tab, ctrl+space ... stay plain keys); shift+space -> %shift_space
    chord   symbols/digits by chording, capslock+letter -> capital (not while a layer key is held)
    hyper   tab held: key -> alt+meta+shift+key (Hyprland binds); tap types tab
    space   space held: workspaces (asdqwerzxc), arrows (hjkl), backspace (f), delete (g), enter (;)
    shift_space  shift, then space held: enter (;), so shift+enter works in either press order;
            anything else types the space first
    caps    capslock held: ctrl (+ hjkl -> focus), tap -> esc (not after a click/scroll)
    keys    alt+hjkl arrows, quit, ...
    text    hotstrings for characters the layout can't type
"""

import string
import time

import map2

from lib.keys import edge, held, hyper, paced, run, send_paced

# tab+space = hyper+space; other virtual keys (%caps, %mouse1, ...) pass through the hyper layer
_LAYER_KEYS = {"%space": "space", "%shift_space": "space"}
_MODIFIERS = [f"{side}_{mod}" for mod in ("ctrl", "alt", "meta", "shift") for side in ("left", "right")]


def setup(p):
    _router(p.router)
    _hyper(p.hyper)
    _space(p.space)
    _shift_space(p.shift_space)
    _chords(p.chord)
    _caps(p.caps, p.mouse_watch)
    _keys(p.keys)
    _text(p.text, p)


def _router(m):
    m.map_key("tab", "%tab")
    m.map_key("space", "%space")
    m.map_key("+space", "+%shift_space")  # `+`: shift stays held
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
    m.map_key("*g", "delete")
    m.map_key("*;", "enter")


def _shift_space(m):
    # Shift pressed before space. Not the space layer: a fast "FOO BAR" overlaps space with the next
    # letter, so every other key types the space (once) and then itself.
    pending = [False]  # the space isn't typed yet
    virtual = set()  # %keys pressed by the fallback, for it to release

    def trigger(key, state):
        if state == "down":
            pending[0] = True

    def typed(key, mods):  # held modifiers have to be spelled out, a sequence lifts them otherwise
        return held([mod for mod in mods if mod in m.modifiers], key)

    def space():
        return typed("space", ["left_shift", "right_shift"])

    def fallback(key, state):
        if key in virtual:
            if state == "up":
                virtual.discard(key)
            return "{%s %s}" % (key, state)
        if state != "down" or not pending[0]:
            return True
        # returned, not sent: a sent space would get out after the key
        pending[0] = False
        if key.startswith("%"):  # %caps, ...: stays held
            virtual.add(key)
            return space() + "{%s down}" % key
        # only tapped: its release can have another name (B down, b up)
        return space() + typed(key, _MODIFIERS)

    m.map("%shift_space", trigger)
    m.map_click(lambda *_: space())
    m.map_key("*;", "enter")
    m.map_fallback(fallback)


def _chords(m):
    # capslock+letter -> capital, but two within 200 ms are typed plainly (fast typing rolls)
    last_call = [float("-inf")]  # none yet: the first one is a capital

    def capital(letter):
        def fn():
            now = time.monotonic() * 1000
            delta, last_call[0] = now - last_call[0], now
            return letter.upper() if delta > 200 else letter

        return fn

    for ch in string.ascii_lowercase:
        m.map(["%caps", ch], capital(ch))
    for num in range(1, 10):
        m.map(["%caps", str(num)], "{f%d}" % num)

    # hyprctl dispatch takes the dispatcher itself (it wraps it in hl.dispatch)
    m.map(["d", "f"], run("hyprctl", "dispatch", 'hl.dsp.focus({ workspace = "previous" })'))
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


def _caps(m, mouse):
    # held: ctrl for everything without a mapping; tapped: esc. A click or scroll while it's held
    # counts as using it (ctrl+click, no esc): the mouse doesn't pass through this node, so `mouse`
    # (the mouse watch node) reports to it, only while capslock is held.
    idle = mouse.snapshot()

    def used(*_):
        m.interrupt()
        return True

    def on_button(key, state):
        return used() if state == "down" else True

    def on_axis(axis, value):
        return used() if axis.startswith(("rel_wheel", "rel_hwheel")) else True  # incl. hi-res

    def caps(key, state):
        if state == "down":
            mouse.map_fallback(on_button)
            mouse.map_relative(on_axis)
            return "{left_ctrl down}"
        if state == "up":
            mouse.snapshot(idle)
            return "{left_ctrl up}"

    m.map("%caps", caps)
    m.map_click("{esc}")
    for key in "hjkl":
        # ctrl stays held: Hyprland binds focus to ctrl+alt+meta+shift+hjkl (without ctrl it's
        # another bind, e.g. tab+k). Moves focus: paced (see lib.keys.paced)
        m.map(key, paced(hyper(key)))


def _keys(m):
    m.map("^+2", edge(lambda: map2.exit(0)))  # restart (systemd brings it back up)
    # alt+hjkl arrows, other modifiers stay on (shift selects, ctrl/capslock jumps words). The hyper
    # chords the tab and caps layers send go straight to the output, so they don't end up here.
    for key, arrow in {"h": "left", "j": "down", "k": "up", "l": "right"}.items():
        m.map_key("*!" + key, arrow)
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

