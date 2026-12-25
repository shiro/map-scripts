"""Gamepad -> keyboard + mouse (no virtual controller).

    buttons   -> keys (BUTTONS), dpad -> arrows, R3 -> turn the camera
    "o" (L1)  held: ctrl; with it p/l/j -> right/left mouse button, esc (without ctrl)
    "u" (R1)  held: shift; with it ` -> space, p
    y+p       (R2+L2) next loadout
    sticks    left -> wasd, right -> mouse
"""

import map2

from lib.controllers import first_of, hat_keys, stick_keys, stick_mouse
from lib.keys import edge
from lib.kit import tasks

BUTTONS = {
    "btn_tr": "u",
    "btn_tr2": "y",
    "btn_tl": "o",
    "btn_tl2": "p",
    "btn_west": "h",
    "btn_south": "j",
    "btn_north": "`",
    "btn_east": "l",
    "btn_thumbl": "[",
    "btn_start": ";",
    "btn_select": "'",
}
TURN_CAMERA = 1550  # mouse units for R3


def setup(app):
    io = app.io
    loadout = [0]

    def spawn(fn):
        """Callback starting fn() as a task (it sleeps) on key down."""
        return edge(lambda: app.task(fn))

    def jump_p():
        io.release("left_shift")
        io.tap("space")
        tasks.sleep(0.005)
        io.tap("p")

    def next_loadout():
        loadout[0] ^= 1
        io.tap("f1" if loadout[0] == 0 else "f3")
        tasks.sleep(0.1)
        io.tap("f4" if loadout[0] == 0 else "f5")

    controllers = app.controllers(writer=False)
    for button, key in BUTTONS.items():
        controllers.map_key(button, key)
    controllers.map("btn_thumbr", edge(lambda: io.move(TURN_CAMERA)))
    controllers.map_absolute(hat_keys("left", "right", "up", "down"))

    # L1 held: ctrl, except while p/l/j are held (state per controller, see below)
    o = controllers.add(map2.ModifierMapper, "o")

    # R1 held: shift
    u = controllers.add(map2.ModifierMapper, "u")
    u.map("u down", "{left_shift down}")
    u.map("u up", "{left_shift up}")
    u.map("`", spawn(jump_p))

    chord = controllers.add(map2.ChordMapper)
    chord.map(["y", "p"], spawn(next_loadout))  # chord callbacks run once, with "down"

    sticks = controllers.add(map2.Mapper)
    sticks.map_absolute(first_of(stick_keys("a", "d", "w", "s"), stick_mouse(io.move)))

    @controllers.each
    def l1_ctrl(controller):
        o_held = [False]

        def ctrl(down):
            def cb():
                o_held[0] = down
                return "{left_ctrl %s}" % ("down" if down else "up")

            return cb

        def without_ctrl(press, release):
            def cb(key, state):
                if state == "down":
                    io.release("left_ctrl")
                    press()
                elif state == "up":
                    release()
                    if o_held[0]:
                        io.press("left_ctrl")

            return cb

        node = controller[o]
        node.map("o down", ctrl(True))
        node.map("o up", ctrl(False))
        node.map("p", without_ctrl(lambda: io.mouse_down("right"), lambda: io.mouse_up("right")))
        node.map("l", without_ctrl(lambda: io.mouse_down("left"), lambda: io.mouse_up("left")))
        node.map("j", without_ctrl(lambda: io.press("esc"), lambda: io.release("esc")))
