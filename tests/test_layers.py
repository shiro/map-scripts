"""Global layers (layers.py) through a fake Quefrency keyboard (its only remaps are f13-f16)."""

import subprocess
import types

import map2
import pytest
from map2 import testing as t

import layers

HYPER = "+left_alt +left_meta +left_shift +{k} -{k} -left_shift -left_meta -left_alt"


def hyper(key):
    return HYPER.format(k=key)


def test_plain_typing_passes(quef):
    rig, dev = quef
    assert rig.run(dev, ["a", "b"]) == "+a -a +b -b"


def test_shift_tab_is_shift_tab(quef):
    rig, dev = quef
    assert rig.run(dev, ["+left_shift tab -left_shift"]) == "+left_shift +tab -tab -left_shift"


def test_tab_tap_types_tab(quef):
    rig, dev = quef
    assert rig.run(dev, ["tab"]) == "+tab -tab"


def test_tab_plus_key_is_hyper(quef):
    rig, dev = quef
    assert rig.run(dev, ["+tab", 100, "+s", 60, "-s -tab"]) == hyper("s")


def test_tab_plus_named_key_is_hyper(quef):
    rig, dev = quef
    assert rig.run(dev, ["+tab", 100, "f1", "-tab"]) == hyper("f1")


def test_tab_plus_shifted_char_is_hyper_with_shift(quef):
    rig, dev = quef
    out = rig.run(dev, ["+tab", 100, "+left_shift", "+s", 60, "-s -left_shift -tab"])
    assert out == "+left_shift +left_alt +left_meta +s -s -left_meta -left_alt -left_shift"


def test_space_tap_types_space(quef):
    rig, dev = quef
    assert rig.run(dev, ["space"]) == "+space -space"


@pytest.mark.parametrize("shift", ["left_shift", "right_shift"])
def test_shift_space_tap_is_shift_space(quef, shift):
    rig, dev = quef
    assert rig.run(dev, [f"+{shift}", "space", f"-{shift}"]) == f"+{shift} +space -space -{shift}"


def test_shift_space_typed_before_overlapping_keys(quef):
    rig, dev = quef
    out = rig.run(dev, ["+left_shift +space", 10, "+f", 60, "-space", 10, "-f", "b", "-left_shift"])
    assert out == "+left_shift +space -space +f -f +b -b -left_shift"


def test_shift_space_types_one_space_per_press(quef):
    rig, dev = quef
    out = rig.run(dev, ["+left_shift", "+space", "b", "h", "-space", "+space", "b", "-space", "-left_shift"])
    assert out == "+left_shift +space -space +b -b +h -h +space -space +b -b -left_shift"


def test_shift_space_overlapping_key_released_after_shift_isnt_stuck(quef):
    rig, dev = quef
    out = rig.run(dev, ["+left_shift", "+space", "+b", "-space", "-left_shift", "-b", "b"])
    assert out == "+left_shift +space -space +b -b -left_shift +b -b"


@pytest.mark.parametrize("release", [["-capslock", "-space"], ["-space", "-capslock"]])
def test_shift_space_overlapping_capslock_releases_ctrl(quef, release):
    rig, dev = quef
    out = str(rig.run(dev, ["+left_shift", "+space", "+capslock", 100, "c", *release, "-left_shift"])).split()
    assert out.count("+left_ctrl") == out.count("-left_ctrl") > 0
    assert out.index("-space") < out.index("+left_ctrl") < out.index("+c")


def test_shift_space_overlapping_named_key_keeps_modifiers(quef):
    rig, dev = quef
    out = rig.run(dev, ["+left_shift", "+space", "+left_ctrl", "left", "-left_ctrl", "-space", "-left_shift"])
    before = str(out).split("+left -left")[0].split()
    for mod in ("left_shift", "left_ctrl"):
        assert before.count(f"+{mod}") == before.count(f"-{mod}") + 1


def test_tab_shift_space_is_hyper_space(quef):
    rig, dev = quef
    out = rig.run(dev, ["+tab", 100, "+left_shift", "space", "-left_shift -tab"])
    assert out == "+left_shift +left_alt +left_meta +space -space -left_meta -left_alt -left_shift"


@pytest.mark.parametrize("key,arrow", [("h", "left"), ("j", "down"), ("k", "up"), ("l", "right")])
def test_space_hjkl_are_arrows(quef, key, arrow):
    rig, dev = quef
    assert rig.run(dev, ["+space", 100, key, "-space"]) == f"+{arrow} -{arrow}"


def test_space_shift_h_selects_left(quef):
    rig, dev = quef
    out = rig.run(dev, ["+space", 100, "+left_shift", "h", "-left_shift -space"])
    assert out == "+left_shift +left -left -left_shift"


def test_space_f_is_backspace(quef):
    rig, dev = quef
    assert rig.run(dev, ["+space", 100, "f", "-space"]) == "+backspace -backspace"


def test_space_semicolon_is_enter(quef):
    rig, dev = quef
    assert rig.run(dev, ["+space", 100, "semicolon", "-space"]) == "+enter -enter"


@pytest.mark.parametrize("first,second", [("left_shift", "space"), ("right_shift", "space"), ("space", "left_shift")])
@pytest.mark.parametrize("delay", [5, 100])
def test_space_shift_semicolon_is_shift_enter_in_any_order(quef, first, second, delay):
    rig, dev = quef
    shift = first if second == "space" else second
    out = rig.run(dev, [f"+{first}", delay, f"+{second}", delay, "semicolon", "-space", f"-{shift}"])
    assert out == f"+{shift} +enter -enter -{shift}"


@pytest.mark.parametrize("key", ["a", "s", "d", "q", "w", "e", "r", "z", "x", "c"])
def test_space_workspace_keys_are_hyper(quef, key):
    rig, dev = quef
    assert rig.run(dev, ["+space", 100, f"+{key}", 60, f"-{key} -space"]) == hyper(key)


def test_capslock_tap_is_escape(quef):
    rig, dev = quef
    out = rig.run(dev, ["capslock"])
    assert str(out).endswith("+esc -esc")
    assert "+left_ctrl" not in str(out).split("+esc")[1]  # ctrl isn't left held


def test_capslock_hold_plus_c_is_ctrl_c(quef):
    rig, dev = quef
    out = rig.run(dev, ["+capslock", 100, "c", "-capslock"])
    assert out == "+left_ctrl +c -c -left_ctrl"


@pytest.mark.parametrize("key", "hjkl")
def test_capslock_hjkl_is_hyper_with_ctrl_held(quef, key):
    # Hyprland's focus binds include ctrl
    rig, dev = quef
    out = rig.run(dev, ["+capslock", 100, f"+{key}", 60, f"-{key} -capslock"])
    assert out == f"+left_ctrl {hyper(key)} -left_ctrl"


def test_tab_h_is_hyper_h(quef):
    rig, dev = quef
    assert rig.run(dev, ["+tab", 100, "+h", 60, "-h -tab"]) == hyper("h")


class FakeClock:
    def __init__(self):
        self.ms = 1000.0

    def monotonic(self):
        return self.ms / 1000

    def advance(self, ms):
        self.ms += ms


@pytest.fixture
def fake_time(monkeypatch):
    clock = FakeClock()
    monkeypatch.setattr(layers, "time", types.SimpleNamespace(monotonic=clock.monotonic))
    return clock


def test_capslock_chord_types_capital_after_gate(quef, fake_time):
    rig, dev = quef
    # the first chord after start already is a capital
    assert rig.run(dev, ["+capslock", 10, "+a", 10, "-a -capslock"]) == "+left_shift +a -a -left_shift"
    fake_time.advance(500)
    out = rig.run(dev, ["+capslock", 10, "+a", 10, "-a -capslock"])
    assert out == "+left_shift +a -a -left_shift"


def test_capslock_chords_within_200ms_stay_lowercase(quef, fake_time):
    rig, dev = quef
    rig.run(dev, ["+capslock", 10, "+a", 10, "-a -capslock"])
    fake_time.advance(100)
    assert rig.run(dev, ["+capslock", 10, "+a", 10, "-a -capslock"]) == "+a -a"


def test_capslock_chord_digit_is_function_key(quef):
    rig, dev = quef
    assert rig.run(dev, ["+capslock", 10, "+1", 10, "-1 -capslock"]) == "+f1 -f1"


def test_alt_h_lifts_alt_for_the_arrow(quef):
    rig, dev = quef
    out = rig.run(dev, ["+left_alt", "+h", 60, "-h -left_alt"])
    assert out == "+left_alt -left_alt +left -left +left_alt -left_alt"


def test_alt_shift_h_is_shift_left(quef):
    rig, dev = quef
    out = rig.run(dev, ["+left_alt +left_shift", "+h", 60, "-h -left_shift -left_alt"])
    assert out == "+left_alt +left_shift -left_alt +left -left +left_alt -left_shift -left_alt"


def test_chord_key_tapped_quickly_with_ctrl_held_keeps_ctrl(quef):
    rig, dev = quef
    out = rig.run(dev, ["+left_ctrl", 5, "+f", 10, "-f", "-left_ctrl"])
    assert out == "+left_ctrl +f -f -left_ctrl"


def test_chord_d_f_goes_to_previous_workspace(quef, monkeypatch):
    calls = []
    monkeypatch.setattr(subprocess, "Popen", lambda argv, **kw: calls.append(argv))
    rig, dev = quef
    assert rig.run(dev, ["+d", 10, "+f", 10, "-d -f"]) == ""
    assert calls == [["hyprctl", "dispatch", 'hl.dsp.focus({ workspace = "previous" })']]


@pytest.mark.parametrize(
    "first,second,expect",
    [
        ("f", "j", "+equal -equal"),
        ("f", "h", "+minus -minus"),
        ("z", "p", "+backslash -backslash"),
        ("z", "m", "+left_shift +leftbrace -leftbrace -left_shift"),
        ("z", "comma", "+left_shift +rightbrace -rightbrace -left_shift"),
        ("semicolon", "a", "+left_shift +9 -9 -left_shift"),
        ("semicolon", "s", "+left_shift +0 -0 -left_shift"),
        ("comma", "f", "+0 -0"),
        ("comma", "d", "+1 -1"),
    ],
)
def test_two_key_chords(quef, first, second, expect):
    rig, dev = quef
    assert rig.run(dev, [f"+{first}", 10, f"+{second}", 10, f"-{first} -{second}"]) == expect


def test_holding_space_blocks_chords(quef, monkeypatch):
    calls = []
    monkeypatch.setattr(subprocess, "Popen", lambda argv, **kw: calls.append(argv))
    rig, dev = quef
    out = rig.run(dev, ["+space", 100, "+d", 10, "+f", 10, "-d -f", "-space"])
    assert out == hyper("d") + " +backspace -backspace"
    assert calls == []


def test_semicolon_semicolon_c_types_c_caron(quef, monkeypatch):
    spoken = []
    monkeypatch.setattr(quef[0].pipeline.io, "type_unicode", spoken.append)
    rig, dev = quef
    rig.run(dev, ["semicolon", 5, "semicolon", 5, "c"])
    assert spoken == ["č"]


def test_ctrl_shift_2_exits(quef, monkeypatch):
    codes = []
    monkeypatch.setattr(map2, "exit", codes.append)
    rig, dev = quef
    rig.run(dev, ["+left_ctrl +left_shift", "+2", 60, "-2 -left_shift -left_ctrl"])
    assert codes == [0]


def test_capslock_key_from_dedicated_device_toggles_real_capslock(quef):
    # %capslock (what kinesis "=" sends) is a real capslock
    rig, dev = quef
    t.push(rig.pipeline.router, "%capslock")
    t.settle()
    assert rig.run(dev, []) == "+capslock -capslock"


@pytest.mark.parametrize("layer", ["space", "tab"])
def test_hyper_chords_that_move_focus_are_paced_one_event_per_frame(quef, layer):
    # the focused window must get the releases (see lib.keys.paced)
    rig, dev = quef
    for item in [f"+{layer}", 100, "c", f"-{layer}"]:
        if isinstance(item, int):
            t.advance(item)
        else:
            dev.write(item)
            t.settle()
    t.run_timers()
    frames = [f.strip() for f in str(t.drain(rig.kbd, frames=True)).split("|") if f.strip()]
    assert frames == ["+left_alt", "+left_meta", "+left_shift", "+c", "-c", "-left_shift", "-left_meta", "-left_alt"]


# capslock + mouse: ctrl+click/scroll, no esc ------------------------------------------------------
CAPS_ESC = "+left_ctrl -left_ctrl +esc -esc"


@pytest.mark.parametrize("mouse_event", ["btn_left", "rel:wheel:1"])
def test_capslock_with_a_click_or_scroll_is_ctrl_without_esc(logitech, mouse_event):
    rig, kbd, mouse = logitech
    assert rig.run(kbd, ["+f13", 100]) == "+left_ctrl"  # quefrency f13 -> capslock
    mouse.write(mouse_event)
    t.settle()
    assert rig.run(kbd, ["-f13"]) == "-left_ctrl"  # no esc
    assert t.drain(rig.mouse) == ("+btn_left -btn_left" if mouse_event == "btn_left" else "rel:wheel:1")
    assert rig.run(kbd, ["f13"]) == CAPS_ESC  # next tap alone is esc again


def test_capslock_with_mouse_motion_still_taps_esc(logitech):
    rig, kbd, mouse = logitech
    assert rig.run(kbd, ["+f13", 50]) == "+left_ctrl"
    mouse.write("rel:x:5 rel:y:-3")
    t.settle()
    assert rig.run(kbd, [50, "-f13"]) == "-left_ctrl +esc -esc"


def test_mouse_watch_is_idle_while_capslock_is_up(logitech):
    rig, kbd, mouse = logitech
    rig.run(kbd, ["f13"])
    mouse.write("btn_left rel:wheel:1")
    t.settle()
    assert rig.run(kbd, ["f13"]) == CAPS_ESC  # clicks before capslock don't cancel the tap


@pytest.mark.parametrize("key,arrow", [("h", "left"), ("j", "down"), ("k", "up"), ("l", "right")])
@pytest.mark.parametrize("mod,sent", [("capslock", "left_ctrl"), ("left_shift", "left_shift"), ("left_meta", "left_meta")])
def test_alt_hjkl_keeps_other_modifiers(quef, key, arrow, mod, sent):
    rig, dev = quef
    out = str(rig.run(dev, ["+left_alt", 20, f"+{mod}", 100, key, f"-{mod} -left_alt"])).split()
    before = out[: out.index(f"+{arrow}")]
    assert before.count(f"+{sent}") > before.count(f"-{sent}")
    assert before.count("+left_alt") == before.count("-left_alt")  # alt is up for the arrow
    assert f"+{key}" not in out


def test_space_g_is_delete(quef):
    rig, dev = quef
    assert rig.run(dev, ["+space", 100, "g", "-space"]) == "+delete -delete"
