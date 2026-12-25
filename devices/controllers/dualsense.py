"""Sony DualSense / DualSense Edge.

The Edge's paddles aren't evdev buttons; they're read from the controller's hidraw node
(vendored pydualsense) and injected into that controller's chain as the virtual keys
%paddle_top_left %paddle_top_right %paddle_bottom_left %paddle_bottom_right (pydualsense's
L4 R4 L5 R5). Apps map them like any key: `m.map_key("%paddle_top_left", "left_shift")`.

Each controller gets its own paddle reader paired through sysfs, so several controllers work.
"""

import logging
import threading

from lib.controllers import hidraw_for

log = logging.getLogger("mappings")

VENDOR = 0x054C
PRODUCTS = {0x0CE6: "DualSense", 0x0DF2: "DualSense Edge"}
EDGE = 0x0DF2
# pydualsense event name -> virtual key
PADDLES = {
    "l4": "%paddle_top_left",
    "r4": "%paddle_top_right",
    "l5": "%paddle_bottom_left",
    "r5": "%paddle_bottom_right",
}


# the gamepad node only (not the motion sensors / touchpad nodes)
FILTER = [{"vendor": VENDOR, "product": product, "kind": "joystick"} for product in PRODUCTS]


class Paddles:
    """Reads the paddles of one Edge from hidraw on a background thread."""

    def __init__(self, hidraw, send, name):
        self.hidraw = hidraw
        self.send = send
        self.name = name
        self.ds = None
        self._lock = threading.Lock()
        self._closed = False
        threading.Thread(target=self._open, name=f"{name} paddles", daemon=True).start()

    def _open(self):
        try:
            from vendor.pydualsense.pydualsense import pydualsense

            ds = pydualsense()
            ds.init(path=self.hidraw)
        except Exception as e:
            log.warning("%s: no paddles (%s): %s", self.name, self.hidraw, e)
            return
        for event, vkey in PADDLES.items():
            getattr(ds, f"{event}_changed").subscribe(self._handler(vkey))
        with self._lock:
            if self._closed:
                ds.close()
                return
            self.ds = ds
        log.debug("%s: paddles via %s", self.name, self.hidraw)

    def _handler(self, vkey):
        def fn(pressed):
            try:
                self.send("{%s %s}" % (vkey, "down" if pressed else "up"))
            except Exception:
                pass  # device gone / shutting down

        return fn

    def close(self):
        with self._lock:
            self._closed = True
            ds, self.ds = self.ds, None
        if ds is not None:
            threading.Thread(target=ds.close, daemon=True).start()


def attach(device):
    """Device extras, while an app has the controller (see lib.controllers)."""
    if device.product != EDGE:
        return None
    hidraw = hidraw_for(device)
    if hidraw is None:
        log.warning("%s: hidraw node not found, no paddles", device.path)
        return None
    return Paddles(hidraw, device.send, device.path)
