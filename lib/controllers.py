"""Gamepads: regular device units, only taken while the focused app asks for them.

devices/controllers/*.py declare FILTER like any device (plus an optional `attach(device)` for
device extras: the DualSense Edge unit injects its back paddles as the virtual keys
%paddle_top_left %paddle_top_right %paddle_bottom_left %paddle_bottom_right). Games read the
real devices unless the focused app takes them, in setup(app):

    controllers = app.controllers()              # each gets a virtual clone; or map2.Writer
                                                 # options (capabilities=, device_name=), writer=False
    controllers.map_key("btn_tr", "btn_north")   # every controller, also ones plugged in later
    controllers.map_absolute(stick_keys("a", "d", "w", "s"))   # helpers keep state per controller
    r1 = controllers.add(map2.ModifierMapper, "btn_tr")         # one more node per controller,
    r1.map_key("btn_south", "f1")                               # linked after the previous ones

    @controllers.each                            # per controller, now and when plugged in later
    def _(controller):
        controller.map(...)                      # its first Mapper; controller[r1] its r1 node
        controller.device, controller.out        # its map2.Device and virtual controller

`for controller in controllers` / `for node in r1` go over the controllers connected right now
(they connect in the background, so in setup() use `each`).

Each controller has its own nodes and virtual device, so several controllers stay separate players:

    device -> mapper [-> added nodes] -+-> btn_* + axes -> its virtual controller
                                       +-> other keys    -> keyboard `app` layer

Everything is grabbed (once no button is held) while the app is focused and released after.
"""

import glob
import logging
import os
import re

import map2

from . import devices as dev_mod
from .kit import tasks

log = logging.getLogger("mappings")

# map2 mapping methods that are forwarded to every controller's node (and replayed on new ones)
FORWARDED = ("map", "map_key", "nop", "map_fallback", "map_click", "map_relative", "map_absolute")


def load_units():
    return [m for m in dev_mod.modules("controllers") if hasattr(m, "FILTER")]


class PerController:
    """A handler built once per controller (`make(controller)`), so its state isn't shared."""

    def __init__(self, make):
        self.make = make


def _resolve(args, controller):
    return [a.make(controller) if isinstance(a, PerController) else a for a in args]


class _Forward:
    """Mapping calls go to this node of every controller, now and when one connects later."""

    def __init__(self, controllers, index):
        self._controllers = controllers
        self._index = index
        self._calls = []

    def _replay(self, controller):
        for method, args in self._calls:
            getattr(controller.nodes[self._index], method)(*_resolve(args, controller))

    def __getattr__(self, method):
        if method not in FORWARDED:
            raise AttributeError(method)

        def call(*args):
            self._calls.append((method, args))
            for controller in self._controllers:
                getattr(controller.nodes[self._index], method)(*_resolve(args, controller))

        return call


class Nodes(_Forward):
    """One node per controller (from `controllers.add`); iterating gives the connected ones' nodes."""

    def __init__(self, controllers, index, cls, args, kwargs):
        super().__init__(controllers, index)
        self.cls, self.args, self.kwargs = cls, args, kwargs

    def __iter__(self):
        return iter([c.nodes[self._index] for c in self._controllers])


class Controller:
    """One taken controller. Mapping methods go to its first Mapper; `controller[nodes]` is its
    node of an `add()`ed group; `device`, `out` (virtual controller or None), `extras`."""

    def __init__(self, controllers, unit, device):
        self.device = device
        self.out = None
        self.extras = None
        name = f"{device.name or 'controller'} {device.path}"
        self.nodes = [map2.Mapper(name=name)]
        for group in controllers._groups:
            self.nodes.append(group.cls(*group.args, name=f"{name} {group.cls.__name__}", **group.kwargs))
        if controllers.writer:
            opts = {"name": f"{name} out", **controllers.writer_opts}
            if "capabilities" not in opts:
                opts.setdefault("clone_from", device)
            self.out = map2.Writer(**opts)

        device.link_to(self.nodes[0])
        if len(self.nodes) > 1:
            map2.link(self.nodes)
        last = self.nodes[-1]
        buttons = map2.Mapper(name=f"{name} buttons")  # btn_* and axes -> virtual controller
        buttons.map_fallback(lambda key, state: key.startswith("btn_"))
        keys = map2.Mapper(name=f"{name} keys")  # keyboard keys -> keyboard
        keys.map_fallback(lambda key, state: not key.startswith(("btn_", "%")))
        keys.map_relative(lambda *_: None)
        keys.map_absolute(lambda *_: None)
        if self.out is not None:
            map2.link([last, buttons, self.out])
        map2.link([last, keys, controllers.keyboard])

        attach = getattr(unit, "attach", None)
        if attach is not None:
            try:
                self.extras = attach(device)
            except Exception:
                log.exception("%s: attach() of %s failed", name, unit.__name__)

    def __getitem__(self, group):
        return self.nodes[group._index]

    def __getattr__(self, method):
        if method not in FORWARDED:
            raise AttributeError(method)
        node = self.nodes[0]
        return lambda *args: getattr(node, method)(*_resolve(args, self))

    def close(self):
        """Stop extras and remove the virtual controller.

        The nodes stay linked: releases of held buttons still flow through them as the device
        closes. The writer goes a moment later, once those arrived (it releases leftovers itself).
        """
        if self.extras is not None:
            try:
                self.extras.close()
            except Exception:
                log.exception("%s: closing extras failed", self.device.path)
            self.extras = None
        if self.out is not None:
            out, self.out = self.out, None
            tasks.after(300, out.close)


class Controllers(_Forward):
    """The controllers an app takes while focused (from `app.controllers()`); see the module doc."""

    def __init__(self, units, keyboard, writer=True, **writer_opts):
        super().__init__(self, 0)
        self.units = units
        self.keyboard = keyboard
        self.writer = writer
        self.writer_opts = writer_opts
        self.connected = {}
        self.readers = []
        self._groups = []
        self._each = []

    def __iter__(self):
        return iter(list(self.connected.values()))

    def __len__(self):
        return len(self.connected)

    def add(self, cls, *args, **kwargs):
        """One more node per controller, e.g. add(map2.ModifierMapper, "btn_tr"); returns `Nodes`."""
        if self.readers:
            raise RuntimeError("add nodes in setup(), before controllers connect")
        group = Nodes(self, len(self._groups) + 1, cls, args, kwargs)
        self._groups.append(group)
        return group

    def each(self, fn):
        """Call fn(controller) for every controller, connected now or later. Usable as a decorator."""
        self._each.append(fn)
        for controller in self:
            self._run(fn, controller)
        return fn

    def _run(self, fn, controller):
        try:
            fn(controller)
        except Exception:
            log.exception("controllers.each(%s) failed for %s", getattr(fn, "__name__", fn), controller.device.name)

    # lifecycle (App) ----------------------------------------------------------------------------
    def start(self):
        for unit in self.units:
            name = "controllers/" + unit.__name__.rsplit(".", 1)[-1]
            try:
                reader = map2.Reader(filter=unit.FILTER, name=name)
            except map2.Error:
                log.exception("can't open controllers of %s", name)
                continue
            reader.on_connect(lambda device, unit=unit: self._connect(unit, device))
            reader.on_disconnect(lambda device: self._drop(device))
            self.readers.append(reader)

    def _connect(self, unit, device):
        try:
            controller = Controller(self, unit, device)
            for forward in [self, *self._groups]:
                forward._replay(controller)
        except Exception:
            log.exception("can't set up controller %s", device.name)
            return False  # rejected: not grabbed, the game keeps reading it
        self.connected[device.source_id] = controller
        for fn in self._each:
            self._run(fn, controller)
        log.debug("taken %s (%s)", device.name, device.path)

    def _drop(self, device):
        controller = self.connected.pop(device.source_id, None)
        if controller is not None:
            controller.close()

    def close(self):
        for reader in self.readers:
            reader.close()  # releases held buttons through the chains, ungrabs
        self.readers = []
        connected, self.connected = self.connected, {}
        for controller in connected.values():
            controller.close()


# opt-in helpers (map_absolute handlers; nothing applies unless an app maps it) -------------------
def trigger(button, axis, pressed=255, released=0):
    """Key callback making a key act like an analog trigger: holds `button` and sets `axis`."""

    def cb(key, state):
        if state == "down":
            return "{%s down}{absolute %s %d}" % (button, axis, pressed)
        if state == "up":
            return "{%s up}{absolute %s %d}" % (button, axis, released)

    return cb


def axis_keys(axis, low_key, high_key, low, high):
    """map_absolute handler: hold `low_key` while `axis` <= low, `high_key` while >= high.

    Other axes are forwarded (True), so handlers combine with `first_of`.
    """

    def make(controller):
        held = [None]

        def handler(name, value):
            if name != axis:
                return True
            new = low_key if value <= low else high_key if value >= high else None
            old, held[0] = held[0], new
            if new == old:
                return None
            return ("{%s up}" % old if old else "") + ("{%s down}" % new if new else "")

        return handler

    return PerController(make)


def hat_keys(left="btn_dpad_left", right="btn_dpad_right", up="btn_dpad_up", down="btn_dpad_down"):
    """map_absolute handler: the hat (dpad axes) as keys; dpad buttons by default."""
    return first_of(axis_keys("abs_hat0x", left, right, -1, 1), axis_keys("abs_hat0y", up, down, -1, 1))


def stick_keys(left, right, up, down, stick="left", deadzone=20, center=128):
    """map_absolute handler: a stick as four keys, e.g. stick_keys("a", "d", "w", "s")."""
    x, y = _STICKS[stick]
    lo, hi = center - deadzone, center + deadzone
    return first_of(axis_keys(x, left, right, lo, hi), axis_keys(y, up, down, lo, hi))


def stick_mouse(move, stick="right", deadzone=8, center=128, interval=None):
    """map_absolute handler: a stick moves the mouse, faster the further it's pushed.

    `move(dx=, dy=)` does the moving (e.g. app.io.move); it steps 1 unit every `interval(offset)`
    ms (offset 0..128 from the center). Stops when the stick centers or the controller is released.
    """
    x, y = _STICKS[stick]
    interval = interval or stick_interval
    return PerController(
        lambda c: first_of(
            _StickAxis(c.device, x, lambda d: move(dx=d), deadzone, center, interval),
            _StickAxis(c.device, y, lambda d: move(dy=d), deadzone, center, interval),
        )
    )


def stick_interval(offset):
    """Default stick_mouse speed curve: ms between 1-unit steps for an offset 0..128."""
    if offset <= 40:
        return 9 - 6 * offset / 40  # 9 -> 3
    if offset <= 90:
        return 1.3
    return 1 - 0.7 * (offset - 90) / 38  # 1 -> 0.3


def first_of(*handlers):
    """Combine axis handlers: the first one not returning True decides."""
    if any(isinstance(h, PerController) for h in handlers):
        return PerController(lambda c: first_of(*_resolve(handlers, c)))

    def handler(axis, value):
        for h in handlers:
            r = h(axis, value)
            if r is not True:
                return r
        return True

    return handler


_STICKS = {"left": ("abs_x", "abs_y"), "right": ("abs_rx", "abs_ry")}


class _StickAxis:
    def __init__(self, device, axis, step, deadzone, center, interval):
        self.device, self.axis, self.step = device, axis, step
        self.deadzone, self.center, self.interval = deadzone, center, interval
        self.offset = 0
        self.timer = None

    def __call__(self, axis, value):
        if axis != self.axis:
            return True
        self.offset = value - self.center
        if abs(self.offset) > self.deadzone:
            if self.timer is None:
                self.timer = tasks.every(1, self.tick)
        else:
            self.stop()
        return None

    def tick(self):
        if not self.device.connected:  # unplugged, or released on blur
            self.stop()
            return
        self.step(1 if self.offset > 0 else -1)
        timer = self.timer
        if timer is not None:
            timer.interval = self.interval(abs(self.offset))

    def stop(self):
        timer, self.timer = self.timer, None
        if timer is not None:
            timer.cancel()


# hidraw pairing (used by controller units) --------------------------------------------------------
_HID_ID = re.compile(r"^[0-9A-F]{4}:[0-9A-F]{4}:[0-9A-F]{4}\.[0-9A-F]{4}$")


def hidraw_for(device):
    """/dev/hidrawN of the same HID device as an evdev Device (pairs extras with the right device)."""
    path = os.path.realpath(device.sys_path)
    while path and path != "/":
        if _HID_ID.match(os.path.basename(path)):
            nodes = sorted(glob.glob(os.path.join(path, "hidraw", "hidraw*")))
            return "/dev/" + os.path.basename(nodes[0]) if nodes else None
        path = os.path.dirname(path)
    return None
