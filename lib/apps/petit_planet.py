import map2
import ctypes
import ctypes.util
import cv2
import glob
import json
import math
import numpy as np
import os
import random
import subprocess
import threading
import time

# Tool wheel: pressing tab opens a radial menu and centers the cursor on screen.
# Tools sit evenly spaced on a circle, listed clockwise starting from the top.
# Selecting = tab, wait for the menu, move the cursor from the center toward the
# tool's angle by WHEEL_RADIUS (fraction of screen height), wait, left click.
# Holding shift/ctrl (on the keyboard) while pressing a bound mouse key can also
# use the tool N times afterwards: EQUIP_DELAY after equipping (if it was needed),
# then a random delay in USE_DELAY between uses.
# Equipped check: the equipped tool is shown in a HUD circle near the bottom
# right. Tools with an icon in TOOL_ICONS (cropped from a 4K screenshot at
# default UI scale) are template matched inside HUD_REGION (fractions of the
# monitor); if found, the wheel selection is skipped. Matching runs at 1/4 of 4K
# resolution and tries ICON_SCALES to tolerate different in-game UI scales.
TOOLS = [
    "fishing_rod",
    "net",
    "shellfish_tongs",
    "mattock",
    "shovel",
    "watering_bucket",
    "paint_roller",
    "nothing",
    "hand",
]
WHEEL_RADIUS = 0.25
MENU_OPEN_DELAY = 0.1
CLICK_DELAY = 0.1
USE_DELAY = (1.0, 1.1)
EQUIP_DELAY = 0.5
TOOL_ICONS = {"mattock": "petit_planet_mattock.png"}
HUD_REGION = (0.8, 0.55, 1.0, 1.0)  # x0, y0, x1, y1
ICON_SCALES = np.linspace(0.7, 1.3, 13)
ICON_THRESHOLD = 0.8
MATCH_SCALE = 0.25
# Auto collect (shift + keypad_6 toggles): a background thread watches
# PICKUP_REGION for the "Pick Up" action bubble text (template matched the same
# way as the tool icons, grayscale) and presses f after a random PICKUP_DELAY,
# if the bubble is still there.
# Perf: grim (wlr-screencopy) makes Hyprland render an extra frame of the
# fullscreen game on every capture, which visibly stutters it at this poll rate.
# Instead the game's Xwayland window is read directly with XGetImage, which
# never involves the compositor. The first hit (all ICON_SCALES, whole region)
# fixes the UI scale and the bubble position; after that only a small box around
# that position (PICKUP_MARGIN, in template sizes) is captured and matched once.
# The loop stops when the app is cleaned up (game window loses focus).
PICKUP_ICON = "petit_planet_pick_up.png"
PICKUP_REGION = (0.5, 0.35, 1.0, 0.85)  # fractions of the game window
PICKUP_MARGIN = (0.25, 1.0)  # x, y
PICKUP_THRESHOLD = 0.8
PICKUP_DELAY = (0.0, 0.1)
PICKUP_POLL = 0.05
PICKUP_SEARCH_POLL = 0.2  # until the first hit, which scans all scales (~50ms)
PICKUP_COOLDOWN = 0.5

ICONS = {
    tool: cv2.resize(
        cv2.imread(os.path.join(os.path.dirname(__file__), path)),
        None, fx=MATCH_SCALE, fy=MATCH_SCALE, interpolation=cv2.INTER_AREA,
    )
    for tool, path in TOOL_ICONS.items()
}
PICKUP = cv2.resize(
    cv2.imread(os.path.join(os.path.dirname(__file__), PICKUP_ICON), cv2.IMREAD_GRAYSCALE),
    None, fx=MATCH_SCALE, fy=MATCH_SCALE, interpolation=cv2.INTER_AREA,
)
PICKUP_SCALED = [
    (s, cv2.resize(PICKUP, None, fx=s, fy=s, interpolation=cv2.INTER_AREA))
    for s in ICON_SCALES
]
# these matches are tiny; OpenCV's default thread pool (one per core) gives no
# speedup and just steals CPU from the game
cv2.setNumThreads(1)


def hyprctl_json(*args):
    return json.loads(subprocess.check_output(["hyprctl", *args, "-j"]))


def active_monitor():
    """(x, y, w, h, scale) of the monitor the active (game) window is on, logical px."""
    monitor_id = hyprctl_json("activewindow")["monitor"]
    m = next(m for m in hyprctl_json("monitors") if m["id"] == monitor_id)
    w, h = m["width"] / m["scale"], m["height"] / m["scale"]
    # odd transforms are rotated 90/270 degrees
    if m["transform"] % 2 == 1:
        w, h = h, w
    return m["x"], m["y"], w, h, m["scale"]


def capture(monitor, region, flags=cv2.IMREAD_COLOR):
    """Screenshot a region (fractions of the monitor), normalized so the screen
    is MATCH_SCALE of 2160px tall."""
    x, y, w, h, scale = monitor
    x0, y0, x1, y1 = region
    geometry = "{},{} {}x{}".format(
        int(x + x0 * w), int(y + y0 * h), int((x1 - x0) * w), int((y1 - y0) * h)
    )
    ppm = subprocess.check_output(["grim", "-g", geometry, "-t", "ppm", "-"])
    img = cv2.imdecode(np.frombuffer(ppm, np.uint8), flags)
    # grim captures physical px
    k = MATCH_SCALE * 2160 / (h * scale)
    return cv2.resize(img, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)


def match_scale(img, template, threshold, scales=ICON_SCALES):
    """First scale at which template is found in img, or None."""
    for s in scales:
        t = cv2.resize(template, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
        if t.shape[0] > img.shape[0] or t.shape[1] > img.shape[1]:
            continue
        result = cv2.matchTemplate(img, t, cv2.TM_CCOEFF_NORMED)
        if cv2.minMaxLoc(result)[1] >= threshold:
            return s
    return None


def is_equipped(tool, monitor):
    if tool not in ICONS:
        return False
    img = capture(monitor, HUD_REGION)
    return match_scale(img, ICONS[tool], ICON_THRESHOLD) is not None


def load_libx11():
    candidates = [ctypes.util.find_library("X11"), "libX11.so.6"]
    # NixOS: no global lib dirs, but some libX11 is always in the store
    candidates += sorted(glob.glob("/nix/store/*-libX11-*/lib/libX11.so.6"), reverse=True)
    for path in candidates:
        if not path:
            continue
        try:
            return ctypes.CDLL(path)
        except OSError:
            pass
    raise OSError("libX11 not found")


class XImage(ctypes.Structure):
    _fields_ = [
        ("width", ctypes.c_int),
        ("height", ctypes.c_int),
        ("xoffset", ctypes.c_int),
        ("format", ctypes.c_int),
        ("data", ctypes.c_void_p),
        ("byte_order", ctypes.c_int),
        ("bitmap_unit", ctypes.c_int),
        ("bitmap_bit_order", ctypes.c_int),
        ("bitmap_pad", ctypes.c_int),
        ("depth", ctypes.c_int),
        ("bytes_per_line", ctypes.c_int),
        ("bits_per_pixel", ctypes.c_int),
    ]


class XWindowAttributes(ctypes.Structure):
    # only the leading fields are read; padded to cover the full struct
    _fields_ = [(f, ctypes.c_int) for f in ("x", "y", "width", "height")] + [
        ("_rest", ctypes.c_char * 256)
    ]


class GameWindow(object):
    """Reads pixels of the game's Xwayland window (physical px) via libX11."""

    ERROR_HANDLER_TYPE = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p)
    # X errors (e.g. window gone) must not kill the process; keep a reference
    error_handler = ERROR_HANDLER_TYPE(lambda display, event: 0)
    x11 = None

    def __init__(self, title="PetitPlanet"):
        if GameWindow.x11 is None:
            x = load_libx11()
            x.XOpenDisplay.restype = ctypes.c_void_p
            x.XOpenDisplay.argtypes = [ctypes.c_char_p]
            x.XCloseDisplay.argtypes = [ctypes.c_void_p]
            x.XDefaultRootWindow.restype = ctypes.c_ulong
            x.XDefaultRootWindow.argtypes = [ctypes.c_void_p]
            x.XQueryTree.argtypes = [
                ctypes.c_void_p, ctypes.c_ulong,
                ctypes.POINTER(ctypes.c_ulong), ctypes.POINTER(ctypes.c_ulong),
                ctypes.POINTER(ctypes.POINTER(ctypes.c_ulong)), ctypes.POINTER(ctypes.c_uint),
            ]
            x.XFetchName.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.POINTER(ctypes.c_void_p)]
            x.XFree.argtypes = [ctypes.c_void_p]
            x.XGetWindowAttributes.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.c_void_p]
            x.XGetImage.restype = ctypes.c_void_p
            x.XGetImage.argtypes = [
                ctypes.c_void_p, ctypes.c_ulong, ctypes.c_int, ctypes.c_int,
                ctypes.c_uint, ctypes.c_uint, ctypes.c_ulong, ctypes.c_int,
            ]
            x.XDestroyImage.argtypes = [ctypes.c_void_p]
            x.XSetErrorHandler(GameWindow.error_handler)
            GameWindow.x11 = x
        self.title = title.encode()
        self.display = self.x11.XOpenDisplay(None)
        if not self.display:
            raise OSError("can't open X display")
        self.window = None
        self.width = self.height = 0

    def close(self):
        if self.display:
            self.x11.XCloseDisplay(self.display)
            self.display = None

    def find(self):
        x, d = self.x11, self.display
        stack = [x.XDefaultRootWindow(d)]
        while stack:
            root, parent = ctypes.c_ulong(), ctypes.c_ulong()
            children, n = ctypes.POINTER(ctypes.c_ulong)(), ctypes.c_uint()
            if not x.XQueryTree(d, stack.pop(), ctypes.byref(root), ctypes.byref(parent),
                                ctypes.byref(children), ctypes.byref(n)):
                continue
            ids = [children[i] for i in range(n.value)]
            if children:
                x.XFree(children)
            for w in ids:
                name = ctypes.c_void_p()
                if x.XFetchName(d, w, ctypes.byref(name)) and name.value:
                    match = ctypes.string_at(name.value) == self.title
                    x.XFree(name)
                    if match:
                        attrs = XWindowAttributes()
                        if x.XGetWindowAttributes(d, w, ctypes.byref(attrs)):
                            self.window, self.width, self.height = w, attrs.width, attrs.height
                            return True
                stack.append(w)
        self.window = None
        return False

    def grab(self, x0, y0, w, h):
        """Grayscale image of a rect in window px, or None."""
        if self.window is None and not self.find():
            return None
        x0, y0 = max(0, int(x0)), max(0, int(y0))
        w, h = min(int(w), self.width - x0), min(int(h), self.height - y0)
        if w <= 0 or h <= 0:
            return None
        ZPixmap, AllPlanes = 2, 0xFFFFFFFF
        ptr = self.x11.XGetImage(self.display, self.window, x0, y0, w, h, AllPlanes, ZPixmap)
        if not ptr:
            self.window = None  # recreated/resized; look it up again next time
            return None
        try:
            im = XImage.from_address(ptr)
            if im.bits_per_pixel != 32:
                return None
            buf = (ctypes.c_uint8 * (im.bytes_per_line * im.height)).from_address(im.data)
            bgra = np.frombuffer(buf, np.uint8).reshape(im.height, im.bytes_per_line // 4, 4)
            return cv2.cvtColor(bgra[:, :im.width], cv2.COLOR_BGRA2GRAY)
        finally:
            self.x11.XDestroyImage(ptr)


class PickupDetector(object):
    def __init__(self):
        self.window = GameWindow()
        self.scale = None  # UI scale, fixed after the first hit
        self.template = None  # PICKUP at that scale
        self.roi = None  # (x, y, w, h) window px around the first hit

    def close(self):
        self.window.close()

    def visible(self):
        win = self.window
        if win.window is None and not win.find():
            return False
        # matching runs at MATCH_SCALE of a 2160px tall window
        k = MATCH_SCALE * 2160 / win.height
        if self.roi is not None:
            img = win.grab(*self.roi)
            if img is None:
                return False
            img = cv2.resize(img, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
            t = self.template
            if t.shape[0] > img.shape[0] or t.shape[1] > img.shape[1]:
                return False
            result = cv2.matchTemplate(img, t, cv2.TM_CCOEFF_NORMED)
            return cv2.minMaxLoc(result)[1] >= PICKUP_THRESHOLD

        x0, y0, x1, y1 = PICKUP_REGION
        rx, ry = x0 * win.width, y0 * win.height
        img = win.grab(rx, ry, (x1 - x0) * win.width, (y1 - y0) * win.height)
        if img is None:
            return False
        img = cv2.resize(img, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
        # take the best scale, not the first above threshold: neighbouring
        # scales also pass but would score marginally on later frames
        best = None
        for s, t in PICKUP_SCALED:
            if t.shape[0] > img.shape[0] or t.shape[1] > img.shape[1]:
                continue
            _, value, _, loc = cv2.minMaxLoc(cv2.matchTemplate(img, t, cv2.TM_CCOEFF_NORMED))
            if value >= PICKUP_THRESHOLD and (best is None or value > best[0]):
                best = (value, s, t, loc)
        if best is None:
            return False
        _, s, t, (mx, my) = best
        # back to window px
        tw, th = t.shape[1] / k, t.shape[0] / k
        mx, my = rx + mx / k, ry + my / k
        ux, uy = PICKUP_MARGIN[0] * tw, PICKUP_MARGIN[1] * th
        self.scale, self.template = s, t
        self.roi = (mx - ux, my - uy, tw + 2 * ux, th + 2 * uy)
        return True


def tool_offset(tool, screen_h):
    """Relative (x, y) cursor offset from the wheel center to the tool."""
    angle = 2 * math.pi * TOOLS.index(tool) / len(TOOLS)
    r = WHEEL_RADIUS * screen_h
    return int(r * math.sin(angle)), int(-r * math.cos(angle))


class app(object):
    name = "petit_planet"

    def focus(window_info):
        return window_info.get("title") == "PetitPlanet"

    def __init__(self, **kwargs):
        self.chain_kbd = kwargs["kbd_chain"]
        self.chain_mouse = kwargs["mouse_chain"]

        mapper_mouse = map2.Mapper()

        # the mouse chain can't see keyboard modifiers, so track them here
        held = set()
        mapper_kbd = map2.Mapper()

        def track_modifiers(key, state):
            for mod in ["shift", "ctrl"]:
                if key.endswith(mod):
                    held.add(mod) if state != "up" else held.discard(mod)
            return True

        mapper_kbd.map_fallback(track_modifiers)
        self.chain_kbd[-1].insert_after(mapper_kbd)

        # release modifiers before every send, so the game never gets shift+tab etc.
        def send(value):
            mapper_kbd.send("{leftshift up}{rightshift up}{leftctrl up}{rightctrl up}")
            mapper_mouse.send(value)

        def select_tool(tool, uses):
            monitor = active_monitor()
            if not is_equipped(tool, monitor):
                x, y = tool_offset(tool, monitor[3])
                send("{tab}")
                time.sleep(MENU_OPEN_DELAY)
                mapper_mouse.send("{relative X " + str(x) + "}")
                mapper_mouse.send("{relative Y " + str(y) + "}")
                time.sleep(CLICK_DELAY)
                send("{btn_left}")
                time.sleep(EQUIP_DELAY)
            for i in range(uses):
                if i:
                    time.sleep(random.uniform(*USE_DELAY))
                send("{btn_left}")

        # one Event per run, so toggling off/on quickly never leaves two loops
        auto_collect = threading.Event()

        def auto_collect_loop(running):
            try:
                detector = PickupDetector()
            except Exception as e:
                running.clear()
                notify("auto collect failed: {}".format(e))
                return
            try:
                while running.is_set():
                    try:
                        if detector.visible():
                            time.sleep(random.uniform(*PICKUP_DELAY))
                            if running.is_set() and detector.visible():
                                mapper_kbd.send("{f}")
                                time.sleep(PICKUP_COOLDOWN)
                                continue
                    except Exception as e:
                        print("petit_planet auto collect:", e)
                        time.sleep(1)
                    time.sleep(PICKUP_POLL if detector.roi else PICKUP_SEARCH_POLL)
            finally:
                detector.close()

        def notify(msg):
            print("petit_planet " + msg)
            subprocess.Popen(["notify-send", "-t", "2000", "Petit Planet", msg])

        def toggle_auto_collect():
            nonlocal auto_collect
            if auto_collect.is_set():
                auto_collect.clear()
                notify("auto collect: off")
            else:
                auto_collect = threading.Event()
                auto_collect.set()
                threading.Thread(target=auto_collect_loop, args=(auto_collect,), daemon=True).start()
                notify("auto collect: on")

        self.stop_auto_collect = lambda: auto_collect.clear()

        def bind(key, tool, shift_uses=0, ctrl_uses=0, shift_fn=None):
            def fn(*args):
                if shift_fn and "shift" in held:
                    return shift_fn()
                uses = shift_uses if "shift" in held else ctrl_uses if "ctrl" in held else 0
                threading.Thread(target=select_tool, args=(tool, uses)).start()

            mapper_mouse.map(key + " down", fn)
            mapper_mouse.nop(key + " repeat")
            mapper_mouse.nop(key + " up")

        bind("keypad_1", "hand")
        bind("keypad_2", "mattock", shift_uses=3, ctrl_uses=5)
        bind("keypad_3", "fishing_rod")
        bind("keypad_4", "net")
        bind("keypad_5", "shovel")
        bind("keypad_6", "shellfish_tongs", shift_fn=toggle_auto_collect)
        bind("keypad_7", "watering_bucket")

        self.chain_mouse[-1].insert_after(mapper_mouse)

    def cleanup(self):
        self.stop_auto_collect()
