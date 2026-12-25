"""Gamepads taken by the focused app (app.controllers()), the helpers and the DualSense unit.
Tests use throwaway apps, never the bindings of the apps in apps/."""

import time

import map2
import pytest
from map2 import testing as t

from conftest import make_rig
from lib.controllers import first_of, hat_keys, stick_keys, stick_mouse, trigger
from lib.kit import tasks

EDGE = dict(kind="joystick", vendor=0x054C, product=0x0DF2)
PLAIN_DS = dict(kind="joystick", vendor=0x054C, product=0x0CE6)
KBD = ("Keebio Quefrency Rev. 2", dict(path="/dev/input/event210", kind="keyboard"))


def edge(path):
    return ("DualSense Edge Wireless Controller", dict(path=path, **EDGE))


def settle2():
    # Device.send() goes through a hop that settle() doesn't track: settle, yield real time, settle again
    for _ in range(3):
        t.settle()
        time.sleep(0.01)


def send(controller, seq):
    controller.device.send(seq)  # as if the device sent it (how the paddles arrive)
    settle2()


@pytest.fixture(autouse=True)
def _cancel_timers():
    yield
    tasks.cancel_all(0.1)


@pytest.fixture
def two():
    rig, (kbd, a, b) = make_rig([KBD, edge("/dev/input/event250"), edge("/dev/input/event251")])
    return rig, a, b


def controllers_of(rig):
    return list(rig.apps.current._controllers[0].connected.values())


def remap_setup(app):
    """Virtual clone per controller: R1 -> triangle, lower paddles -> analog triggers."""
    controllers = app.controllers()
    controllers.map_key("btn_tr", "btn_north")
    controllers.map("%paddle_bottom_right", trigger("btn_tr2", "RZ"))
    controllers.map("%paddle_bottom_left", trigger("btn_tl2", "Z"))


def test_controllers_are_not_grabbed_without_an_app_taking_them(two):
    rig, a, b = two
    assert not a.grabbed and not b.grabbed
    rig.focus("foot")
    assert not a.grabbed and not b.grabbed
    rig.app("keysonly", lambda app: app.kbd.map_key("a", "b"))
    assert not a.grabbed and not b.grabbed


# virtual clones (app.controllers()) ---------------------------------------------------------------
@pytest.fixture
def remap(two):
    rig, a, b = two
    rig.app("remap", remap_setup)
    return rig, a, b


def test_grabs_every_controller_with_separate_outputs(remap):
    rig, a, b = remap
    assert a.grabbed and b.grabbed
    controllers = controllers_of(rig)
    assert len(controllers) == 2
    assert controllers[0].out is not controllers[1].out
    assert {p.device.path for p in controllers} == {a.path, b.path}


def test_mapping_goes_to_that_controllers_writer_only(remap):
    rig, a, b = remap
    dev_of = {p.device.path: p for p in controllers_of(rig)}
    a.write("btn_tr")
    t.settle()
    assert t.drain(dev_of[a.path].out) == "+btn_north -btn_north"
    assert t.drain(dev_of[b.path].out) == ""
    assert t.drain(rig.kbd) == ""


def test_trigger_drives_button_and_axis(remap):
    rig, a, b = remap
    p1, p2 = controllers_of(rig)
    send(p2, "{%paddle_bottom_right down}")
    assert t.drain(p2.out) == "+btn_tr2 abs:rz:255"
    assert t.drain(p1.out) == ""
    send(p2, "{%paddle_bottom_right up}")
    assert t.drain(p2.out) == "-btn_tr2 abs:rz:0"
    send(p1, "{%paddle_bottom_left down}")
    assert t.drain(p1.out) == "+btn_tl2 abs:z:255"


def test_unmapped_buttons_pass_through(remap):
    rig, a, b = remap
    out = {p.device.path: p for p in controllers_of(rig)}
    a.write("btn_south")
    t.settle()
    assert t.drain(out[a.path].out) == "+btn_south -btn_south"


def test_blur_ungrabs_and_releases_held_buttons(remap):
    rig, a, b = remap
    out = {p.device.path: p.out for p in controllers_of(rig)}
    a.write("+btn_tr")
    t.settle()
    assert t.drain(out[a.path]) == "+btn_north"
    rig.blur()
    settle2()
    assert not a.grabbed and not b.grabbed
    assert t.drain(out[a.path]) == "-btn_north"


def test_blur_releases_held_trigger(remap):
    rig, a, b = remap
    p1, _ = controllers_of(rig)
    out = p1.out  # cleared on blur
    send(p1, "{%paddle_bottom_right down}")
    t.drain(out)
    rig.blur()
    assert t.drain(out) == "-btn_tr2 abs:rz:0"


def test_hotplugged_controller_is_taken_while_focused(remap):
    rig, a, b = remap
    name, opts = edge("/dev/input/event252")
    c = t.add_device(name, **opts)
    t.settle()
    assert c.grabbed
    assert len(controllers_of(rig)) == 3
    c.write("btn_tr")
    t.settle()
    by_path = {p.device.path: p for p in controllers_of(rig)}
    assert t.drain(by_path[c.path].out) == "+btn_north -btn_north"


def test_unplugged_controller_is_dropped(remap):
    rig, a, b = remap
    a.unplug()
    t.settle()
    assert [p.device.path for p in controllers_of(rig)] == [b.path]


def test_refocus_takes_controllers_again(remap):
    rig, a, b = remap
    rig.blur()
    rig.focus("remap")
    assert a.grabbed and b.grabbed
    assert len(controllers_of(rig)) == 2


def test_other_window_releases_the_controllers(remap):
    rig, a, b = remap
    rig.focus("foot")
    assert not a.grabbed and not b.grabbed


def test_touchpad_node_of_a_dualsense_is_not_taken():
    rig, (kbd, controller, touch) = make_rig(
        [KBD, edge("/dev/input/event250"), ("DualSense Edge Touchpad", dict(path="/dev/input/event253", kind="touchpad", vendor=0x054C, product=0x0DF2))]
    )
    rig.app("remap", remap_setup)
    assert controller.grabbed and not touch.grabbed


# custom virtual controller, keyboard output, added nodes -------------------------------------------
CONTROLLER = {
    "buttons": True,
    "abs": {
        "X": {"value": 128, "min": 0, "max": 255},
        "Y": {"value": 128, "min": 0, "max": 255},
        "HAT0X": {"value": 0, "min": -1, "max": 1},
        "HAT0Y": {"value": 0, "min": -1, "max": 1},
    },
}


def hotbar_setup(app):
    controllers = app.controllers(capabilities=CONTROLLER, device_name="Virtual Controller")
    controllers.map_absolute(hat_keys())  # hat -> dpad buttons
    controllers.map_key("%paddle_bottom_left", "left_alt")  # paddle -> keyboard modifier
    r1 = controllers.add(map2.ModifierMapper, "btn_tr")  # R1 held: south -> f7
    r1.map_key("btn_south", "f7")
    bar = controllers.add(map2.Mapper)  # with alt: dpad up -> alt+1
    bar.map_key("!btn_dpad_up", "!1")


@pytest.fixture
def hotbar():
    rig, (kbd, a) = make_rig([KBD, edge("/dev/input/event250")])
    rig.app("hotbar", hotbar_setup)
    (controller,) = controllers_of(rig)
    return rig, a, controller


def test_hat_keys_become_dpad_buttons(hotbar):
    rig, a, controller = hotbar
    a.write("abs:hat0y:-1")
    settle2()
    assert t.drain(controller.out) == "+btn_dpad_up"
    a.write("abs:hat0y:0")
    settle2()
    assert t.drain(controller.out) == "-btn_dpad_up"
    a.write("abs:hat0x:1")
    settle2()
    assert t.drain(controller.out) == "+btn_dpad_right"


def test_keyboard_modifier_from_a_paddle_reaches_later_nodes(hotbar):
    rig, a, controller = hotbar
    send(controller, "{%paddle_bottom_left down}")
    a.write("btn_dpad_up")
    settle2()
    assert "+left_alt +1 -1" in str(t.drain(rig.kbd))
    assert t.drain(controller.out) == ""  # nothing leaks to the virtual controller
    send(controller, "{%paddle_bottom_left up}")
    assert "-left_alt" in str(t.drain(rig.kbd))


def test_added_modifier_node_held(hotbar):
    rig, a, controller = hotbar
    a.write("+btn_tr")
    t.settle()
    a.write("btn_south")
    t.settle()
    assert t.drain(rig.kbd) == "+f7 -f7"
    a.write("-btn_tr")
    t.settle()


def test_added_modifier_node_tap_is_the_button(hotbar):
    rig, a, controller = hotbar
    a.write("btn_tr")
    t.settle()
    t.run_timers()
    assert t.drain(controller.out) == "+btn_tr -btn_tr"
    assert t.drain(rig.kbd) == ""


def test_plain_buttons_pass_to_the_custom_virtual_controller(hotbar):
    rig, a, controller = hotbar
    a.write("btn_south")
    t.settle()
    assert t.drain(controller.out) == "+btn_south -btn_south"


def test_blur_releases_keyboard_keys_and_ungrabs(hotbar):
    rig, a, controller = hotbar
    send(controller, "{%paddle_bottom_left down}")
    a.write("+btn_dpad_up")
    settle2()
    t.drain(rig.kbd)
    rig.blur()
    assert not a.grabbed
    out = str(t.drain(rig.kbd))
    assert "-1" in out and "-left_alt" in out


# Edge vs plain DualSense ---------------------------------------------------------------------------
def test_paddle_extras_only_for_the_edge(monkeypatch):
    from devices.controllers import dualsense

    created = []

    class FakePaddles:
        def __init__(self, hidraw, send, name):
            created.append((hidraw, name))

        def close(self):
            pass

    monkeypatch.setattr(dualsense, "Paddles", FakePaddles)
    monkeypatch.setattr(dualsense, "hidraw_for", lambda device: "/dev/hidraw99")
    rig, _ = make_rig([KBD, edge("/dev/input/event250"), ("DualSense Wireless Controller", dict(path="/dev/input/event251", **PLAIN_DS))])
    rig.app("remap", remap_setup)
    controllers = {p.device.product: p for p in controllers_of(rig)}
    assert len(controllers) == 2
    assert controllers[0x0DF2].extras is not None
    assert controllers[0x0CE6].extras is None
    assert len(created) == 1
    rig.blur()


def test_no_extras_when_hidraw_is_missing(remap):
    rig, a, b = remap
    assert all(p.extras is None for p in controllers_of(rig))  # fake devices have no hidraw node


def test_non_dualsense_joystick_is_ignored():
    rig, (kbd, other) = make_rig([KBD, ("Some Controller", dict(path="/dev/input/event260", kind="joystick", vendor=0x045E, product=0x028E))])
    rig.app("remap", remap_setup)
    assert not other.grabbed


# keyboard/mouse only (writer=False) ------------------------------------------------------------------
def kbm_setup(app):
    controllers = app.controllers(writer=False)
    controllers.map_key("btn_west", "h")
    controllers.map_key("btn_tl", "o")
    controllers.map_absolute(hat_keys("left", "right", "up", "down"))
    o = controllers.add(map2.ModifierMapper, "o")  # L1 held: ctrl
    o.map("o down", "{left_ctrl down}")
    o.map("o up", "{left_ctrl up}")
    sticks = controllers.add(map2.Mapper)
    sticks.map_absolute(first_of(stick_keys("a", "d", "w", "s"), stick_mouse(app.io.move)))


@pytest.fixture
def kbm():
    rig, (kbd, a) = make_rig([KBD, edge("/dev/input/event250")])
    rig.app("kbm", kbm_setup)
    (controller,) = controllers_of(rig)
    return rig, a, controller


def test_writer_false_has_no_virtual_controller(kbm):
    rig, a, controller = kbm
    assert a.grabbed and controller.out is None


def test_buttons_type_keys(kbm):
    rig, a, _ = kbm
    a.write("btn_west")
    t.settle()
    assert t.drain(rig.kbd) == "+h -h"


def test_hat_keys_as_arrows(kbm):
    rig, a, _ = kbm
    a.write("abs:hat0y:-1")
    t.settle()
    assert t.drain(rig.kbd) == "+up"
    a.write("abs:hat0y:0")
    t.settle()
    assert t.drain(rig.kbd) == "-up"


def test_stick_keys(kbm):
    rig, a, _ = kbm
    a.write("abs:x:0")
    t.settle()
    assert t.drain(rig.kbd) == "+a"
    a.write("abs:x:255")
    t.settle()
    assert t.drain(rig.kbd) == "-a +d"
    a.write("abs:x:128")
    t.settle()
    assert t.drain(rig.kbd) == "-d"


def test_added_modifier_node_on_a_mapped_key(kbm):
    rig, a, _ = kbm
    a.write("+btn_tl")
    t.settle()
    a.write("btn_west")
    t.settle()
    a.write("-btn_tl")
    t.settle()
    assert t.drain(rig.kbd) == "+left_ctrl +h -h -left_ctrl"


def mouse_after(rig, seconds=0.05):
    """stick_mouse steps on a real-time timer: wait, then read the mouse."""
    time.sleep(seconds)
    t.settle()
    return str(t.drain(rig.mouse))


def test_stick_mouse_moves_until_centered(kbm):
    rig, a, _ = kbm
    a.write("abs:rx:255")
    t.settle()
    assert "rel:x:1" in mouse_after(rig)
    a.write("abs:rx:128")
    t.settle()
    mouse_after(rig)
    assert mouse_after(rig) == ""


def test_stick_mouse_stops_on_blur(kbm):
    rig, a, _ = kbm
    a.write("abs:ry:0")
    t.settle()
    assert "rel:y:-1" in mouse_after(rig)
    rig.blur()
    mouse_after(rig)
    assert mouse_after(rig) == ""


# the Controllers collection ----------------------------------------------------------------------
def _app(rig, setup):
    rig.app("padtest", setup)


def test_calls_on_the_collection_apply_to_every_controller(two):
    rig, a, b = two
    _app(rig, lambda app: app.controllers(writer=False).map_key("btn_south", "x"))
    for dev in (a, b):
        dev.write("btn_south")
        t.settle()
    assert t.drain(rig.kbd) == "+x -x +x -x"


def test_calls_are_replayed_on_a_controller_plugged_in_later(two):
    rig, a, b = two
    _app(rig, lambda app: app.controllers(writer=False).map_key("btn_south", "x"))
    name, opts = edge("/dev/input/event252")
    c = t.add_device(name, **opts)
    t.settle()
    c.write("btn_south")
    t.settle()
    assert t.drain(rig.kbd) == "+x -x"


def test_each_runs_per_controller_now_and_later(two):
    rig, a, b = two
    seen = []
    _app(rig, lambda app: app.controllers().each(lambda c: seen.append(c.device.path)))
    name, opts = edge("/dev/input/event252")
    c = t.add_device(name, **opts)
    t.settle()
    assert sorted(seen) == sorted([a.path, b.path, c.path])


def test_iterating_gives_connected_controllers_with_their_own_mappings(two):
    rig, a, b = two
    holder = {}
    _app(rig, lambda app: holder.setdefault("c", app.controllers(writer=False)))
    controllers = holder["c"]
    assert len(controllers) == 2
    for i, controller in enumerate(sorted(controllers, key=lambda c: c.device.path)):
        controller.map_key("btn_south", "xy"[i])  # different per controller
    for dev in (a, b):
        dev.write("btn_south")
        t.settle()
    assert t.drain(rig.kbd) == "+x -x +y -y"


def test_added_nodes_are_linked_after_and_indexable_per_controller(two):
    import map2

    rig, a, b = two

    def setup(app):
        controllers = app.controllers(writer=False)
        controllers.map_key("btn_south", "btn_east")
        second = controllers.add(map2.Mapper)
        second.map_key("btn_east", "x")  # sees the first node's output

        @controllers.each
        def _(controller):
            assert controller[second] in list(second)

    _app(rig, setup)
    a.write("btn_south")
    t.settle()
    assert t.drain(rig.kbd) == "+x -x"


def test_stateful_helpers_are_built_per_controller(two):
    from lib.controllers import PerController, first_of, stick_keys

    rig, a, b = two
    built = []
    counting = PerController(lambda c: built.append(c.device.path) or (lambda axis, value: True))
    _app(rig, lambda app: app.controllers(writer=False).map_absolute(first_of(counting, stick_keys("a", "d", "w", "s"))))
    assert sorted(built) == sorted([a.path, b.path])
    # and each tracks its own stick: releasing one doesn't touch the other's state
    a.write("abs:x:0")
    t.settle()
    assert t.drain(rig.kbd) == "+a"
    b.write("abs:x:255")
    t.settle()
    assert t.drain(rig.kbd) == "+d"  # not "-a +d"


def test_failing_each_is_logged_and_the_controller_still_works(two, caplog):
    rig, a, b = two

    def setup(app):
        controllers = app.controllers(writer=False)
        controllers.map_key("btn_south", "x")
        controllers.each(lambda c: 1 / 0)

    _app(rig, setup)
    assert a.grabbed and "ZeroDivisionError" in caplog.text
    a.write("btn_south")
    t.settle()
    assert t.drain(rig.kbd) == "+x -x"
