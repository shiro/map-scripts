"""Final Fantasy XIV: controller buttons + back paddles -> keyboard hotbars.

Paddles are keyboard modifiers (top left shift, top right meta, bottom left alt, bottom right
ctrl); with alt/ctrl/meta held the buttons type 1-0, -, =; with R1 held dpad/face buttons are f1-f8.
"""

import map2

from lib.controllers import hat_keys

MATCH = {"title": "FINAL FANTASY XIV"}

CONTROLLER = {
    "buttons": True,
    "abs": {
        # sticks [0..255], dpad [-1..1]
        "X": {"value": 128, "min": 0, "max": 255},
        "Y": {"value": 128, "min": 0, "max": 255},
        "RX": {"value": 128, "min": 0, "max": 255},
        "RY": {"value": 128, "min": 0, "max": 255},
        "HAT0X": {"value": 0, "min": -1, "max": 1},
        "HAT0Y": {"value": 0, "min": -1, "max": 1},
    },
}

DPAD_FACE = [
    "btn_dpad_up", "btn_dpad_right", "btn_dpad_down", "btn_dpad_left",
    "btn_north", "btn_east", "btn_south", "btn_west",
]
HOTBAR = dict(zip(DPAD_FACE + ["btn_tl", "btn_tr", "btn_tl2", "btn_tr2"], "1234567890-="))


def setup(app):
    controllers = app.controllers(capabilities=CONTROLLER, device_name="Virtual Controller")
    controllers.map_absolute(hat_keys())  # the dpad is a hat: make it buttons

    # paddles -> keyboard modifiers
    controllers.map_key("%paddle_top_left", "left_shift")
    controllers.map_key("%paddle_top_right", "left_meta")
    controllers.map_key("%paddle_bottom_left", "left_alt")
    controllers.map_key("%paddle_bottom_right", "left_ctrl")

    # R1 held: dpad/face -> f1..f8 (a tap of R1 alone is still R1)
    r1 = controllers.add(map2.ModifierMapper, "btn_tr")
    for mods in ["", "!", "^", "#", "!#", "^#"]:
        for i, btn in enumerate(DPAD_FACE, 1):
            r1.map_key(f"{mods}{btn}", f"{mods}f{i}")

    # with modifiers: hotbar keys
    bar = controllers.add(map2.Mapper)
    for mods in ["!", "^", "#", "!^", "!#", "^#"]:
        for btn, key in HOTBAR.items():
            bar.map_key(f"{mods}{btn}", f"{mods}{key}")
    bar.map_key("btn_tr2", "tab")
