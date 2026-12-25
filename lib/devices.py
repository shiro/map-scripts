"""Device units: one file per keyboard/mouse in devices/keyboards and devices/mice.

A unit file is cheap to import and only declares things:

    FILTER = {"name": re.compile("Kinesis"), "kind": "keyboard"}   # map2's Reader(filter=...)

    def setup(m):                                # optional: m is the unit's map2.Mapper
        m.map_key("*esc", "capslock")            # "*": also with modifiers held (they stay on)
        m.map_key("*up", "[")                    # so shift+up types {
        m.nop("insert")

    GRAB = True                                  # optional (default True)

A unit can cover several devices, e.g. the two halves of a split keyboard: make FILTER match
both (one regex, or a list of filters). They share one Reader and one mapper, so modifiers
held on one half apply to keys on the other, and a half that connects later joins in:

    FILTER = [{"name": "Corne Left"}, {"name": "Corne Right"}]

Every unit gets a Reader right away (it only watches until a matching device shows up). The
normalizing Mapper and `setup()` run on the first connect, so unplugged devices cost nothing.
Devices are grabbed once none of their keys is held (map2's default), so keys held while the
script starts can't get stuck.
"""

import glob
import importlib
import logging
import os

import map2

log = logging.getLogger("mappings")

DEVICES_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "devices")


def modules(kind):
    """Import every devices/<kind>/*.py (sorted, files starting with "_" skipped)."""
    out = []
    for path in sorted(glob.glob(os.path.join(DEVICES_DIR, kind, "*.py"))):
        name = os.path.basename(path)[:-3]
        if name.startswith("_"):
            continue
        try:
            out.append(importlib.import_module(f"devices.{kind}.{name}"))
        except Exception:
            log.exception("can't load device unit devices/%s/%s.py", kind, name)
    return out


class Unit:
    """A Reader for one unit file, linked to `target` through the unit's mapper (built lazily)."""

    def __init__(self, module, target, kind):
        self.module = module
        self.target = target
        self.name = f"{kind}/{module.__name__.rsplit('.', 1)[-1]}"
        self.mapper = None
        self.base = None  # snapshot of the mapper right after setup(); apps restore it on blur
        self.on_build = []  # fn(mapper), called once the mapper is built (apps waiting for it)
        self.linked = False
        self.reader = map2.Reader(filter=module.FILTER, name=self.name, grab=getattr(module, "GRAB", True))
        self.reader.on_connect(self._on_connect)
        self.reader.on_disconnect(self._on_disconnect)

    def _build(self):
        setup = getattr(self.module, "setup", None)
        if setup is None:
            map2.link([self.reader, self.target])
            return
        self.mapper = map2.Mapper(name=self.name)
        try:
            setup(self.mapper)
        except Exception:
            # never leave a grabbed device unlinked: fall back to the raw keys
            log.exception("setup() of %s failed, using the device unmapped", self.name)
            self.mapper.clear_mappings()
        self.base = self.mapper.snapshot()
        for fn in list(self.on_build):
            try:
                fn(self.mapper)
            except Exception:
                log.exception("%s: applying app overrides failed", self.name)
        map2.link([self.reader, self.mapper, self.target])

    def _on_connect(self, device):
        log.debug("%s: connected %s (%s)", self.name, device.name, device.path)
        if not self.linked:
            self.linked = True
            self._build()
        hook = getattr(self.module, "on_connect", None)
        if hook is not None:
            try:
                hook(device)
            except Exception:
                log.exception("on_connect of %s failed", self.name)

    def _on_disconnect(self, device):
        log.debug("%s: disconnected %s", self.name, device.name)


def load(pipeline):
    """Create a Unit for every keyboard and mouse file."""
    units = []
    for kind, target in (("keyboards", pipeline.kbd_in), ("mice", pipeline.mouse_in)):
        for module in modules(kind):
            if not hasattr(module, "FILTER"):
                log.error("devices/%s/%s has no FILTER", kind, module.__name__)
                continue
            try:
                units.append(Unit(module, target, kind))
            except map2.Error:
                log.exception("can't open devices for %s", module.__name__)
    return units
