"""map2.shutdown(): the on_shutdown hook of lib.runtime and the release of held keys."""

import map2
from map2 import testing as t

from conftest import spec_of


def test_shutdown_releases_keys_held_through_the_layers(quef):
    rig, dev = quef
    dev.write("+capslock")
    t.settle()
    t.advance(100)
    dev.write("+c")
    t.settle()
    t.advance(100)
    assert t.drain(rig.kbd) == "+left_ctrl +c"
    map2.shutdown()
    t.settle()
    out = str(t.drain(rig.kbd))
    assert "-left_ctrl" in out and "-c" in out


def test_shutdown_releases_keys_held_by_the_app(quef):
    rig, dev = quef
    rig.apps.specs.insert(0, spec_of("holder", lambda app: app.press("left_shift")))
    rig.focus("holder")
    assert t.drain(rig.kbd) == "+left_shift"
    map2.shutdown()
    t.settle()
    assert "-left_shift" in str(t.drain(rig.kbd))


def test_shutdown_hook_deactivates_the_app_and_cancels_tasks(quef):
    rig, dev = quef
    made = {}

    def setup(app):
        made["timer"] = app.every(10_000, lambda: None)
        app.defer(lambda: made.setdefault("deferred", True))

    rig.apps.specs.insert(0, spec_of("busy", setup))
    rig.focus("busy")
    assert rig.apps.current is not None
    map2.shutdown()
    t.settle()
    assert rig.apps.current is None
    assert made["timer"].cancelled
    assert made["deferred"] is True


def test_no_app_activates_after_shutdown(quef):
    rig, dev = quef
    map2.shutdown()
    t.settle()
    rig.app("some", focus=False)
    rig.focus("some")
    assert rig.apps.current is None


def test_shutdown_releases_controller_buttons():
    import time

    from conftest import make_rig

    rig, (kbd, controller) = make_rig(
        [
            ("Keebio Quefrency Rev. 2", dict(path="/dev/input/event210", kind="keyboard")),
            ("DualSense Wireless Controller", dict(path="/dev/input/event250", kind="joystick", vendor=0x054C, product=0x0CE6)),
        ]
    )
    rig.app("pad", lambda app: app.controllers().map_key("btn_tr", "btn_north"))
    for _ in range(50):  # the controller connects on a map2 thread
        if rig.apps.current._controllers[0].connected:
            break
        t.settle()
        time.sleep(0.01)
    (p,) = rig.apps.current._controllers[0].connected.values()
    out = p.out
    controller.write("+btn_tr")
    t.settle()
    t.drain(out)
    map2.shutdown()
    t.settle()
    assert "-btn_north" in str(t.drain(out))
