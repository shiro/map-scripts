"""Per-application mappings: every apps/<name>/ package is an app.

    # apps/browser/__init__.py
    MATCH = {"class": ("firefox", "chromium")}

    def setup(app):
        app.workspace_switch_mods("]")  # optional: space layer on "]", see App
        app.hyper_mods(None)            # optional: tab is just tab
        app.space.map("i", combo("^+tab"))
        app.mouse.map_key("%mouse2", "^t")

Module attributes:
    MATCH     which windows: "kitty" (class), {"class"/"title"/"instance": str | regex | tuple},
              a callable(window) -> bool, or a list of those (any). Titles are compared stripped.
    PRIORITY  higher wins when several apps match (default 0; ties: directory name order).
    setup     setup(app) -> None, called on focus with an `App`.

Everything an app does through `App` is undone when its window loses focus: layer mappings are
restored from the base snapshots, tasks/timers stopped, held keys released, controllers given
back, `app.defer()` callbacks run. Heavy imports (cv2, ...) belong inside setup() or submodules
so loading the app list stays fast.
"""

import glob
import importlib
import logging
import os
import re
import threading

from . import controllers as ctl
from . import keys as keys_mod
from .kit import tasks

log = logging.getLogger("mappings")

APPS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "apps")


# matching -----------------------------------------------------------------------------------------
def _match_value(expected, actual):
    if isinstance(expected, re.Pattern):
        return expected.search(actual) is not None
    if isinstance(expected, (tuple, list, set, frozenset)):
        return any(_match_value(e, actual) for e in expected)
    return expected == actual


def matches(spec, window):
    if spec is None:
        return False
    if callable(spec):
        return bool(spec(window))
    if isinstance(spec, list):
        return any(matches(s, window) for s in spec)
    if isinstance(spec, (str, re.Pattern, tuple, set, frozenset)):
        spec = {"class": spec}
    for field, expected in spec.items():
        actual = (window.get(field) or "").strip()
        if not _match_value(expected, actual):
            return False
    return True


class Spec:
    """One apps/<name> package."""

    def __init__(self, name, module):
        self.name = name
        self.module = module
        self.match = getattr(module, "MATCH", None)
        self.priority = getattr(module, "PRIORITY", 0)
        self.setup = getattr(module, "setup", None)

    def matches(self, window):
        try:
            return matches(self.match, window)
        except Exception:
            log.exception("MATCH of app %s failed", self.name)
            return False

    def __repr__(self):
        return f"<app {self.name}>"


def discover(apps_dir=APPS_DIR, package="apps"):
    specs = []
    for init in sorted(glob.glob(os.path.join(apps_dir, "*", "__init__.py"))):
        name = os.path.basename(os.path.dirname(init))
        if name.startswith(("_", ".")):
            continue
        try:
            module = importlib.import_module(f"{package}.{name}")
        except Exception:
            log.exception("can't load app %s", name)
            continue
        spec = Spec(name, module)
        if spec.match is None:
            log.error("app %s has no MATCH, ignored", name)
            continue
        specs.append(spec)
    specs.sort(key=lambda s: -s.priority)  # stable: name order within a priority
    log.debug("apps: %s", ", ".join(s.name for s in specs))
    return specs


# layer -> (default key, virtual key the router sends, whether a tap types the key itself)
LAYER_TRIGGERS = {
    "hyper": ("tab", "%tab", True),
    "space": ("space", "%space", True),
    "caps": ("capslock", "%caps", False),  # tap is esc wherever the layer sits
}


# the object apps get ------------------------------------------------------------------------------
class App:
    """Handed to `setup(app)`. Layers are the shared nodes (restored on blur):

    router  physical key -> layer key routing (tab -> %tab, space -> %space, capslock -> %caps)
    hyper   tab layer (ModifierMapper)          space  space layer (ModifierMapper)
    chord   ChordMapper                         caps   capslock layer (ModifierMapper)
    keys    global keys (Mapper)                kbd    the app's own keyboard Mapper (empty)
    text    TextMapper                          mouse  mouse Mapper (%mouse1.. side buttons, btn_*)

    output_keyboard, output_mouse are the output map2 Writers (see `lib.keys.write_into`), io is a
    `lib.kit.io.Input` for synthetic input, window the focused window dict.
    """

    def __init__(self, pipeline, spec, window, controller_units, device_units=()):
        self.name = spec.name
        self.spec = spec
        self.window = window
        self.io = pipeline.io
        self.output_keyboard = pipeline.kbd_out
        self.output_mouse = pipeline.mouse_out
        self._pipeline = pipeline
        self._units = controller_units
        self._device_units = device_units
        self._devices = []
        self._group = tasks.Group()
        self._defers = []
        self._held = []
        self._controllers = []
        for name, node in pipeline.layers().items():
            setattr(self, "kbd" if name == "app" else name, node)

    # layers ------------------------------------------------------------------------------------
    def workspace_switch_mods(self, key):
        """Hold the space layer (workspaces, hjkl arrows, backspace, delete, enter) with `key` instead of
        space: `app.workspace_switch_mods("alt")`. Space becomes a plain key (no tap-on-release
        delay), tapping `key` types it; None turns the layer off."""
        self.layer_key("space", key)

    def hyper_mods(self, key):
        """Hold the hyper layer (key -> alt+meta+shift+key, Hyprland binds) with `key` instead of
        tab: `app.hyper_mods("f20")`. Tab becomes a plain key, tapping `key` types it; None turns
        the layer off (tab is just tab)."""
        self.layer_key("hyper", key)

    def layer_key(self, layer, key):
        """Hold `layer` ("hyper", "space", "caps") with `key` instead of its default key (which
        becomes a plain key); None turns the layer off. Tapping the new key types it (caps: esc)."""
        default, vkey, tap_types_key = LAYER_TRIGGERS[layer]
        self.plain(default)
        if key is None:
            return
        self.router.map_key(key, vkey)
        if tap_types_key:
            getattr(self, layer).map_click(keys_mod.token(key))

    def plain(self, *keys):
        """Keys the router passes through unchanged (no layer on them)."""
        for key in keys:
            self.router.map_key(key, key)
            if key == "space":
                self.router.map_key("+space", "+space")  # shift+space has its own layer key

    def press(self, key):
        """Hold a key or virtual modifier ("&gw2") on the app layer until release() or blur."""
        self.kbd.press(key)
        self._held.append(key)

    def release(self, key):
        if key in self._held:
            self._held.remove(key)
        self.kbd.release(key)

    # devices -----------------------------------------------------------------------------------
    def device(self, unit):
        """Overrides on one device's own mapper (a devices/ file), on top of its setup():

            from devices.keyboards import kinesis_advantage360 as kinesis
            app.device(kinesis).map("*backspace", write_into(app.output_keyboard, "space"))

        `unit` is the device module or its name ("keyboards/kinesis_advantage360"). Calls are
        map2 Mapper calls (map, map_key, nop, ...); they apply now if the device is connected,
        else when it connects while the app is focused. Undone on blur.
        """
        name = unit if isinstance(unit, str) else unit.__name__.removeprefix("devices.").replace(".", "/")
        found = next((u for u in self._device_units if u.name == name), None)
        if found is None:
            raise ValueError(f"no device unit {name!r}")
        if getattr(found.module, "setup", None) is None:
            raise ValueError(f"device unit {name!r} has no setup(), so no mapper to override")
        overrides = DeviceOverrides(found)
        self._devices.append(overrides)
        return overrides

    # resources ---------------------------------------------------------------------------------
    def controllers(self, writer=True, **writer_opts):
        """Take every gamepad while focused; returns `lib.controllers.Controllers`.

        Each gets a virtual controller: a clone by default, or map2.Writer options
        (`capabilities=`, `device_name=`); `writer=False` for none.
        """
        controllers = ctl.Controllers(self._units, self._pipeline.app, writer=writer, **writer_opts)
        self._controllers.append(controllers)
        return controllers

    def worker(self, argv, **kwargs):
        """An out-of-process library (own interpreter/deps), closed on blur; see lib.kit.worker."""
        from .kit.worker import Worker

        w = Worker(argv, input=self.io, **kwargs)
        self.defer(w.close)
        return w

    def task(self, fn, *args, **kwargs):
        """Run fn on a background Task, cancelled on blur."""
        return self._group.task(fn, *args, **kwargs)

    def every(self, ms, fn):
        return self._group.every(ms, fn)

    def after(self, ms, fn):
        return self._group.after(ms, fn)

    def defer(self, fn):
        """Run fn() when the app loses focus (in reverse order of registration)."""
        self._defers.append(fn)
        return fn

    def notify(self, msg):
        from .kit.notify import notify

        notify(msg, title=self.name)

    # lifecycle (Manager) -----------------------------------------------------------------------
    def _start(self):
        for controllers in self._controllers:
            controllers.start()

    def _close(self):
        self._group.cancel()
        for overrides in self._devices:
            try:
                overrides._close()
            except Exception:
                log.exception("%s: restoring %s failed", self.name, overrides.unit.name)
        self._devices = []
        for key in reversed(self._held):
            try:
                self.kbd.release(key)
            except Exception:
                pass
        self._held = []
        for controllers in self._controllers:
            try:
                controllers.close()
            except Exception:
                log.exception("%s: releasing controllers failed", self.name)
        self._controllers = []
        for fn in reversed(self._defers):
            try:
                fn()
            except Exception:
                log.exception("%s: cleanup %r failed", self.name, fn)
        self._defers = []


class DeviceOverrides:
    """Mapper calls for one device unit: applied to its mapper (now or once it's built) and
    undone by restoring the snapshot taken after the device file's setup()."""

    def __init__(self, unit):
        self.unit = unit
        self._calls = []
        unit.on_build.append(self._replay)

    def __getattr__(self, method):
        if method.startswith("_"):
            raise AttributeError(method)

        def call(*args, **kwargs):
            self._calls.append((method, args, kwargs))
            if self.unit.mapper is not None:
                return getattr(self.unit.mapper, method)(*args, **kwargs)

        return call

    def _replay(self, mapper):
        for method, args, kwargs in self._calls:
            getattr(mapper, method)(*args, **kwargs)

    def _close(self):
        if self._replay in self.unit.on_build:
            self.unit.on_build.remove(self._replay)
        if self.unit.mapper is not None and self.unit.base is not None:
            self.unit.mapper.snapshot(self.unit.base)


class Manager:
    """Activates the first matching app on focus, deactivates on blur/other window."""

    def __init__(self, pipeline, specs, controller_units, device_units=()):
        self.pipeline = pipeline
        self.specs = specs
        self.units = controller_units
        self.device_units = device_units
        self.current = None
        self._lock = threading.RLock()
        self._closed = False

    def find(self, window):
        return next((s for s in self.specs if s.matches(window)), None)

    def on_focus(self, window):
        with self._lock:
            if self._closed:
                return
            spec = self.find(window)
            if self.current is not None and spec is self.current.spec:
                self.current.window = window
                return
            self.deactivate()
            if spec is not None:
                self.activate(spec, window)

    def on_blur(self, window):
        with self._lock:
            self.deactivate()

    def activate(self, spec, window):
        app = App(self.pipeline, spec, window, self.units, self.device_units)
        self.current = app
        log.debug("app %s (%s - %s)", spec.name, window.get("class"), (window.get("title") or "").strip())
        try:
            if spec.setup is not None:
                spec.setup(app)
            app._start()
        except Exception:
            log.exception("setup of app %s failed", spec.name)
            self.deactivate()

    def deactivate(self):
        app, self.current = self.current, None
        if app is None:
            return
        log.debug("app %s off", app.name)
        app._close()
        self.pipeline.restore_base()

    def shutdown(self):
        with self._lock:
            self._closed = True
            self.deactivate()
