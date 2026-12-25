"""Device units: key normalization per keyboard, laziness, hotplug and the mouse unit."""

import os
import subprocess
import types

import map2
import pytest
from map2 import testing as t

from conftest import ASAHI, GLOVE_LINKS, KINESIS360, LOGITECH_RECEIVER, PROART, make_rig

LAYER_FREE = object()

DEVICES = {
    "glove80": ("Glove80 Left", dict(path="/dev/input/event205", kind="keyboard", properties={"DEVLINKS": GLOVE_LINKS})),
    "kinesis_advantage360": ("Kinesis Adv360", dict(path=os.path.realpath(KINESIS360), kind="keyboard")),
    "kinesis_advantage": ("Kinesis Advantage2", dict(path="/dev/input/event220", kind="keyboard", uniq="kinesis-0001")),
    "macbook2018": (
        "Apple Inc. Apple Internal Keyboard / Trackpad",
        dict(
            path="/dev/input/event221",
            kind="keyboard",
            properties={"DEVLINKS": "/dev/input/by-id/usb-Apple_Inc._Apple_Internal_Keyboard___Trackpad_X-event-kbd"},
        ),
    ),
    "proart": ("ITE Device", dict(path=os.path.realpath(PROART), kind="keyboard")),
    "quefrency": ("Keebio Quefrency Rev. 2", dict(path="/dev/input/event210", kind="keyboard")),
    "gaming_keyboard": (
        "SINO WEALTH Gaming Keyboard",
        dict(path="/dev/input/event222", kind="keyboard", properties={"DEVLINKS": "/dev/input/by-id/usb-Foo_Gaming_Keyboard-event-kbd"}),
    ),
    "macbook_asahi": ("Apple SoC keyboard", dict(path=os.path.realpath(ASAHI), kind="keyboard")),
}

CAPS_TAP = "+left_ctrl -left_ctrl +esc -esc"  # capslock (the caps layer key) tapped


@pytest.fixture
def popen(monkeypatch):
    """Record subprocess.Popen / subprocess.run argv lists instead of running anything."""
    calls = []
    monkeypatch.setattr(subprocess, "Popen", lambda argv, **kw: calls.append(list(argv)))

    def fake_run(argv, **kw):
        calls.append(list(argv))
        return subprocess.CompletedProcess(argv, 0, "", "")

    monkeypatch.setattr(subprocess, "run", fake_run)
    return calls


def one(name):
    rig, (dev,) = make_rig([DEVICES[name]])
    assert rig.unit(f"keyboards/{name}").linked
    return rig, dev


# (device, physical events, output)
REMAPS = [
    # glove80
    ("glove80", "backspace", "+left_alt -left_alt"),
    ("glove80", "grave", "+left_shift -left_shift"),
    ("glove80", "delete", "+left_shift -left_shift"),
    ("glove80", "right_alt", "+left_ctrl -left_ctrl"),
    ("glove80", "left_meta", "+space -space"),
    ("glove80", "enter", "+space -space"),
    ("glove80", "up", "+leftbrace -leftbrace"),
    ("glove80", "down", "+rightbrace -rightbrace"),
    ("glove80", "leftbrace", "+delete -delete"),
    ("glove80", "rightbrace", "+enter -enter"),
    ("glove80", "esc", CAPS_TAP),
    ("glove80", "left_ctrl", CAPS_TAP),
    ("glove80", "a", "+a -a"),
    # kinesis advantage360
    ("kinesis_advantage360", "minus", "+backspace -backspace"),
    ("kinesis_advantage360", "left", "+right -right"),
    ("kinesis_advantage360", "right", "+down -down"),
    ("kinesis_advantage360", "left_alt", "+tab -tab"),
    ("kinesis_advantage360", "home", "+left_shift -left_shift"),
    ("kinesis_advantage360", "end", "+left_meta -left_meta"),
    ("kinesis_advantage360", "left_ctrl", "+left_alt -left_alt"),
    ("kinesis_advantage360", "backspace", CAPS_TAP),
    ("kinesis_advantage360", "delete", "+space -space"),
    ("kinesis_advantage360", "right_meta", "+tab -tab"),
    ("kinesis_advantage360", "pageup", "+right_shift -right_shift"),
    ("kinesis_advantage360", "pagedown", "+right_meta -right_meta"),
    ("kinesis_advantage360", "right_ctrl", "+left_alt -left_alt"),
    ("kinesis_advantage360", "enter", "+space -space"),
    ("kinesis_advantage360", "space", CAPS_TAP),
    ("kinesis_advantage360", "up", "+leftbrace -leftbrace"),
    ("kinesis_advantage360", "scrolllock", "+pagedown -pagedown"),
    ("kinesis_advantage360", ["+grave", 60, "-grave"], "+left_shift +6 -6 -left_shift"),  # caret
    ("kinesis_advantage360", "esc", ""),  # nop
    # kinesis advantage (2)
    ("kinesis_advantage", "minus", "+backspace -backspace"),
    ("kinesis_advantage", "left", "+apostrophe -apostrophe"),
    ("kinesis_advantage", "right", "+left_shift +apostrophe -apostrophe -left_shift"),  # "
    ("kinesis_advantage", "end", "+left_alt -left_alt"),
    ("kinesis_advantage", "home", "+left_shift -left_shift"),
    ("kinesis_advantage", "delete", "+space -space"),
    ("kinesis_advantage", "left_ctrl", "+left_alt -left_alt"),
    ("kinesis_advantage", "backspace", CAPS_TAP),
    ("kinesis_advantage", "pagedown", "+left_meta -left_meta"),
    ("kinesis_advantage", "pageup", "+right_ctrl -right_ctrl"),
    ("kinesis_advantage", "scrolllock", "+pagedown -pagedown"),
    ("kinesis_advantage", ["+grave", 60, "-grave"], "+left_shift +6 -6 -left_shift"),
    # macbook 2018
    ("macbook2018", "left_meta", "+left_alt -left_alt"),
    ("macbook2018", "left_alt", "+left_meta -left_meta"),
    ("macbook2018", "left_ctrl", "+fn -fn"),
    ("macbook2018", "fn", "+left_ctrl -left_ctrl"),
    ("macbook2018", "hanja", "+left_alt -left_alt"),
    ("macbook2018", "hangeul", "+right_alt -right_alt"),
    ("macbook2018", "yen", "+grave -grave"),
    ("macbook2018", "ro", "+right_shift -right_shift"),
    ("macbook2018", "volumeup", "+f12 -f12"),
    ("macbook2018", "volumedown", "+f11 -f11"),
    ("macbook2018", "mute", "+f10 -f10"),
    ("macbook2018", "right_meta", CAPS_TAP),
    # proart
    ("proart", "yen", "+a -a"),
    ("proart", "delete", "+a -a"),
    ("proart", "muhenkan", "+left_alt -left_alt"),
    ("proart", "henkan", "+right_alt -right_alt"),
    ("proart", "katakanahiragana", "+right_ctrl -right_ctrl"),
    ("proart", "ro", "+backslash -backslash"),
    # quefrency (thumb keys send f13-f16)
    ("quefrency", "f13", CAPS_TAP),
    ("quefrency", "f14", "+space -space"),
    ("quefrency", "f15", "+space -space"),
    ("quefrency", "f16", "+space -space"),
    ("quefrency", "a", "+a -a"),
    # gaming keyboard: nothing remapped
    ("gaming_keyboard", "a", "+a -a"),
    ("gaming_keyboard", "left_ctrl", "+left_ctrl -left_ctrl"),
    ("gaming_keyboard", "delete", "+delete -delete"),
    # macbook asahi
    ("macbook_asahi", "left_ctrl", CAPS_TAP),
    ("macbook_asahi", "capslock", "+left_ctrl -left_ctrl"),
    ("macbook_asahi", "hanja", "+left_alt -left_alt"),
    ("macbook_asahi", "hangeul", "+right_alt -right_alt"),
    ("macbook_asahi", "yen", "+grave -grave"),
    ("macbook_asahi", "ro", "+right_shift -right_shift"),
    ("macbook_asahi", "volumeup", "+f12 -f12"),
    ("macbook_asahi", "volumedown", "+f11 -f11"),
    ("macbook_asahi", "mute", "+f10 -f10"),
]


@pytest.mark.parametrize("name,keys,expect", REMAPS, ids=[f"{n}:{k if isinstance(k, str) else k[0]}" for n, k, _ in REMAPS])
def test_key_normalization(name, keys, expect, popen):
    rig, dev = one(name)
    assert rig.run(dev, keys if isinstance(keys, list) else [keys]) == expect


@pytest.mark.parametrize("name", ["kinesis_advantage360", "kinesis_advantage"])
def test_caret_key_tapped_quickly_types_shift_6(name):
    rig, dev = one(name)
    assert rig.run(dev, ["grave"]) == "+left_shift +6 -6 -left_shift"


@pytest.mark.parametrize(
    "name,combo,expect",
    [
        ("glove80", "+left_shift up -left_shift", "+left_shift +leftbrace -leftbrace -left_shift"),  # {
        ("glove80", "+left_shift down -left_shift", "+left_shift +rightbrace -rightbrace -left_shift"),  # }
        ("kinesis_advantage360", "+left_shift up -left_shift", "+left_shift +leftbrace -leftbrace -left_shift"),
        ("kinesis_advantage", "+left_shift down -left_shift", "+left_shift +rightbrace -rightbrace -left_shift"),
        ("kinesis_advantage360", "+left_shift left -left_shift", "+left_shift +right -right -left_shift"),
        ("macbook2018", "+left_shift yen -left_shift", "+left_shift +grave -grave -left_shift"),  # ~
        ("kinesis_advantage360", "+left_shift grave -left_shift", "+left_shift +grave -grave -left_shift"),  # exact ^ map
    ],
)
def test_star_remaps_keep_modifiers(name, combo, expect, popen):
    rig, dev = one(name)
    assert rig.run(dev, [combo]) == expect


@pytest.mark.parametrize("name", ["kinesis_advantage360", "kinesis_advantage"])
def test_kinesis_equal_is_a_real_capslock(name):
    rig, dev = one(name)
    assert rig.run(dev, ["equal"]) == "+capslock -capslock"


def test_proart_copilot_key_toggles_touchpad(popen):
    rig, dev = one("proart")
    # the copilot key sends meta+shift+f23
    assert rig.run(dev, ["+left_meta +left_shift", "+f23", 60, "-f23 -left_shift -left_meta"]) is not None
    assert len(popen) == 1 and popen[0][:2] == ["hyprctl", "eval"] and "enabled = false" in popen[0][2]
    rig.run(dev, ["+left_meta +left_shift", "+f23", 60, "-f23 -left_shift -left_meta"])
    assert "enabled = true" in popen[1][2]


def test_macbook2018_right_alt_toggles_touchpad_and_is_swallowed(popen):
    rig, dev = one("macbook2018")
    assert rig.run(dev, ["right_alt"]) == ""
    assert popen == [["hyprctl", "keyword", "$TRACKPAD_ENABLED", "true", "-r"]] or popen[0][:3] == ["hyprctl", "keyword", "$TRACKPAD_ENABLED"]


def test_asahi_fn_toggles_trackpad(popen):
    rig, dev = one("macbook_asahi")
    assert rig.run(dev, ["fn"]) == ""
    assert popen[0] == ["pgrep", "evtest"]
    assert popen[1][:2] == ["evtest", "--grab"]


def test_asahi_ctrl_2_is_plain_ctrl_2(popen):
    rig, dev = one("macbook_asahi")
    rig.run(dev, ["+right_ctrl", "+2", 60, "-2 -right_ctrl"])
    assert popen == []  # restart is the global ctrl+shift+2


# laziness / hotplug --------------------------------------------------------------------------------
def test_absent_device_unit_is_unlinked_and_cheap():
    rig, _ = make_rig()
    glove = rig.unit("keyboards/glove80")
    assert glove.mapper is None
    assert glove.linked is False
    assert all(not u.linked for u in rig.rt.units)


def test_hotplugged_device_links_and_maps():
    rig, _ = make_rig()
    glove = rig.unit("keyboards/glove80")
    name, opts = DEVICES["glove80"]
    dev = t.add_device(name, **opts)
    t.settle()
    assert glove.linked is True
    assert glove.mapper is not None
    assert rig.unit("keyboards/quefrency").linked is False  # others stay untouched
    assert rig.run(dev, ["up"]) == "+leftbrace -leftbrace"


def test_replugging_keeps_the_mapping_and_does_not_double_link():
    rig, _ = make_rig()
    name, opts = DEVICES["glove80"]
    dev = t.add_device(name, **opts)
    t.settle()
    mapper = rig.unit("keyboards/glove80").mapper
    dev.unplug()
    t.settle()
    dev2 = t.add_device(name, **opts)
    t.settle()
    assert rig.unit("keyboards/glove80").mapper is mapper
    assert rig.run(dev2, ["up"]) == "+leftbrace -leftbrace"


def test_unit_without_setup_links_straight_to_the_target():
    rig, _ = make_rig([DEVICES["gaming_keyboard"]])
    unit = rig.unit("keyboards/gaming_keyboard")
    assert unit.linked and unit.mapper is None


def test_unit_whose_setup_raises_passes_keys_unmapped(caplog):
    rig, _ = make_rig()
    from lib.devices import Unit

    def setup(m):
        m.map_key("a", "b")
        raise RuntimeError("boom")

    module = types.ModuleType("devices.keyboards.broken")
    module.FILTER = lambda info: info.name == "Broken KB"
    module.setup = setup
    unit = Unit(module, rig.pipeline.kbd_in, "keyboards")
    dev = t.add_device("Broken KB", path="/dev/input/event240", kind="keyboard")
    t.settle()
    assert unit.linked
    assert "setup() of keyboards/broken failed" in caplog.text
    assert dev.grabbed
    assert rig.run(dev, ["a"]) == "+a -a"  # not remapped to b, but still typed


def test_unit_on_connect_hook_runs_and_failures_are_contained(caplog):
    rig, _ = make_rig()
    from lib.devices import Unit

    seen = []

    def on_connect(device):
        seen.append(device.name)
        raise ValueError("hook failed")

    module = types.ModuleType("devices.keyboards.hooked")
    module.FILTER = lambda info: info.name == "Hooked KB"
    module.on_connect = on_connect
    unit = Unit(module, rig.pipeline.kbd_in, "keyboards")
    dev = t.add_device("Hooked KB", path="/dev/input/event241", kind="keyboard")
    t.settle()
    assert seen == ["Hooked KB"] and unit.linked
    assert rig.run(dev, ["a"]) == "+a -a"


def test_every_device_file_declares_a_filter():
    from lib import devices

    for kind in ("keyboards", "mice"):
        mods = devices.modules(kind)
        assert mods
        assert all(hasattr(m, "FILTER") for m in mods)


# mouse ---------------------------------------------------------------------------------------------
@pytest.fixture
def mouse_rig():
    rig, (kbd, mouse) = make_rig(
        [
            DEVICES["quefrency"],
            ("Logitech USB Receiver", dict(path=os.path.realpath(LOGITECH_RECEIVER), kind="mouse")),
        ]
    )
    return rig, kbd, mouse


@pytest.mark.parametrize("n", range(1, 10))
def test_mouse_extra_buttons_become_virtual_keys_and_vanish_without_an_app(mouse_rig, n):
    rig, kbd, mouse = mouse_rig
    mouse.write(f"f{12 + n}")
    t.settle()
    t.run_timers()
    assert t.drain(rig.kbd) == ""
    assert t.drain(rig.mouse) == ""


def test_mouse_buttons_and_motion_reach_the_output_mouse(mouse_rig):
    rig, kbd, mouse = mouse_rig
    mouse.write("btn_left rel:x:3 rel:y:-2")
    t.settle()
    assert t.drain(rig.mouse) == "+btn_left -btn_left rel:x:3 rel:y:-2"
    assert t.drain(rig.kbd) == ""


def test_mouse_wheel_reaches_the_output_mouse(mouse_rig):
    rig, kbd, mouse = mouse_rig
    mouse.write("rel:wheel:1")
    t.settle()
    assert t.drain(rig.mouse) == "rel:wheel:1"


def test_mouse_virtual_keys_go_to_the_app_layer_only(mouse_rig):
    rig, kbd, mouse = mouse_rig
    rig.pipeline.app.map_key("%mouse3", "f9")  # what an app would do
    mouse.write("f15")
    t.settle()
    assert t.drain(rig.kbd) == "+f9 -f9"
    assert t.drain(rig.mouse) == ""


def test_g700s_mouse_is_unmapped():
    rig, (mouse,) = make_rig(
        [
            (
                "Logitech G700s",
                dict(
                    path="/dev/input/event230",
                    kind="mouse",
                    properties={"DEVLINKS": "/dev/input/by-id/usb-Logitech_G700s_Rechargeable_Gaming_Mouse_ABC-event-mouse"},
                ),
            )
        ]
    )
    assert rig.unit("mice/logitech_g700s").linked
    mouse.write("btn_left f13 rel:x:1")
    t.settle()
    assert t.drain(rig.mouse) == "+btn_left -btn_left rel:x:1"
    assert t.drain(rig.kbd) == "+f13 -f13"


# several devices in one unit (split keyboard halves) -----------------------------------------------
def _split_unit(rig, setup_calls):
    from lib.devices import Unit

    def setup(m):
        setup_calls.append(m)
        m.map_key("*f13", "left_shift")  # a thumb key on the left half acts as shift

    module = types.ModuleType("devices.keyboards.split")
    module.FILTER = [{"name": "Split Left"}, {"name": "Split Right"}]
    module.setup = setup
    return Unit(module, rig.pipeline.kbd_in, "keyboards")


def test_one_unit_merges_both_halves_of_a_split_keyboard():
    rig, _ = make_rig()
    calls = []
    unit = _split_unit(rig, calls)
    left = t.add_device("Split Left", path="/dev/input/event241", kind="keyboard")
    right = t.add_device("Split Right", path="/dev/input/event242", kind="keyboard")
    t.settle()
    assert left.grabbed and right.grabbed
    assert len(calls) == 1  # one mapper for both halves, set up once
    assert sorted(d.name for d in unit.reader.devices) == ["Split Left", "Split Right"]
    # modifier on one half applies to keys on the other
    for dev, ev in ((left, "+f13"), (right, "f1"), (left, "-f13")):
        dev.write(ev)
        t.settle()
    assert t.drain(rig.kbd) == "+left_shift +f1 -f1 -left_shift"


def test_second_half_connecting_later_joins_the_same_unit():
    rig, _ = make_rig()
    calls = []
    _split_unit(rig, calls)
    left = t.add_device("Split Left", path="/dev/input/event241", kind="keyboard")
    t.settle()
    right = t.add_device("Split Right", path="/dev/input/event242", kind="keyboard")
    t.settle()
    assert len(calls) == 1
    assert right.grabbed
    # the shared mapping applies to the late half too
    for dev, ev in ((right, "+f13"), (left, "f1"), (right, "-f13")):
        dev.write(ev)
        t.settle()
    assert t.drain(rig.kbd) == "+left_shift +f1 -f1 -left_shift"
