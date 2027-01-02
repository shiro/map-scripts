"""Builds the node graph shared by every host script and runs it.

Keyboard: device units -> router -> chord -> hyper -> space -> shift_space -> caps -> keys -> app -> text -> kbd writer
Mouse:    device units -> mouse watch -> mouse -+-> buttons/motion -> mouse writer
                                               +-> keys (incl. virtual keys) -> app
Gamepads: only read while the focused app takes them (see lib.controllers); their keyboard
          keys join at `app` too.

- `router` turns physical keys into the virtual layer keys %tab, %space and %caps; apps can move
  layers to other keys (app.workspace_switch_mods/hyper_mods, see lib.apps), so the layer nodes never need relinking.
- `chord` comes before the layers: sequences the layers type don't go through it, and a held
  layer key (a non-chord key) keeps chords from firing while a layer is in use.
- `hyper`, `space`, `shift_space`, `caps` are ModifierMappers triggered by those virtual keys.
- `keys` holds global key mappings, `app` is empty and belongs to the focused app.
- Every layer is snapshotted after the global mappings are set up; leaving an app restores them.
- `mouse_watch` is a pass-through the global layers can hook for a while (not an app layer), e.g.
  the caps layer watches clicks/scrolls while capslock is held.
"""

import logging
import os
import sys

import map2

from .kit import io as kit_io
from .kit import tasks

log = logging.getLogger("mappings")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _btn_or_axis(key, state):
    return key.startswith("btn_")


def _keys_and_vkeys(key, state):
    return not key.startswith("btn_")


def _drop(*_):
    return None


class Pipeline:
    """The shared nodes. Attributes are the layers apps get through `lib.apps.App`."""

    LAYERS = ("router", "chord", "hyper", "space", "shift_space", "caps", "keys", "app", "text", "mouse")

    def __init__(self, layout="us", kbd_ids=None):
        map2.default(layout=layout)

        self.kbd_out = map2.Writer(name="kbd out", capabilities={"keys": True}, **(kbd_ids or {}))
        self.mouse_out = map2.Writer(name="mouse out", capabilities={"rel": True, "buttons": True})
        try:
            self.text_out = map2.VirtualWriter()
        except map2.Error as e:
            log.warning("unicode typing unavailable: %s", e)
            self.text_out = None
        self.io = kit_io.Input(self.kbd_out, self.mouse_out, self.text_out)
        kit_io.set_default(self.io)

        self.router = map2.Mapper(name="router")
        self.chord = map2.ChordMapper(name="chord")
        self.hyper = map2.ModifierMapper("%tab", name="hyper")
        self.space = map2.ModifierMapper("%space", name="space")
        self.shift_space = map2.ModifierMapper("%shift_space", name="shift space")
        self.caps = map2.ModifierMapper("%caps", name="caps")
        self.keys = map2.Mapper(name="keys")
        self.app = map2.Mapper(name="app")
        self.text = map2.TextMapper(name="text")
        map2.link(
            [
                self.router, self.chord, self.hyper, self.space, self.shift_space, self.caps, self.keys, self.app,
                self.text, self.kbd_out,
            ]
        )

        # mouse: a watch point, one mapper for (app) mappings, then split buttons/motion from keys
        self.mouse_watch = map2.Mapper(name="mouse watch")
        self.mouse = map2.Mapper(name="mouse")
        mouse_buttons = map2.Mapper(name="mouse buttons")
        mouse_buttons.map_fallback(_btn_or_axis)
        mouse_keys = map2.Mapper(name="mouse keys")
        mouse_keys.map_fallback(_keys_and_vkeys)
        mouse_keys.map_relative(_drop)
        mouse_keys.map_absolute(_drop)
        map2.link([self.mouse_watch, self.mouse, mouse_buttons, self.mouse_out])
        map2.link([self.mouse, mouse_keys, self.app])
        self._splitters = (mouse_buttons, mouse_keys)

        self.base = None

    # entry points for device units
    @property
    def kbd_in(self):
        return self.router

    @property
    def mouse_in(self):
        return self.mouse_watch

    def layers(self):
        return {name: getattr(self, name) for name in self.LAYERS}

    def save_base(self):
        self.base = {name: node.snapshot() for name, node in self.layers().items()}

    def restore_base(self):
        for name, node in self.layers().items():
            node.snapshot(self.base[name])

    # output helpers
    def type_unicode(self, text):
        self.io.type_unicode(text)


class Runtime:
    def __init__(self, pipeline, units, apps, window):
        self.pipeline = pipeline
        self.units = units
        self.apps = apps
        self.window = window


def _setup_logging():
    if not logging.getLogger().handlers:
        # errors only by default (incl. map2's own logger); MAPPINGS_LOG=debug shows what happens
        level = os.environ.get("MAPPINGS_LOG", "error").upper()
        logging.basicConfig(level=level, format="%(levelname)s %(name)s: %(message)s", stream=sys.stderr)


def start(layout="us", on_start=(), apps=True, kbd_ids=None):
    """Create the pipeline, global layers, device units and per-app switching. Returns a Runtime.

    apps: True discovers apps/, a list of `lib.apps.Spec` uses those, False disables app switching.
    kbd_ids: ids of the output keyboard (map2.Writer's `bustype=`, `vendor=`, `product=`, ...).
    """
    _setup_logging()
    import layers
    from . import apps as app_mod
    from . import controllers
    from . import devices

    p = Pipeline(layout=layout, kbd_ids=kbd_ids)
    layers.setup(p)
    p.save_base()

    units = devices.load(p)
    controller_units = controllers.load_units()

    manager = None
    window = None
    if apps is not False:
        specs = app_mod.discover() if apps is True else list(apps)
        manager = app_mod.Manager(p, specs, controller_units, units)
        try:
            window = map2.Window()
            window.on("focus", manager.on_focus)
            window.on("blur", manager.on_blur)
        except map2.BackendUnavailable as e:
            log.warning("per-app mappings disabled: %s", e)

    @map2.on_shutdown
    def _stop():
        # devices are still grabbed and writers alive here: let the app release what it holds,
        # stop helper threads; map2 then releases every key still held and ungrabs.
        if manager is not None:
            manager.shutdown()
        tasks.cancel_all()

    for fn in on_start:
        try:
            fn()
        except Exception:
            log.exception("on_start hook %r failed", fn)

    return Runtime(p, units, manager, window)


def run(**kwargs):
    """`start()` then block until SIGINT/SIGTERM/SIGHUP or `map2.exit()`; cleanup happens at exit."""
    rt = start(**kwargs)
    log.debug("mappings running")
    sig = map2.wait()
    log.debug("stopping (%s)", sig)
    return rt
