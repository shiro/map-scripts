import time
import threading
from .util import * 


intervals = {}
MouseOut = None

def mouse_ctrl(key, state, axis, multiplier):
    def fn():
        if state == 0:
            if key in intervals:
                intervals.pop(key).cancel()
            return

        def send():
            global MouseOut
            value = 2 * multiplier
            MouseOut.send("{{relative {} {}}}".format(axis, value))

        send()
        intervals[key] = setInterval(5, send)
    return fn


def init(mouse_out):
    global MouseOut
    MouseOut = mouse_out


def map_move_mouse(mapper, key, direction, speed):
    axis = "X"
    if direction == "up" or direction == "down":
        axis = "Y"
    if direction == "left" or direction == "up":
        speed = speed * -1

    mapper.map(key+" up",   mouse_ctrl(direction, 0, axis, speed))
    mapper.map(key+" down", mouse_ctrl(direction, 1, axis, speed))
    mapper.nop(key+" repeat")
