"""Per-app mappings: discovery, MATCH semantics, what `setup(app)` can do and the App/Manager
lifecycle. Tests use throwaway apps (`rig.app(...)`), never the bindings of the apps in apps/."""

import re
import subprocess

import pytest
from map2 import testing as t

from conftest import spec_of
from lib import apps as apps_mod
from lib.apps import matches
from lib.keys import combo, hold_tap, run, write_into

HYPER_A = "+left_alt +left_meta +left_shift +a -a -left_shift -left_meta -left_alt"


def win(cls="", title="", instance=""):
    return {"class": cls, "title": title, "instance": instance}


def current_name(rig):
    return rig.apps.current.name if rig.apps.current else None


@pytest.fixture
def popen(monkeypatch):
    calls = []
    monkeypatch.setattr(subprocess, "Popen", lambda argv, **kw: calls.append(list(argv)))
    return calls


# discovery -----------------------------------------------------------------------------------------
def test_every_app_in_apps_dir_loads_and_sets_up(logitech, caplog):
    """Smoke test for apps/: each imports, has a MATCH and its setup() runs (bindings not checked)."""
    rig, _, _ = logitech
    specs = apps_mod.discover()
    assert specs
    assert "can't load app" not in caplog.text
    for spec in specs:
        rig.apps.activate(spec, win(spec.name))
        assert rig.apps.current is not None, f"setup of {spec.name} failed:\n{caplog.text}"
        rig.apps.deactivate()


def test_discovery_skips_apps_that_fail_to_import(tmp_path, caplog):
    pkg = tmp_path / "fakeapps"
    (pkg / "good").mkdir(parents=True)
    (pkg / "bad").mkdir()
    (pkg / "nomatch").mkdir()
    (pkg / "__init__.py").write_text("")
    (pkg / "good" / "__init__.py").write_text("MATCH = 'good'\n")
    (pkg / "bad" / "__init__.py").write_text("import module_that_does_not_exist\nMATCH = 'bad'\n")
    (pkg / "nomatch" / "__init__.py").write_text("X = 1\n")
    import sys

    sys.path.insert(0, str(tmp_path))
    try:
        specs = apps_mod.discover(str(pkg), "fakeapps")
    finally:
        sys.path.remove(str(tmp_path))
        for m in [m for m in sys.modules if m.startswith("fakeapps")]:
            del sys.modules[m]
    assert [s.name for s in specs] == ["good"]
    assert "can't load app bad" in caplog.text


def test_discovery_orders_by_priority_then_name():
    specs = [spec_of("b"), spec_of("a"), spec_of("z", PRIORITY=5)]
    specs.sort(key=lambda s: -s.priority)
    assert [s.name for s in specs] == ["z", "b", "a"]  # the sort discover() uses is stable


# MATCH semantics -----------------------------------------------------------------------------------
@pytest.mark.parametrize(
    "spec,window,expected",
    [
        ("kitty", win("kitty"), True),
        ("kitty", win("kitty2"), False),
        ("kitty", win("Kitty"), False),
        ({"class": ("firefox", "chromium")}, win("chromium"), True),
        ({"class": ("firefox", "chromium")}, win("foot"), False),
        ({"class": re.compile(r"^steam_app_\d+$")}, win("steam_app_123"), True),
        ({"class": re.compile(r"^steam_app_\d+$")}, win("steam_app_x"), False),
        (re.compile("fire"), win("firefox"), True),
        ({"title": "Game"}, win("steam_proton", "Game   "), True),  # stripped
        ({"title": "Game"}, win("steam_proton", "  Game"), True),
        ({"title": "Game"}, win("steam_proton", "Game 2"), False),
        ({"class": "foo", "title": "bar"}, win("foo", "bar"), True),
        ({"class": "foo", "title": "bar"}, win("foo", "baz"), False),  # all fields must match
        ({"instance": "Navigator"}, win("x", "", "Navigator"), True),
        ({"title": "x"}, {"class": "x"}, False),  # missing field
        (lambda w: w["class"].startswith("steam_app"), win("steam_app_9"), True),
        (["kitty", {"title": "vim"}], win("foot", "vim"), True),  # list: any
        (["kitty", {"title": "vim"}], win("foot", "nano"), False),
        (None, win("kitty"), False),
    ],
)
def test_match_semantics(spec, window, expected):
    assert matches(spec, window) is expected


def test_failing_match_callable_is_a_non_match(caplog):
    def broken(window):
        raise RuntimeError("nope")

    assert spec_of("x", MATCH=broken).matches(win("x")) is False
    assert "MATCH of app x failed" in caplog.text


def test_manager_picks_by_priority(logitech):
    rig, _, _ = logitech
    rig.app("low", MATCH="kitty", PRIORITY=0, focus=False)
    rig.app("high", MATCH="kitty", PRIORITY=9, focus=False)
    rig.focus("kitty")
    assert current_name(rig) == "high"


def test_title_match_activates_the_app(logitech):
    rig, _, _ = logitech
    rig.app("game", MATCH={"title": "Game"}, focus=False)
    rig.focus("steam_proton", "Game   ")
    assert current_name(rig) == "game"


# what setup(app) can map ----------------------------------------------------------------------------
def tabby(app):
    app.mouse.map_key("%mouse2", "^t")
    app.space.map("i", combo("^+tab"))
    app.chord.map(["w", "e"], combo("!d"))


def test_mouse_side_button_mapping(logitech):
    rig, _, mouse = logitech
    rig.app("tabby", tabby)
    assert rig.run(mouse, ["f14"]) == "+left_ctrl +t -t -left_ctrl"


def test_mouse_side_buttons_map_to_keys(logitech):
    rig, _, mouse = logitech

    def setup(app):
        for button, key in zip(["%mouse1", "%mouse2", "%mouse3", "%mouse4", "%mouse5"], ["left_shift", "v", "tab", "esc", "space"]):
            app.mouse.map_key(button, key)

    rig.app("buttons", setup)
    assert rig.run(mouse, ["f13"]) == "+left_shift -left_shift"
    assert rig.run(mouse, ["f14"]) == "+v -v"
    assert rig.run(mouse, ["f15"]) == "+tab -tab"
    assert rig.run(mouse, ["f16"]) == "+esc -esc"
    assert rig.run(mouse, ["f17"]) == "+space -space"


def test_mouse_hold_tap_holds_the_modifier_while_pressed(logitech):
    rig, _, mouse = logitech
    rig.app("holdtap", lambda app: app.mouse.map("%mouse1", hold_tap("^pagedown", repeat=False)))
    assert rig.run(mouse, ["+f13"]) == "+left_ctrl +pagedown -pagedown"
    assert rig.run(mouse, ["-f13"]) == "-left_ctrl"


def test_space_layer_mapping(logitech):
    rig, kbd, _ = logitech
    rig.app("tabby", tabby)
    assert rig.run(kbd, ["+space", 100, "i", "-space"]) == "+left_ctrl +left_shift +tab -tab -left_shift -left_ctrl"


def test_chord_mapping_and_its_keys_alone(logitech):
    rig, kbd, _ = logitech
    rig.app("tabby", tabby)
    assert rig.run(kbd, ["+w", 10, "+e", 10, "-w -e"]) == "+left_alt +d -d -left_alt"
    assert rig.run(kbd, ["w"]) == "+w -w"


def test_kbd_mapping_only_while_focused(logitech):
    rig, kbd, _ = logitech
    combo_keys = ["+left_ctrl +left_shift", "+p", 60, "-p -left_shift -left_ctrl"]
    rig.app("term", lambda app: app.kbd.map("^+p", "{f12}"))
    out = str(rig.run(kbd, combo_keys))
    assert "+f12 -f12" in out and "+p" not in out
    rig.focus("other")
    assert "f12" not in str(rig.run(kbd, combo_keys))


def test_hyper_layer_mapping_runs_a_command(logitech, popen):
    rig, kbd, _ = logitech
    rig.app("closer", lambda app: app.hyper.map("y", run("hyprctl", "dispatch", "x")))
    assert rig.run(kbd, ["+tab", 100, "y", "-tab"]) == ""
    assert popen == [["hyprctl", "dispatch", "x"]]
    rig.blur()
    assert rig.run(kbd, ["+tab", 100, "y", "-tab"]) == "+left_alt +left_meta +left_shift +y -y -left_shift -left_meta -left_alt"
    assert len(popen) == 1


def test_blur_restores_global_mappings(logitech):
    rig, kbd, mouse = logitech
    rig.app("tabby", tabby)
    rig.blur()
    assert current_name(rig) is None
    assert rig.run(mouse, ["f14"]) == ""  # %mouse2 does nothing again
    assert rig.run(kbd, ["+space", 100, "i", "-space"]) == "+i -i"  # no global space+i
    assert rig.run(kbd, ["+w", 10, "+e", 10, "-w -e"]) == "+w -w +e -e"  # chord gone


def test_switching_apps_swaps_mappings(logitech):
    rig, kbd, mouse = logitech
    rig.app("tabby", tabby, focus=False)
    rig.app("words", lambda app: app.space.map("i", combo("!left")))
    assert rig.run(kbd, ["+space", 100, "i", "-space"]) == "+left_alt +left -left -left_alt"
    assert rig.run(mouse, ["f14"]) == ""
    rig.focus("tabby")
    assert rig.run(kbd, ["+space", 100, "i", "-space"]) == "+left_ctrl +left_shift +tab -tab -left_shift -left_ctrl"
    assert rig.run(mouse, ["f14"]) == "+left_ctrl +t -t -left_ctrl"
    rig.focus("words")
    assert rig.run(mouse, ["f14"]) == ""  # tabby's mouse mapping is gone


def test_refocusing_the_same_app_keeps_it_active(logitech):
    rig, _, _ = logitech
    rig.app("same", MATCH={"class": "same"}, focus=False)
    rig.focus("same", "one")
    app = rig.apps.current
    rig.focus("same", "two")
    assert rig.apps.current is app
    assert app.window["title"] == "two"


def test_unmatched_window_has_no_app(logitech):
    rig, _, _ = logitech
    rig.app("some", focus=False)
    rig.focus("foot")
    assert rig.apps.current is None


# write_into (straight to the output writers) --------------------------------------------------------
def test_write_into_skips_the_layers_and_follows_the_source_key(logitech):
    rig, kbd, _ = logitech
    rig.app("direct", lambda app: app.router.map("f20", write_into(app.output_keyboard, "space")))
    kbd.write("+f20")
    t.settle()
    assert t.drain(rig.kbd) == "+space"  # immediate: not the space layer
    assert rig.run(kbd, [100, "h"]) == "+h -h"  # no arrow: no layer held
    assert rig.run(kbd, ["-f20"]) == "-space"
    assert rig.run(kbd, ["+space", 100, "h", "-space"]) == "+left -left"  # real space: still the layer


def test_write_into_sequence_is_sent_on_press(logitech):
    rig, kbd, _ = logitech
    rig.app("direct", lambda app: app.router.map("f20", write_into(app.output_keyboard, "{left_ctrl down}b{left_ctrl up}")))
    assert rig.run(kbd, ["+f20"]) == "+left_ctrl +b -b -left_ctrl"
    assert rig.run(kbd, ["-f20"]) == ""


def test_write_into_output_mouse(logitech):
    rig, _, mouse = logitech
    rig.app("direct", lambda app: app.mouse.map("%mouse1", write_into(app.output_mouse, "btn_left")))
    assert rig.run(mouse, ["f13"], writer=rig.mouse) == "+btn_left -btn_left"
    assert rig.run(mouse, ["f13"]) == ""  # nothing on the keyboard


# workspace_switch_mods / hyper_mods ------------------------------------------------------------------
def assert_immediate(rig, kbd, key):
    """`key` is a plain key: down/up come through right away (no tap-on-release delay)."""
    kbd.write(f"+{key}")
    t.settle()
    assert t.drain(rig.kbd) == f"+{key}"
    kbd.write(f"-{key}")
    t.settle()
    assert t.drain(rig.kbd) == f"-{key}"


def assert_held_back(rig, kbd, key):
    """`key` holds a layer again: it's only typed once it's known to be a tap."""
    kbd.write(f"+{key}")
    t.settle()
    assert t.drain(rig.kbd) == ""
    kbd.write(f"-{key}")
    t.settle()
    assert t.drain(rig.kbd) == f"+{key} -{key}"


def test_hyper_mods_none_makes_tab_plain_until_blur(logitech):
    rig, kbd, _ = logitech
    rig.app("notab", lambda app: app.hyper_mods(None))
    assert_immediate(rig, kbd, "tab")
    rig.blur()
    assert_held_back(rig, kbd, "tab")


def test_workspace_switch_mods_alt(logitech):
    rig, kbd, _ = logitech
    rig.app("altspace", lambda app: app.workspace_switch_mods("alt"))
    assert_immediate(rig, kbd, "space")
    assert rig.run(kbd, ["+left_alt", 100, "+a", 60, "-a -left_alt"]) == HYPER_A
    assert rig.run(kbd, ["+left_alt", 100, "h", "-left_alt"]) == "+left -left"
    assert rig.run(kbd, ["left_alt"]) == "+left_alt -left_alt"


# moving the space layer (app.workspace_switch_mods("]")) -------------------------------------------------------------------------------
@pytest.fixture
def moved_space(logitech):
    rig, kbd, mouse = logitech
    rig.apps.specs.insert(0, spec_of("fakeapp", lambda app: app.workspace_switch_mods("]"), MATCH="fakeapp"))
    rig.focus("fakeapp")
    assert current_name(rig) == "fakeapp"
    return rig, kbd, mouse


def test_moved_space_layer_space_is_a_plain_key(moved_space):
    rig, kbd, _ = moved_space
    kbd.write("+space")
    t.settle()
    assert t.drain(rig.kbd) == "+space"  # immediate: no tap-on-release delay
    kbd.write("-space")
    t.settle()
    assert t.drain(rig.kbd) == "-space"


def test_moved_space_layer_right_bracket_layer_gives_hyper(moved_space):
    rig, kbd, _ = moved_space
    assert rig.run(kbd, ["+rightbrace", 100, "+a", 60, "-a -rightbrace"]) == (
        "+left_alt +left_meta +left_shift +a -a -left_shift -left_meta -left_alt"
    )


def test_moved_space_layer_right_bracket_layer_arrows(moved_space):
    rig, kbd, _ = moved_space
    assert rig.run(kbd, ["+rightbrace", 100, "h", "-rightbrace"]) == "+left -left"


def test_moved_space_layer_right_bracket_tap_types_bracket(moved_space):
    rig, kbd, _ = moved_space
    assert rig.run(kbd, ["rightbrace"]) == "+rightbrace -rightbrace"


def test_moved_space_layer_blur_makes_space_a_layer_again(moved_space):
    rig, kbd, _ = moved_space
    rig.blur()
    kbd.write("+space")
    t.settle()
    assert t.drain(rig.kbd) == ""
    kbd.write("-space")
    t.settle()
    assert t.drain(rig.kbd) == "+space -space"
    assert rig.run(kbd, ["+space", 100, "h", "-space"]) == "+left -left"


def test_space_layer_can_move_to_any_key(logitech):
    rig, kbd, _ = logitech
    rig.apps.specs.insert(0, spec_of("g2", lambda app: app.workspace_switch_mods("backslash"), MATCH="g2"))
    rig.focus("g2")
    assert rig.run(kbd, ["+backslash", 100, "j", "-backslash"]) == "+down -down"


# lifecycle -----------------------------------------------------------------------------------------
def test_app_whose_setup_raises_leaves_global_layers_intact(logitech, caplog):
    rig, kbd, _ = logitech

    def setup(app):
        app.space.map_key("h", "x")  # half-applied before the failure
        app.plain("tab")
        raise RuntimeError("bad app")

    rig.apps.specs.insert(0, spec_of("broken", setup, MATCH="broken"))
    rig.focus("broken")
    assert rig.apps.current is None
    assert "setup of app broken failed" in caplog.text
    assert rig.run(kbd, ["+space", 100, "h", "-space"]) == "+left -left"
    assert rig.run(kbd, ["tab"]) == "+tab -tab"
    kbd.write("+tab")
    t.settle()
    assert t.drain(rig.kbd) == ""  # tab is a layer key again
    kbd.write("-tab")
    t.settle()


def test_app_tasks_and_timers_are_cancelled_on_blur(logitech):
    rig, _, _ = logitech
    made = {}

    def setup(app):
        made["every"] = app.every(10_000, lambda: None)
        made["after"] = app.after(10_000, lambda: None)
        made["task"] = app.task(lambda: __import__("lib.kit.tasks", fromlist=["x"]).sleep(30))

    rig.apps.specs.insert(0, spec_of("busy", setup, MATCH="busy"))
    rig.focus("busy")
    assert not any(x.cancelled for x in made.values())
    rig.blur()
    assert all(x.cancelled for x in made.values())
    made["task"].join(2)
    assert made["task"].done


def test_app_every_stops_firing_after_blur(logitech):
    import time

    rig, _, _ = logitech
    count = []

    rig.apps.specs.insert(0, spec_of("ticker", lambda app: app.every(5, lambda: count.append(1)), MATCH="ticker"))
    rig.focus("ticker")
    deadline = time.monotonic() + 2
    while not count and time.monotonic() < deadline:
        time.sleep(0.005)
    assert count
    rig.blur()
    time.sleep(0.03)
    seen = len(count)
    time.sleep(0.05)
    assert len(count) == seen


def test_app_press_is_released_on_blur(logitech):
    rig, _, _ = logitech
    rig.apps.specs.insert(0, spec_of("holder", lambda app: app.press("left_shift"), MATCH="holder"))
    rig.focus("holder")
    assert t.drain(rig.kbd) == "+left_shift"
    rig.blur()
    assert t.drain(rig.kbd) == "-left_shift"


def test_app_virtual_modifier_press_is_tracked_and_released_on_blur(logitech):
    rig, kbd, _ = logitech
    rig.apps.specs.insert(0, spec_of("virt", lambda app: app.press("&x"), MATCH="virt"))
    rig.focus("virt")
    app = rig.apps.current
    assert app._held == ["&x"]
    rig.blur()
    assert app._held == []
    assert t.drain(rig.kbd) == ""  # virtual modifiers never reach the keyboard
    assert rig.run(kbd, ["a"]) == "+a -a"


def test_app_release_and_defer_callbacks(logitech):
    rig, _, _ = logitech
    order = []

    def setup(app):
        app.defer(lambda: order.append("first"))
        app.defer(lambda: order.append("second"))
        app.press("left_ctrl")
        app.release("left_ctrl")

    rig.apps.specs.insert(0, spec_of("deferrer", setup, MATCH="deferrer"))
    rig.focus("deferrer")
    assert t.drain(rig.kbd) == "+left_ctrl -left_ctrl"
    rig.blur()
    assert order == ["second", "first"]  # reverse registration order
    assert t.drain(rig.kbd) == ""


def test_failing_defer_does_not_stop_other_cleanup(logitech, caplog):
    rig, _, _ = logitech
    done = []

    def setup(app):
        app.defer(lambda: done.append(1))
        app.defer(lambda: 1 / 0)

    rig.apps.specs.insert(0, spec_of("fragile", setup, MATCH="fragile"))
    rig.focus("fragile")
    rig.blur()
    assert done == [1]


def test_none_turns_space_and_hyper_layers_off(logitech):
    rig, kbd, _ = logitech
    rig.apps.specs.insert(0, spec_of("plainer", lambda app: (app.hyper_mods(None), app.workspace_switch_mods(None)), MATCH="plainer"))
    rig.focus("plainer")
    kbd.write("+space")
    t.settle()
    assert t.drain(rig.kbd) == "+space"
    kbd.write("-space")
    t.settle()


def test_layer_key_caps_off_makes_capslock_plain(logitech):
    rig, kbd, _ = logitech
    rig.apps.specs.insert(0, spec_of("nocaps", lambda app: app.layer_key("caps", None), MATCH="nocaps"))
    rig.focus("nocaps")
    assert rig.run(kbd, ["capslock"]) == "+capslock -capslock"


def test_layer_key_moved_caps_still_taps_esc(logitech):
    rig, kbd, _ = logitech
    rig.apps.specs.insert(0, spec_of("f13caps", lambda app: app.layer_key("caps", "f20"), MATCH="f13caps"))
    rig.focus("f13caps")
    assert rig.run(kbd, ["f20"]) == "+left_ctrl -left_ctrl +esc -esc"


def test_hyper_mods_moves_hyper_layer(logitech):
    rig, kbd, _ = logitech
    rig.apps.specs.insert(0, spec_of("f20hyper", lambda app: app.hyper_mods("f20"), MATCH="f20hyper"))
    rig.focus("f20hyper")
    assert rig.run(kbd, ["+f20", 100, "+a", 60, "-a -f20"]) == (
        "+left_alt +left_meta +left_shift +a -a -left_shift -left_meta -left_alt"
    )
    assert rig.run(kbd, ["f20"]) == "+f20 -f20"
    assert rig.run(kbd, ["tab"]) == "+tab -tab"


def test_write_into_as_map_click_taps(logitech):
    rig, kbd, _ = logitech
    rig.app("direct", lambda app: app.space.map_click(write_into(app.output_keyboard, "f5")))
    assert rig.run(kbd, ["space"]) == "+f5 -f5"


# app.device (overrides on a device unit's mapper) ----------------------------------------------------
QUEF = ("Keebio Quefrency Rev. 2", dict(path="/dev/input/event210", kind="keyboard"))  # f13 -> capslock


def device_override(app):
    app.device("keyboards/quefrency").map("*f13", write_into(app.output_keyboard, "space"))


def test_device_override_applies_while_focused_and_is_undone_on_blur(logitech):
    rig, kbd, _ = logitech
    rig.app("dev", device_override)
    assert rig.run(kbd, ["+f13"]) == "+space"  # plain space, not the caps layer
    assert rig.run(kbd, ["-f13"]) == "-space"
    assert rig.run(kbd, ["+space", 100, "h", "-space"]) == "+left -left"  # space keeps its layer
    rig.blur()
    assert rig.run(kbd, ["f13"]) == "+left_ctrl -left_ctrl +esc -esc"  # back to capslock (caps tap)


def test_device_override_accepts_the_module(logitech):
    from devices.keyboards import quefrency

    rig, kbd, _ = logitech
    rig.app("dev", lambda app: app.device(quefrency).map_key("a", "b"))
    assert rig.run(kbd, ["a"]) == "+b -b"


def test_device_override_waits_for_the_device_to_connect():
    from conftest import make_rig

    rig, _ = make_rig()
    rig.app("dev", device_override)
    kbd = t.add_device(*QUEF[:1], **QUEF[1])
    t.settle()
    assert rig.run(kbd, ["f13"]) == "+space -space"
    rig.blur()
    assert rig.run(kbd, ["f13"]) == "+left_ctrl -left_ctrl +esc -esc"


def test_device_override_for_an_unknown_unit_fails_setup(logitech, caplog):
    rig, _, _ = logitech
    rig.app("dev", lambda app: app.device("keyboards/nope"), focus=False)
    rig.focus("dev")
    assert rig.apps.current is None
    assert "no device unit 'keyboards/nope'" in caplog.text


def test_plain_space_keeps_shift_space_immediate_until_blur(quef):
    rig, kbd = quef
    rig.app("plainspace", lambda app: app.workspace_switch_mods(None))
    kbd.write("+left_shift +space")
    t.settle()  # no timers advanced: must already be out
    assert t.drain(rig.kbd) == "+left_shift +space"
    kbd.write("-space -left_shift")
    t.settle()
    assert t.drain(rig.kbd) == "-space -left_shift"
    rig.blur()
    assert rig.run(kbd, ["+left_shift +space", "semicolon", "-space -left_shift"]) == "+left_shift +enter -enter -left_shift"
