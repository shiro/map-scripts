<div align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/logo-dark.svg">
    <img src="assets/logo-light.svg" alt="mappings logo" width="128" height="128">
  </picture>
  <h1>mappings</h1>
  <h3>My keyboard, mouse and gamepad mappings<br />Made by rabbits, powered by <a href="https://github.com/shiro/map2">map2</a>!</h3>

  [![GitHub](https://img.shields.io/badge/GitHub-code-blue?logo=github)](https://github.com/shiro/mappings)
  [![map2](https://img.shields.io/pypi/v/map2?label=map2&color=8839ef&logo=python&logoColor=white)](https://github.com/shiro/map2)
  [![Discord](https://img.shields.io/discord/1178929723208896543?label=Discord&color=5E35B1&logo=discord&logoColor=ffffff)](https://discord.gg/brKgH43XQN)
  [![Donate](https://img.shields.io/badge/Ko--Fi-donate-orange?logo=ko-fi&color=E53935)](https://ko-fi.com/C0C3RTCCI)
</div>

These are the scripts I use every day to remap all of my input devices on Linux. They change all the time and are
made for my own hands, but feel free to grab anything that looks useful!

- Tab, space and capslock are extra layers when held, and still work as normal keys when tapped
- Every keyboard gets its own small file, so all of them feel the same once they're plugged in
- Mappings change with the focused application, from the browser to a bunch of games
- Chords and hotstrings, because reaching for far away keys is no fun
- Gamepads can be remapped too, but are left alone unless a game needs it
- Tests run on fake devices, so I don't lock myself out of my own keyboard (that often)

New to map2? The [official documentation](https://shiro.github.io/map2/) is a better place to start, this repo gets
pretty wild in places.

---

## Try it out

Install map2, clone the repository and run the script of one of my machines:

```bash
pip install map2
git clone https://github.com/shiro/mappings.git
cd mappings
python pc.py
```

map2 needs access to your input devices, the
[installation guide](https://shiro.github.io/map2/getting-started/installation/) explains how to set that up.
Some applications need a few more things such as OpenCV, `shell.nix` has the full list.

Everything is grabbed as soon as the script starts. Hit `Ctrl+C` to stop it and get your normal keyboard back.

## What's inside

```
pc.py proart.py macbook2018.py macbook.py   one script per machine
layers.py                                   global mappings (layers, chords, hotstrings)
devices/keyboards/*.py                      one file per keyboard: which one it is and how to fix its layout
devices/mice/*.py                           one file per mouse
devices/controllers/*.py                    gamepads (the DualSense Edge paddles are %paddle_top_left and so on)
apps/<name>/                                mappings for one application
lib/                                        the framework: runtime, devices, apps, controllers, keys
lib/kit/                                    tools for apps: tasks, input, hyprland, screen, vision, ocr, worker
vendor/pydualsense/                         patched copy of pydualsense
tests/                                      tests with fake devices
```

## How it works

Every key press travels through a chain of map2 nodes, and each one takes care of a single thing:

```
keyboards -> router -> chord -> hyper(%tab) -> space(%space) -> shift_space(%shift_space) -> caps(%caps) -> keys -> app -> text -> keyboard
mice      -> mouse -+-> buttons/motion -> mouse
                    +-> keys (%mouse1..9, ...) -> app
gamepads  (only while an app takes them) -> per-controller nodes  -+-> buttons/axes -> virtual controller (each)
                                                                   +-> keys -> app
```

- The router turns `tab`, `space`, `capslock` into the virtual layer keys `%tab`, `%space`,
  `%caps`. Matching is exact, so shift+tab, ctrl+tab, ctrl+space are plain keys.
- shift+space becomes `%shift_space`: with `;` it's shift+enter, otherwise a space, typed on release
  or right before the next key.
- Arrow-like mappings use `*` sources and keep extra modifiers: space+shift+h = shift+left,
  alt+shift+h = shift+left.
- Placeholder keys are virtual now: `%capslock` (a real capslock from keyboards whose capslock
  key is the layer key), `%mouse1..9` (mouse side buttons), `%paddle_top_left..%paddle_bottom_right` (paddles).
- Every layer is snapshotted after `layers.setup()`; leaving an app restores them.

## Adding a device

Create a file with a filter and, if the keyboard needs it, a `setup` function:

```python
# devices/keyboards/glove80.py
import re

# map2's Reader(filter=...): a path (by-id symlinks work), a dict, a regex, a callable, a list
FILTER = {"name": re.compile("Glove80"), "kind": "keyboard"}

def setup(m):                            # optional; m is a map2.Mapper, set up on first connect
    m.map_key("*esc", "capslock")        # "*": also with modifiers held (they stay on)
    m.map_key("*up", "[")                # so shift+up types {
    m.map("`", "^")
```

One file can cover several devices (split keyboard halves, a receiver's nodes): a FILTER
matching all of them, e.g. `[{"name": "Corne Left"}, {"name": "Corne Right"}]`. They share one
mapper, so shift on one half applies to the other; a half connecting later joins in.

Every file gets a Reader that only watches until the device appears; the mapper and `setup()`
are built on the first connect. Devices are grabbed once no key is held on them.

## Adding an application

Create a package in `apps/` that says which window it is for. Its mappings are active while that window is focused:

```python
# apps/browser/__init__.py
from lib.keys import combo

MATCH = {"class": ("firefox", "chromium")}   # str class, dict of str/regex/tuple, callable, list

def setup(app):
    app.space.map("i", combo("^+tab"))
    app.mouse.map_key("%mouse2", "^t")
```

- `app.workspace_switch_mods("]")`: space types immediately (no tap-on-release delay), the space
  layer (workspaces, arrows, ...) is `]`+key instead. `app.hyper_mods(None)`: tab is just tab
  (or `app.hyper_mods("f20")` to move the hyper layer). None turns either layer off. Any layer,
  incl. `caps`: `app.layer_key("caps", "f20")`.
- `app.kbd` (the app's own Mapper), `app.mouse`, `app.space`, `app.hyper`, `app.caps`,
  `app.chord`, `app.text`, `app.keys`, `app.router`: all restored on blur.
- `app.output_keyboard`, `app.output_mouse`: the output Writers. `write_into(writer, "space")` (from
  `lib.keys`) is a mapping target that skips the rest of the pipeline (no layers, chords, ...):
  `app.router.map("f20", write_into(app.output_keyboard, "space"))` is a space that's never the space
  layer. A key name follows the source key's down/repeat/up; a `{...}` sequence is sent on press.
- `app.device(kinesis)` (a `devices/` module or `"keyboards/kinesis_advantage360"`): Mapper calls
  on that device's own mapper, on top of its `setup()`; applied when it connects if it isn't yet,
  undone on blur. E.g. `app.device(kinesis).map("*backspace", write_into(app.output_keyboard, "space"))`.
- `app.task(fn)`, `app.every(ms, fn)`, `app.after(ms, fn)`, `app.defer(fn)`, `app.press("&x")`,
  `app.worker(argv)`: stopped/released/closed on blur and at shutdown.
- `app.controllers(**writer_opts)`: take the gamepads while focused. Each controller gets a
  virtual clone, or a custom device with map2.Writer's `capabilities=`/`device_name=`, or none
  with `writer=False`. Returns a collection: mapping calls on it go to every controller (also
  ones plugged in later), iterating it gives the connected ones, `each` runs per controller.

```python
from lib.controllers import first_of, hat_keys, stick_keys, stick_mouse, trigger

def setup(app):
    controllers = app.controllers()
    controllers.map_key("btn_tr", "btn_north")
    controllers.map("%paddle_bottom_right", trigger("btn_tr2", "RZ"))   # Edge paddle -> analog trigger
    # opt-in stick/dpad helpers (state is kept per controller):
    controllers.map_absolute(first_of(hat_keys("left", "right", "up", "down"),
                                      stick_keys("a", "d", "w", "s"), stick_mouse(app.io.move)))
    r1 = controllers.add(map2.ModifierMapper, "btn_tr")   # one more node per controller
    r1.map_key("btn_south", "f1")

    @controllers.each                                    # per controller, now and later
    def _(controller):
        controller[r1].map(...)                          # this controller's r1 node
```

Controllers are only grabbed while such an app is focused, so other games read the real device.

## Toolkit

Some games need more than remapping, so `lib.kit` has a few helpers: `tasks` (cancellable Task/sleep/every/after), `io` (keyboard/mouse output through map2's
writers; released on shutdown), `hypr` (hyprctl), `screen` (X11 window / grim capture), `vision`
(template matching), `ocr` (tesseract CLI), `notify`, `worker` (run a library in another
interpreter/nix env, its input still goes through map2). `screen`/`vision`/`ocr` load OpenCV
lazily.

## Working on it

On NixOS (or anything else with Nix), these use the committed `master` of the map2 checkout in `~/project/map2`, which is
how I test new map2 versions before releasing them:

```bash
./run.sh          # stop the map2 service, run pc.py and start the service again afterwards
./run.sh proart   # the same for another machine
./test.sh         # only run for 10 seconds, in case a mapping goes wrong
nix-shell --run "python -m pytest tests -q"   # run the tests, no real devices are touched
```

A new commit in map2 gets built automatically. To build another branch, add `--arg map2Ref '"branch"'` to `nix-shell`; for
a checkout somewhere else, set `MAP2_REPO`.

My everyday setup runs as a systemd service with a released version of map2, the config for that lives in my
[dotfiles](https://github.com/shiro/dotfiles/blob/master/nixos/shared/map2.nix). A few things in the environment matter there:

- `tesseract` has to be in `PATH` for `kit.ocr`
- libhidapi has to be in `LD_LIBRARY_PATH` for the DualSense Edge paddles
- Mario Kart World needs `SDL_JOYSTICK_HIDAPI=0`

Stopping (`Ctrl+C`, `systemctl --user stop map2` or `^+2`) cleans up after itself: apps stop their tasks, held keys are
released and all devices are ungrabbed.

## Authors

- shiro <shiro@usagi.io>
