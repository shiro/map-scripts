"""Shared fixtures: a map2 testing session per test and a fully started runtime on fake devices.

Only `map2.testing` (in-memory devices, virtual clock) is used: no real device is opened and no
uinput device is created.
"""

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
os.chdir(ROOT)

import pytest  # noqa: E402
from map2 import testing as t  # noqa: E402

GLOVE_LINKS = "/dev/input/by-id/usb-MoErgo_Glove80_Left-event-kbd /dev/input/by-path/pci-0-event-kbd"
KINESIS360 = "/dev/input/by-id/usb-Kinesis_Kinesis_Adv360_360555127546-if01-event-kbd"
LOGITECH_RECEIVER = "/dev/input/by-id/usb-Logitech_USB_Receiver-if02-event-mouse"
PROART = "/dev/input/by-id/usb-ITE_Tech._Inc._ITE_Device_8910_-event-mouse"
ASAHI = "/dev/input/by-path/platform-2a9b30000.input-event-kbd"


@pytest.fixture(autouse=True)
def map2_session():
    with t.session() as session:
        yield session


class Rig:
    """Everything a test needs: the Runtime plus helpers to type and read the writers."""

    def __init__(self, rt):
        self.rt = rt
        self.pipeline = rt.pipeline
        self.apps = rt.apps

    @property
    def kbd(self):
        return self.pipeline.kbd_out

    @property
    def mouse(self):
        return self.pipeline.mouse_out

    def unit(self, name):
        return next(u for u in self.rt.units if u.name == name)

    def out(self, dev, events, *, wait=0, writer=None):
        """Write `events` on `dev`, settle, optionally advance the clock, drain `writer` (kbd)."""
        dev.write(events)
        t.settle()
        if wait:
            t.advance(wait)
        return t.drain(writer if writer is not None else self.kbd)

    def run(self, dev, script, writer=None):
        """Script items: event strings or ints (ms to advance). Returns the writer output."""
        for item in script:
            if isinstance(item, int):
                t.advance(item)
            else:
                dev.write(item)
                t.settle()
        t.run_timers()
        return t.drain(writer if writer is not None else self.kbd)

    def focus(self, cls, title="", instance=""):
        t.focus(cls, title=title, instance=instance)
        t.settle()

    def blur(self):
        t.blur()
        t.settle()

    def app(self, name, setup=None, focus=True, **attrs):
        """Register a throwaway app (MATCH defaults to the class `name`) and focus it."""
        self.apps.specs.insert(0, spec_of(name, setup, **attrs))
        self.apps.specs.sort(key=lambda s: -s.priority)
        if focus:
            self.focus(name)
            assert self.apps.current is not None and self.apps.current.name == name
        return self.apps.current


def spec_of(name, setup=None, **attrs):
    """A `lib.apps.Spec` for an app module with these attributes (MATCH defaults to `name`)."""
    import types

    from lib.apps import Spec

    attrs.setdefault("MATCH", name)
    module = types.SimpleNamespace(**attrs)
    if setup is not None:
        module.setup = setup
    return Spec(name, module)


def make_rig(devices=(), apps=(), **kwargs):
    """Start the runtime on fake devices. No app from apps/ is loaded: tests add their own
    (`rig.app(...)`), so changing an app's bindings never breaks the suite."""
    from lib import runtime

    created = [t.add_device(name, **opts) for name, opts in devices]
    rt = runtime.start(apps=list(apps), **kwargs)
    t.settle()
    return Rig(rt), created


@pytest.fixture
def glove():
    """Rig with a Glove80 fake: returns (rig, device)."""
    rig, (dev,) = make_rig([("Glove80 Left", dict(path="/dev/input/event205", kind="keyboard", properties={"DEVLINKS": GLOVE_LINKS}))])
    return rig, dev


@pytest.fixture
def quef():
    """Rig with a Quefrency fake (plain layers: no remaps that matter to the global layout)."""
    rig, (dev,) = make_rig([("Keebio Quefrency Rev. 2", dict(path="/dev/input/event210", kind="keyboard"))])
    return rig, dev


@pytest.fixture
def logitech():
    """Rig with a quefrency keyboard and a logitech receiver mouse: returns (rig, kbd, mouse)."""
    rig, (kbd, mouse) = make_rig(
        [
            ("Keebio Quefrency Rev. 2", dict(path="/dev/input/event210", kind="keyboard")),
            ("Logitech USB Receiver", dict(path=os.path.realpath(LOGITECH_RECEIVER), kind="mouse")),
        ]
    )
    return rig, kbd, mouse
