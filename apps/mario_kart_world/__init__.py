"""Mario Kart World (recomp).

The game must run with SDL_JOYSTICK_HIDAPI=0, otherwise it reads the controller through hidraw
and never sees the remapped virtual one.
"""

from lib.controllers import trigger

MATCH = "mkw-recomp"


def setup(app):
    controllers = app.controllers()  # each controller gets its own virtual clone
    controllers.map_key("btn_tr", "btn_north")  # R1 -> triangle
    # lower back paddles -> analog triggers (SDL reads the axes, so drive button + axis)
    controllers.map("%paddle_bottom_right", trigger("btn_tr2", "RZ"))
    controllers.map("%paddle_bottom_left", trigger("btn_tl2", "Z"))
