# mappings (map2 3.x)

```
pc.py proart.py macbook2018.py macbook.py   one script per machine (runtime.run() + host extras)
layers.py                                   global mappings (layers, chords, hotstrings)
devices/keyboards/*.py                      one file per keyboard: FILTER + setup(m) normalization
devices/mice/*.py                           one file per mouse (setup optional)
devices/controllers/*.py                    gamepad units (DualSense: Edge paddles -> %paddle_top_left %paddle_top_right %paddle_bottom_left %paddle_bottom_right)
apps/<name>/                                per-app mappings, one package per app (split freely)
lib/                                        framework: runtime, devices, apps, controllers, keys
lib/kit/                                    toolkit for apps: tasks, input, hyprland, screen, vision, ocr, worker
vendor/pydualsense/                         vendored + patched (open by hidraw path, daemon thread)
tests/                                      map2.testing tests (no real devices)
```

## Pipeline

```
keyboards -> router -> chord -> hyper(%tab) -> space(%space) -> caps(%caps) -> keys -> app -> text -> keyboard
mice      -> mouse -+-> buttons/motion -> mouse
                    +-> keys (%mouse1..9, ...) -> app
gamepads  (only while an app takes them) -> per-controller nodes  -+-> buttons/axes -> virtual controller (each)
                                                                   +-> keys -> app
```

- The router turns `tab`, `space`, `capslock` into the virtual layer keys `%tab`, `%space`,
  `%caps`. Matching is exact, so shift+tab, ctrl+tab, shift+space are plain keys.
- Arrow-like mappings use `*` sources and keep extra modifiers: space+shift+h = shift+left,
  alt+shift+h = shift+left.
- Placeholder keys are virtual now: `%capslock` (a real capslock from keyboards whose capslock
  key is the layer key), `%mouse1..9` (mouse side buttons), `%paddle_top_left..%paddle_bottom_right` (paddles).
- Every layer is snapshotted after `layers.setup()`; leaving an app restores them.

## Devices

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

## Apps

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

## Toolkit (`lib.kit`)

`tasks` (cancellable Task/sleep/every/after), `io` (keyboard/mouse output through map2's
writers; released on shutdown), `hypr` (hyprctl), `screen` (X11 window / grim capture), `vision`
(template matching), `ocr` (tesseract CLI), `notify`, `worker` (run a library in another
interpreter/nix env, its input still goes through map2). `screen`/`vision`/`ocr` load OpenCV
lazily.

## Running / tests

```sh
./run.sh [host]                                    # stop the service, run <host>.py (pc), restart it after
./test.sh [host]                                   # the same, but only for 10 s (RUN_SECONDS=...)
cached-nix-shell --run "python -m pytest tests -q" # map2.testing only, safe to run anywhere (or nix-shell)
```

`shell.nix` builds map2 3.x from the committed `master` of `~/project/map2` (rebuilt when it gets
a new commit; `--arg map2Ref '"branch"'` for another one) and adds opencv, numpy, requests,
hidapi, pytest, tesseract, grim and notify-send.

Stopping (Ctrl+C, `systemctl --user stop map2`, `^+2`) runs map2's cleanup: app cleanups first
(controllers released, tasks stopped), then every held key is released and devices ungrabbed.

Service environment: `tesseract` must be in the service PATH for `kit.ocr`; libhidapi in
`LD_LIBRARY_PATH` for the Edge paddles; Mario Kart World needs `SDL_JOYSTICK_HIDAPI=0`.
