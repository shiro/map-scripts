from threading import Thread
import map2
import sys
import subprocess
from lib.util import *
from time import sleep
import re

click_thread = None


def toggle_double_click(interval=1.0):
    global click_thread

    if click_thread:
        click_thread = None
    else:

        def click_worker():
            global click_thread
            while click_thread:
                try:
                    subprocess.run(
                        ["ydotool", "click", "-r", "2", "C0"],
                        check=True,
                        capture_output=True,
                    )
                except Exception:
                    pass

                sleep_time = 0
                while sleep_time < interval and click_thread:
                    sleep(0.1)
                    sleep_time += 0.1

        click_thread = Thread(target=click_worker, daemon=True)
        click_thread.start()


class app(object):
    name = "gw2"

    def focus(window_info):
        return window_info.get("title") == "Guild Wars 2"

    def __init__(self, **kwargs):
        self.chain_kbd = kwargs["kbd_chain"]
        self.chain_mouse = kwargs["mouse_chain"]

        self.mapper_kbd = map2.Mapper()
        self.chain_kbd[-1].insert_after(self.mapper_kbd)

        try:

            def drebin(target):
                from pathlib import Path

                sys.path.append(str(Path("/home/shiro/project/drebin").resolve()))
                # from drebin import main
                import drebin

                try:
                    sleep(1)

                    def thread_wrapper():
                        try:
                            getattr(drebin, target)()
                        except Exception as e:
                            print("caught drebbin exception", e)
                            drebin.notify("error: " + str(e))

                    thread = Thread(target=thread_wrapper)
                    thread.start()
                except Exception as e:
                    print(e, file=sys.stderr)

        except Exception as e:
            print(e, file=sys.stderr)

        self.mapper_kbd.map("^r down", lambda *a: drebin("bump_all_trading_post"))
        self.mapper_kbd.map("^u down", lambda *a: drebin("green_unindentified_loop"))
        self.mapper_kbd.map("^f down", lambda *a: drebin("open_trading_post"))
        self.mapper_kbd.map("^e down", lambda *a: drebin("sell_inventory_item"))
        self.mapper_kbd.map("^t down", lambda *a: drebin("bump_trading_post"))
        self.mapper_kbd.map("^i down", lambda *a: drebin("move_bank"))

        self.mapper_kbd.map("^7 down", lambda *a: toggle_double_click())

        self.reader_kpd = map2.Reader(
            filters=[
                {
                    "path": re.compile(r".*/event.*"),
                    "properties": {
                        "NAME": '"Sony Interactive Entertainment DualSense Edge Wireless Controller"'
                    },
                },
                {
                    "path": re.compile(r".*/event.*"),
                    "properties": {
                        "NAME": '"Sony Interactive Entertainment DualSense Wireless Controller"'
                    },
                },
            ]
        )

        self.mapper_kpd = map2.Mapper()
        self.mapper_joysticks = map2.Mapper()
        self.mapper_kpd_chord = map2.ChordMapper()
        self.mapper_kpd_out = map2.Mapper()

        def send_mouse(value):
            for node in self.chain_mouse[-1].next():
                node.send(value)

        self.current_loadout = 0

        def next_loadout():
            if self.current_loadout == 0:
                self.current_loadout = 1
            else:
                self.current_loadout = 0
            # self.mapper_kbd.send("{f" + str(self.current_loadout + 1) + "}")
            loudout_trigger = 1 if self.current_loadout == 0 else 3
            gear_trigger = 4 if self.current_loadout == 0 else 5
            self.mapper_kbd.send("{f" + str(loudout_trigger) + "}")
            time.sleep(0.1)
            self.mapper_kbd.send("{f" + str(gear_trigger) + "}")

        def map_axis(axis, mappings):
            current_action = None

            def fn(key, value):
                if key != axis:
                    return False
                nonlocal mappings, current_action
                for low, high, action_on, action_off in mappings:
                    if high >= value >= low:
                        if current_action == action_off:
                            return True
                        if current_action != None:
                            current_action()
                        current_action = action_off
                        action_on()
                        return True
                if current_action != None:
                    current_action()
                    current_action = None
                return True

            return fn

        def map_axis_relative(axis, **kwargs):
            current_axis = 0
            current_value = 0
            interval = None

            def start():
                nonlocal interval
                if interval != None:
                    return

                def fn():
                    nonlocal current_axis
                    if current_axis == -1:
                        kwargs["action_low"](5)
                    elif current_axis == 1:
                        kwargs["action_high"](5)
                    if interval != None:
                        v = abs(current_value - 128)
                        i = 10
                        if 0 <= v <= 40:
                            i = interp(v, [0, 40], [9, 3])
                        elif 40 <= v <= 90:
                            i = 1.3
                        elif 90 <= v:
                            i = interp(v, [90, 128], [1, 0.3])
                        # i = interp(abs(current_value - 128), [0, 128], [5, 0.3])
                        if axis == "RY":
                            i = i * 2
                        interval.setInterval(i)

                interval = setInterval(1, fn)

            def stop():
                nonlocal interval
                if interval == None:
                    return
                interval.cancel()
                interval = None

            def fn(key, value):
                # print(key, value, axis)
                nonlocal current_axis, current_value
                deadzone = kwargs.get("deadzone", 25)
                if key == axis:
                    current_value = value
                    if value < 128 - deadzone:
                        current_axis = -1
                        start()
                    elif value > 128 + deadzone:
                        current_axis = 1
                        start()
                    else:
                        current_axis = 0
                        stop()
                    return True

            return fn

        def send(value):
            return lambda *args: self.mapper_kpd.send_after(value)

        dpad_x_handler = map_axis(
            "abs_hat0x",
            [
                [-1, -1, send("{left down}"), send("{left up}")],
                [1, 1, send("{right down}"), send("{right up}")],
            ],
        )
        dpad_y_handler = map_axis(
            "abs_hat0y",
            [
                [-1, -1, send("{up down}"), send("{up up}")],
                [1, 1, send("{down down}"), send("{down up}")],
            ],
        )

        def fn(key, value):
            if dpad_x_handler(key, value):
                return
            if dpad_y_handler(key, value):
                return
            return True

        self.mapper_kpd.map_absolute(fn)

        def send(value):
            return lambda *args: self.mapper_kbd.send_after(value)

        deadzone_l = 20
        deadzone_r = 8
        x_handler = map_axis(
            "abs_x",
            [
                [0, 128 - deadzone_l, send("{a down}"), send("{a up}")],
                [128 + deadzone_l, 256, send("{d down}"), send("{d up}")],
            ],
        )
        y_handler = map_axis(
            "abs_y",
            [
                [0, 128 - deadzone_l, send("{w down}"), send("{w up}")],
                [128 + deadzone_l, 256, send("{s down}"), send("{s up}")],
            ],
        )
        rx_handler = map_axis_relative(
            "abs_rx",
            action_low=lambda v: send_mouse("{relative X -1}"),
            action_high=lambda v: send_mouse("{relative X 1}"),
            deadzone=deadzone_r,
        )
        ry_handler = map_axis_relative(
            "abs_ry",
            action_low=lambda v: send_mouse("{relative Y -1}"),
            action_high=lambda v: send_mouse("{relative Y 1}"),
            deadzone=deadzone_r,
        )

        def fn(key, value):
            if x_handler(key, value):
                return
            if y_handler(key, value):
                return
            if rx_handler(key, value):
                return
            if ry_handler(key, value):
                return
            return True

        self.mapper_joysticks.map_absolute(fn)

        def turn_camera(key, state):
            if state != "down":
                return
            send_mouse("{relative X 1550}")

        self.mapper_kpd.map_key("btn_tr", "u")
        self.mapper_kpd.map_key("btn_tr2", "y")
        self.mapper_kpd.map_key("btn_tl", "o")
        self.mapper_kpd.map_key("btn_tl2", "p")
        self.mapper_kpd.map_key("btn_west", "h")
        self.mapper_kpd.map_key("btn_south", "j")
        # self.mapper_kpd.map_key("btn_north", "k")
        self.mapper_kpd.map_key("btn_north", "`")
        self.mapper_kpd.map_key("btn_east", "l")
        self.mapper_kpd.map_key("btn_thumbl", "[")
        # self.mapper_kpd.map_key("btn_thumbr", "]")
        self.mapper_kpd.map("btn_thumbr", turn_camera)
        self.mapper_kpd.map_key("btn_start", ";")
        self.mapper_kpd.map_key("btn_select", "'")

        # self.mapper_kpd_chord.map(["down", "j"], "{f1}")
        self.mapper_kpd_chord.map(["y", "p"], lambda: next_loadout())

        self.mod_tl = map2.ModifierMapper("o")
        # self.mod_tl.map_key("o", "ctrl")
        self.mod_tl.map("o", lambda k, s: self.mapper_kbd.send("{ctrl " + s + "}"))

        # map keypad buttons to mouse buttons
        def fn(key, state):
            if state == "up":
                send_mouse("{btn_right up}{ctrl down}")
            if state == "down":
                send_mouse("{ctrl up}{btn_right down}")

        self.mod_tl.map("p", fn)

        def fn(key, state):
            if state == "up":
                send_mouse("{btn_left up}{ctrl down}")
            if state == "down":
                send_mouse("{ctrl up}{btn_left down}")

        self.mod_tl.map("l", fn)

        # map keypad buttons to esc
        def fn(key, state):
            if state == "up":
                self.mapper_kbd.send("{esc up}{ctrl down}")
            if state == "down":
                self.mapper_kbd.send("{ctrl up}{esc down}")

        self.mod_tl.map("j", fn)
        # TODO only start holding ctrl on combo

        self.mod_tr = map2.ModifierMapper("u")

        # macro player
        def fn(key, state):
            if state != "down":
                return
            self.mapper_kbd.send("{ctrl up}")

            def fn(kpd):
                with open("/home/shiro/macro1.macro", "r") as file:
                    lines = file.readlines()
                    for tokens in [line.split() for line in lines]:
                        if len(tokens) == 0:
                            continue
                        if tokens[0] == "sleep":
                            sleep(float(tokens[1]))
                            continue
                        if tokens[0] == "mouse":
                            send_mouse("{relative " + tokens[1] + " " + tokens[2] + "}")
                            continue
                        if tokens[0] == "key":
                            kpd.send("{" + tokens[1] + " " + tokens[2] + "}")
                            continue

            thread = Thread(target=fn, args=[self.mapper_kpd_out])
            thread.start()

        self.mapper_kbd.map("^o down", fn)

        def fn(key, state):
            if state != "down":
                return
            self.mapper_kbd.send("{shift up}")
            self.mapper_kpd_out.send("{space down}")
            self.mapper_kpd_out.send("{space up}")
            sleep(0.005)
            self.mapper_kpd_out.send("{p down}")
            self.mapper_kpd_out.send("{p up}")

        self.mod_tr.map("`", fn)

        # self.mod_tr.map_key("u", "shift")
        self.mod_tr.map("u", lambda k, s: self.mapper_kbd.send("{shift " + s + "}"))

        def fn(key, state):
            if key.startswith("btn"):
                return
            self.mapper_kbd.send("{{{} {}}}".format(key, state))

        self.mapper_kpd_out.map_fallback(fn)

        # dualsense edge bindings
        # try:
        #     from ...external.pydualsense.pydualsense import pydualsense
        #     self.ds = pydualsense()
        #     self.ds.init()
        #     def fn(map_fn):
        #         def fn(state):
        #             if state: state = "down"
        #             else: state = "up"
        #             out = map_fn(state)
        #             if out != None: self.mapper_kpd_out.send(out)
        #         return fn
        #     self.ds.l4_changed += fn(lambda s: "{space "+s+"}")
        #     self.ds.r4_changed += fn(lambda s: "{ctrl down}`{ctrl up}" if s == "down" else None)
        # except OSError:
        #     pass

        # debug = map2.Mapper()
        # def fn(*args):
        #     print("out:", args)
        #     return True
        # debug.map_fallback(fn)
        # self.mod_tr.link_to(debug)

        # get_ui_mode()
        map2.link(
            [
                self.reader_kpd,
                self.mapper_kpd,
                self.mod_tl,
                self.mod_tr,
                self.mapper_kpd_chord,
                self.mapper_joysticks,
                self.mapper_kpd_out,
            ]
        )

    def cleanup(self):
        self.reader_kpd.unlink_all()
        self.reader_kpd = None
        self.mapper_kpd_out.unlink_all()
        self.mapper_kpd_out = None
        # if self.ds: self.ds.close()
