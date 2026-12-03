import map2
import re
import time

kpd_filters = [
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


class app(object):
    name = "final_fantasy_xiv"

    def focus(window_info):
        return window_info.get("title") == "FINAL FANTASY XIV"

    def __init__(self, **kwargs):
        self.chain_kbd = kwargs["kbd_chain"]
        self.chain_mouse = kwargs["mouse_chain"]

        self.ds = None
        self.mapper_kbd = map2.Mapper()
        self.chain_kbd[-1].insert_after(self.mapper_kbd)

        self.reader_kpd = map2.Reader(filters=kpd_filters)
        self.mapper_kpd = map2.Mapper()
        self.mapper_kpd_mod_tr = map2.ModifierMapper("btn_tr")
        self.mapper_kpd_keyboard_proxy = map2.Mapper()

        # keypad_fd = self.reader_kpd.devices[0]["path"]
        # self.writer_kpd = map2.Writer(
        #     clone_from=keypad_fd, device_name="Virtual Controller"
        # )

        self.writer_kpd = map2.Writer(
            name="virtual-controller",
            capabilities={
                "buttons": True,
                "abs": {
                    # map joysticks to [0..255]
                    "X": {"value": 128, "min": 0, "max": 255},
                    "Y": {"value": 128, "min": 0, "max": 255},
                    "RX": {"value": 128, "min": 0, "max": 255},
                    "RY": {"value": 128, "min": 0, "max": 255},
                    # map dpad to [-1..1]
                    "hat0X": {"value": 0, "min": -1, "max": 1},
                    "hat0Y": {"value": 0, "min": -1, "max": 1},
                },
            },
        )

        map2.link(
            [
                self.reader_kpd,
                self.mapper_kpd_mod_tr,
                self.mapper_kpd,
                self.mapper_kpd_keyboard_proxy,
                self.writer_kpd,
            ]
        )

        def send(value):
            return lambda *args: self.reader_kpd.send(value)

        dpad_x_handler = map_axis(
            "abs_hat0x",
            [
                [-1, -1, send("{btn_dpad_left down}"), send("{btn_dpad_left up}")],
                [1, 1, send("{btn_dpad_right down}"), send("{btn_dpad_right up}")],
            ],
        )
        dpad_y_handler = map_axis(
            "abs_hat0y",
            [
                [-1, -1, send("{btn_dpad_up down}"), send("{btn_dpad_up up}")],
                [1, 1, send("{btn_dpad_down down}"), send("{btn_dpad_down up}")],
            ],
        )

        def fn(key, value):
            if dpad_x_handler(key, value):
                return
            if dpad_y_handler(key, value):
                return
            return True

        self.mapper_kpd.map_absolute(fn)

        def fn(key, state):
            if key.startswith("btn"):
                return True

            self.mapper_kbd.send("{{{} {}}}".format(key, state))
            return

        self.mapper_kpd_keyboard_proxy.map_fallback(fn)

        button_mappings = [
            ("btn_dpad_up", "1"),
            ("btn_dpad_right", "2"),
            ("btn_dpad_down", "3"),
            ("btn_dpad_left", "4"),
            ("btn_north", "5"),
            ("btn_east", "6"),
            ("btn_south", "7"),
            ("btn_west", "8"),
            ("btn_tl", "9"),
            ("btn_tr", "0"),
            ("btn_tl2", "-"),
            ("btn_tr2", "="),
        ]
        for mods in ["!", "^", "#", "!^", "!#", "^#"]:
            for left, right in button_mappings:
                self.mapper_kpd.map_key(f"{mods}{left}", f"{mods}{right}")

        self.mapper_kpd.map_key("btn_tr2", "tab")

        for mods in ["", "!", "^", "#", "!#", "^#"]:
            for i, btn in enumerate(
                [
                    "btn_dpad_up",
                    "btn_dpad_right",
                    "btn_dpad_down",
                    "btn_dpad_left",
                    "btn_north",
                    "btn_east",
                    "btn_south",
                    "btn_west",
                ]
            ):
                self.mapper_kpd_mod_tr.map_key(f"{mods}{btn}", f"{mods}f{i+1}")

        def fn(*args):
            self.mapper_kpd.send("{btn_tr down}")
            time.sleep(0.05)
            self.mapper_kpd.send("{btn_tr up}")

        self.mapper_kpd_mod_tr.map_click(fn)

        try:
            from ..external.pydualsense.pydualsense import pydualsense

            self.ds = pydualsense()
            self.ds.init()

            def fn(map_fn):
                def fn(state):
                    if state:
                        state = "down"
                    else:
                        state = "up"
                    out = map_fn(state)
                    if out != None:
                        self.reader_kpd.send(out)

                return fn

            self.ds.l4_changed += fn(lambda s: "{shift " + s + "}")
            self.ds.r4_changed += fn(lambda s: "{meta " + s + "}")
            self.ds.l5_changed += fn(lambda s: "{alt " + s + "}")
            self.ds.r5_changed += fn(lambda s: "{ctrl " + s + "}")
        except OSError as e:
            print(f"dualsense hidapi error: {e}")

    def cleanup(self):
        self.reader_kpd.unlink_all()
        self.reader_kpd = None
        self.mapper_kpd_mod_tr.unlink_all()
        self.mapper_kpd_mod_tr = None
        self.mapper_kpd_keyboard_proxy.unlink_all()
        self.mapper_kpd_keyboard_proxy = None
        self.writer_kpd.unlink_from_all()
        self.writer_kpd = None
        if self.ds:
            self.ds.close()
            self.ds = None
