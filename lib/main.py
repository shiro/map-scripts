import map2
from . import virtual_mouse
from .util import *
import string
import time
import subprocess
import threading

map2.default(layout="us")

mapper_kbd = map2.Mapper(name="map layer")
mapper_kbd_arp = map2.ChordMapper(name="chord layer", once=True)
mapper_kbd_text = map2.TextMapper(name="text layer")

mod_tab = map2.ModifierMapper("tab", name="tab mod")
mod_space = map2.ModifierMapper("space", name="space mod")
mod_capslock = map2.ModifierMapper("capslock", name="capslock mod")

mapper_mouse = map2.Mapper()

snapshot_kbd_arp_empty = mapper_kbd_arp.snapshot()
writer_virtual = map2.VirtualWriter()

kbd_chain = [
    mod_tab,
    mod_space,
    mapper_kbd_arp,
    mod_capslock,
    mapper_kbd,
    mapper_kbd_text,
]
mouse_chain = [mapper_mouse]


mapper_kbd.map("^+2", lambda *args: map2.exit(0))


# map capslock to capital letters, but don't trigger too close together
@lambda _: _()
def _():
    last_call_time = None

    def map_chord(left, right):
        def fn():
            nonlocal last_call_time
            current_time = time.time() * 1000

            if last_call_time == None:
                last_call_time = current_time

            delta = current_time - last_call_time
            last_call_time = current_time
            if delta > 200:
                return right
            return "".join(f"{{{key}}}" for key in left if key != "capslock")

        mapper_kbd_arp.map(left, fn)

    for ch in string.ascii_lowercase:
        map_chord(["capslock", ch], ch.upper())


for num in range(1, 10):
    mapper_kbd_arp.map(["capslock", str(num)], "{f" + str(num) + "}")

# for ch in "hjklyuiopnm":
# mapper_kbd_arp.map(["z", ch], ch.upper())

# mapper_kbd_arp.map(["z", ","], "'")
# mapper_kbd_arp.map(["z", "."], "\"")

# mapper_kbd_arp.map(["w", "e"], "[")
# mapper_kbd_arp.map(["w", "r"], "]")
# mapper_kbd_arp.map(["e", "r"], "]")

# mapper_kbd_arp.map(["w", "e"], "'")
# mapper_kbd_arp.map(["w", "r"], "]")


# mapper_kbd_arp.map(["[", "q"], "[")                             # [
# mapper_kbd_arp.map(["[", "w"], "]")                             # ]
# mapper_kbd_arp.map(["d", "f"], "{escape}")                      # esc


def fn(*args):
    subprocess.run(['hyprctl', 'dispatch', 'hl.dispatch(hl.dsp.focus({ workspace = "previous" }))'])


mapper_kbd_arp.map(["d", "f"], fn)

# mapper_kbd_arp.map(["[", "e"], "{shift down}1{shift up}")       # !
# mapper_kbd_arp.map(["[", "f"], "{shift down}{slash}{shift up}") # ?
# mapper_kbd_arp.map(["[", "z"], "{shift down}\{{shift up}")      # {
# mapper_kbd_arp.map(["[", "x"], "{shift down}\}{shift up}")      # }
# mapper_kbd_arp.map(["[", "t"], "{shift down}2{shift up}")       # @
# mapper_kbd_arp.map(["[", "r"], "{shift down}3{shift up}")       # #
# mapper_kbd_arp.map(["[", "g"], "$")
# mapper_kbd_arp.map(["[", "3"], "{shift down}5{shift up}")       # %
# mapper_kbd_arp.map(["[", "2"], "{shift down}6{shift up}")       # ^
# mapper_kbd_arp.map(["[", "c"], "{shift down}7{shift up}")       # &
# mapper_kbd_arp.map(["[", "v"], "{shift down}8{shift up}")       # *
# mapper_kbd_arp.map(["[", "a"], "{shift down}9{shift up}")       # (
# mapper_kbd_arp.map(["[", "s"], "{shift down}0{shift up}")       # )
# mapper_kbd_arp.map(["x", "i"], "=")
# mapper_kbd_arp.map(["x", "u"], "-")
# mapper_kbd_arp.map(["x", "o"], "+")
# mapper_kbd_arp.map(["x", "y"], "_")
# mapper_kbd_arp.map(["x", "8"], "~")
# mapper_kbd_arp.map(["x", ","], "'")


# mapper_kbd_arp.map(["j", "k"], "{esc}")
mapper_kbd_arp.map(["f", "j"], "=")
mapper_kbd_arp.map(["f", "h"], "-")

mapper_kbd_arp.map(["z", "y"], "_")
mapper_kbd_arp.map(["z", "u"], "|")
mapper_kbd_arp.map(["z", "i"], "[")
mapper_kbd_arp.map(["z", "o"], "]")
mapper_kbd_arp.map(["z", "p"], "\\")
mapper_kbd_arp.map(["z", "h"], "+")
mapper_kbd_arp.map(["z", "j"], ":")
mapper_kbd_arp.map(["z", "k"], "*")
mapper_kbd_arp.map(["z", "l"], "&")
mapper_kbd_arp.map(["z", "n"], "#")
mapper_kbd_arp.map(["z", "m"], "\\{")
mapper_kbd_arp.map(["z", ","], "\\}")
mapper_kbd_arp.map(["z", "."], "^")


mapper_kbd_arp.map([";", "q"], "@")
mapper_kbd_arp.map([";", "w"], "?")
mapper_kbd_arp.map([";", "e"], "!")
mapper_kbd_arp.map([";", "r"], "$")
mapper_kbd_arp.map([";", "t"], "%")
mapper_kbd_arp.map([";", "a"], "(")
mapper_kbd_arp.map([";", "s"], ")")
mapper_kbd_arp.map([";", "d"], '"')
mapper_kbd_arp.map([";", "f"], "'")
mapper_kbd_arp.map([";", "g"], "~")
# mapper_kbd_arp.map([";", "x"], "")
mapper_kbd_arp.map([";", "c"], "<")
mapper_kbd_arp.map([";", "v"], ">")
# mapper_kbd_arp.map([";", "b"], "")


mapper_kbd_arp.map([",", "f"], "0")
mapper_kbd_arp.map([",", "d"], "1")
mapper_kbd_arp.map([",", "s"], "2")
mapper_kbd_arp.map([",", "a"], "3")
mapper_kbd_arp.map([",", "r"], "4")
mapper_kbd_arp.map([",", "e"], "5")
mapper_kbd_arp.map([",", "w"], "6")
mapper_kbd_arp.map([",", "v"], "7")
mapper_kbd_arp.map([",", "c"], "8")
mapper_kbd_arp.map([",", "x"], "9")
mapper_kbd_arp.map([",", "q"], "`")


def fn(key, state):
    if state != "down":
        return
    return "{alt down}{meta down}{shift down}" + key + "{alt up}{meta up}{shift up}"


mod_tab.map_fallback(fn)


# caps lock
def action(key, state):
    if state == "down":
        if key in ["h", "j", "k", "l"]:
            return (
                "{alt down}{meta down}{shift down}"
                + key
                + "{alt up}{meta up}{shift up}"
            )
    return "{" + key + " " + state + "}"


mod_capslock.map("capslock", "{ctrl}")
mod_capslock.map_click("{esc}")
for key in list("hjkl"):
    mod_capslock.map(
        key, "{alt down}{meta down}{shift down}" + key + "{alt up}{meta up}{shift up}"
    )

for key in list("asdqwerzxc"):
    mod_space.map(
        key, "{alt down}{meta down}{shift down}" + key + "{alt up}{meta up}{shift up}"
    )
mod_space.map("h", "{left}")
mod_space.map("j", "{down}")
mod_space.map("k", "{up}")
mod_space.map("l", "{right}")
mod_space.map("f", "{backspace}")
mod_space.map(";", "{enter}")


# virtual_mouse.map_move_mouse(mapper_kbd, "#h", "left", 1)
# virtual_mouse.map_move_mouse(mapper_kbd, "#j", "down", 1)
# virtual_mouse.map_move_mouse(mapper_kbd, "#k", "up", 1)
# virtual_mouse.map_move_mouse(mapper_kbd, "#l", "right", 1)


# def h(key):
#     def fn():
#         writer_mouse.send(key)
#     return fn
# mapper_kbd.map("#u", h("{btn_left}"))
# mapper_kbd.map("#o", h("{btn_right}"))


# mapper_kbd.map("+8", lambda: "hi")

mapper_kbd.map("f13", "{space}")
mapper_kbd.map("f14", "{space}")
mapper_kbd.map("f15", "{space}")
mapper_kbd.map("f16", "{space}")

# this passes through capslock
mapper_kbd.map("btn_north", "{capslock}")

# directional keys
mapper_kbd.map_key("!h", "left")
mapper_kbd.map_key("!j", "down")
mapper_kbd.map_key("!k", "up")
mapper_kbd.map_key("!l", "right")

# mapper_kbd.map("!s", lambda k, s: writer_virtual.send("š") if s == "down" else None)


def write_special(text):
    def fn(*args):
        writer_virtual.send(text)

    return fn


# mapper_kbd_text.map(";flip", write_special("(╯°□°)╯︵ ┻━┻"))
# mapper_kbd_text.map(";shrug", write_special("¯\_(ツ)_/¯"))


mapper_kbd_text.map(";1/4", write_special("¼"))
mapper_kbd_text.map(";1/2", write_special("½"))
mapper_kbd_text.map(";3/4", write_special("¾"))
mapper_kbd_text.map(";1/3", write_special("⅓"))
mapper_kbd_text.map(";3/6", write_special("⅙"))
mapper_kbd_text.map(";1/10", write_special("⅒"))
mapper_kbd_text.map(";;c", write_special("č"))
mapper_kbd_text.map(";;;c", write_special("Č"))
mapper_kbd_text.map(";;s", write_special("š"))
mapper_kbd_text.map(";;;s", write_special("Š"))
mapper_kbd_text.map(";;z", write_special("ž"))
mapper_kbd_text.map(";;;z", write_special("Ž"))


class main(object):
    def relink(self):
        [n.unlink_all() for n in kbd_chain]
        map2.link(kbd_chain)
        for node in self.kbd_inputs:
            node.link_to(kbd_chain[0])
        for node in self.kbd_outputs:
            node.link_from(kbd_chain[-1])

        chain = mouse_chain + [self.mouse_kbd_proxy]
        [n.unlink_all() for n in chain]
        map2.unlink(chain)
        map2.link(chain)
        for node in self.mouse_inputs:
            node.link_to(chain[0])
        for node in self.mouse_outputs:
            node.link_from(chain[-1])

    def __init__(self, **kwargs):
        self.kbd_inputs = kwargs["kbd_inputs"]
        self.kbd_outputs = kwargs["kbd_outputs"]
        self.mouse_inputs = kwargs["mouse_inputs"]
        self.mouse_outputs = kwargs["mouse_outputs"]

        self.mouse_kbd_proxy = map2.Mapper()
        self.prev_active_app = None

        def fn(key, state):
            if key.startswith("btn"):
                return True
            for node in kbd_chain[-1].next():
                node.send("{{{} {}}}".format(key, state))

        self.mouse_kbd_proxy.map_fallback(fn)

        self.relink()

        mapper_mouse.map_key("f13", "keypad_1")
        mapper_mouse.map_key("f14", "keypad_2")
        mapper_mouse.map_key("f15", "keypad_3")
        mapper_mouse.map_key("f16", "keypad_4")
        mapper_mouse.map_key("f17", "keypad_5")
        mapper_mouse.map_key("f18", "keypad_6")
        mapper_mouse.map_key("f19", "keypad_7")
        mapper_mouse.map_key("f20", "keypad_8")
        mapper_mouse.map_key("f21", "keypad_9")

        snapshot_mouse = mapper_mouse.snapshot()
        snapshot_kbd = mapper_kbd.snapshot()
        snapshot_kbd_arp = mapper_kbd_arp.snapshot()

        snapshot_mod_space = mod_space.snapshot()
        snapshot_mod_tab = mod_tab.snapshot()
        snapshot_mod_capslock = mod_capslock.snapshot()

        from .apps.alacritty import app as alacritty
        from .apps.kitty import app as kitty
        from .apps.browser import app as browser
        from .apps.discord import app as discord
        from .apps.gw2.main import app as gw2
        from .apps.final_fantasy_xiv import app as final_fantasy_xiv
        from .apps.keepassxc import app as keepassxc
        from .apps.petit_planet.main import app as petit_planet
        from .apps.mario_kart_world import app as mario_kart_world
        from .apps.silver_palace import app as silver_palace

        apps = [alacritty, kitty, browser, discord, gw2, keepassxc, final_fantasy_xiv, petit_planet, mario_kart_world, silver_palace]

        def reset_snapshots():
            mapper_kbd.snapshot(snapshot_kbd)
            mapper_kbd_arp.snapshot(snapshot_kbd_arp)
            mapper_mouse.snapshot(snapshot_mouse)

            mod_space.snapshot(snapshot_mod_space)
            mod_tab.snapshot(snapshot_mod_tab)
            mod_capslock.snapshot(snapshot_mod_capslock)

        # focus/blur callbacks run on separate threads (and a single focus can
        # fire twice); unserialized, two app instances got created and only the
        # last was tracked, leaking the other one's devices/grabs forever
        window_lock = threading.RLock()

        def on_window_focus(window_info):
            with window_lock:
                _on_window_focus(window_info)

        def on_window_blur(window_info):
            with window_lock:
                _on_window_blur(window_info)

        def _on_window_focus(window_info):
            window_class = window_info.get("class", "")
            for app in apps:
                try:
                    if not app.focus(window_info):
                        continue
                    if app == type(self.prev_active_app):
                        return

                    # Call blur on previous app before switching
                    if self.prev_active_app != None:
                        try:
                            app_class = type(self.prev_active_app)
                            if hasattr(app_class, "blur") and callable(
                                getattr(app_class, "blur")
                            ):
                                app_class.blur()
                        except Exception as e:
                            print(
                                f"Error calling blur on {type(self.prev_active_app).__name__}: {e}"
                            )

                        if hasattr(self.prev_active_app, "cleanup") and callable(
                            getattr(self.prev_active_app, "cleanup")
                        ):
                            self.prev_active_app.cleanup()

                    self.relink()
                    reset_snapshots()

                    self.prev_active_app = app(
                        kbd_chain=kbd_chain.copy(),
                        mouse_chain=mouse_chain.copy(),
                    )
                    return
                except Exception as e:
                    print(f"Error in active window rules file '{app.name}': {e}")

        def _on_window_blur(window_info):
            if self.prev_active_app == None:
                return

            if hasattr(self.prev_active_app, "cleanup") and callable(
                getattr(self.prev_active_app, "cleanup")
            ):
                self.prev_active_app.cleanup()

            self.prev_active_app = None

            reset_snapshots()
            self.relink()

        self.window = map2.Window()
        self.window.on("focus", on_window_focus)
        self.window.on("blur", on_window_blur)
