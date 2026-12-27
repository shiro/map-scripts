"""A virtual relative mouse over uinput, without pointer acceleration.

The game locks the pointer and draws its own cursor from raw relative motion, one unit per physical
pixel: absolute devices and compositor warps move the system cursor but not the game's. Its own
device (not the mappings' mouse) so acceleration can be turned off for it alone.
"""

import fcntl
import os
import struct
import threading

from lib.kit import hypr

NAME = "arknights-touch-pointer"
EV_SYN, EV_KEY, EV_REL = 0, 1, 2
REL_X, REL_Y = 0, 1
BTN_LEFT = 0x110
UI_SET_EVBIT, UI_SET_KEYBIT, UI_SET_RELBIT = 0x40045564, 0x40045565, 0x40045566
UI_DEV_SETUP, UI_DEV_CREATE, UI_DEV_DESTROY = 0x405C5503, 0x5501, 0x5502


class Pointer(object):
    def __init__(self):
        self.lock = threading.Lock()
        self.fd = os.open("/dev/uinput", os.O_WRONLY)
        for request, value in (
            (UI_SET_EVBIT, EV_KEY),
            (UI_SET_EVBIT, EV_REL),
            (UI_SET_KEYBIT, BTN_LEFT),
            (UI_SET_RELBIT, REL_X),
            (UI_SET_RELBIT, REL_Y),
        ):
            fcntl.ioctl(self.fd, request, value)
        fcntl.ioctl(self.fd, UI_DEV_SETUP, struct.pack("4H80sI", 0x06, 1, 2, 1, NAME.encode(), 0))
        fcntl.ioctl(self.fd, UI_DEV_CREATE)
        hypr.hyprctl("eval", 'hl.device({ name = "%s", accel_profile = "flat", sensitivity = 0 })' % NAME, json=False)

    def _send(self, *events):
        with self.lock:
            if self.fd is None:
                return
            for event in (*events, (EV_SYN, 0, 0)):
                os.write(self.fd, struct.pack("llHHi", 0, 0, *event))

    def move(self, dx, dy):
        self._send((EV_REL, REL_X, dx), (EV_REL, REL_Y, dy))

    def button(self, down):
        self._send((EV_KEY, BTN_LEFT, int(down)))

    def close(self):
        with self.lock:
            if self.fd is not None:
                fcntl.ioctl(self.fd, UI_DEV_DESTROY)
                os.close(self.fd)
                self.fd = None
