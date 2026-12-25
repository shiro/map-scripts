"""Screen capture: single Xwayland windows (X11Window) and whole Wayland outputs (grim).

Compositor screenshots (grim) make Hyprland render an extra frame of a fullscreen game per
capture, which stutters it when polling; XGetImage on the X11 window doesn't. Use `X11Window`
for fast polling and `grab_output`/`grab_client` for occasional captures.
"""

import ctypes
import ctypes.util
import glob
import subprocess

import cv2
import numpy as np

from ctypes import POINTER, byref, c_char, c_char_p, c_int, c_uint, c_ulong, c_void_p

from . import hypr


class XImage(ctypes.Structure):
    _fields_ = [
        ("width", c_int),
        ("height", c_int),
        ("xoffset", c_int),
        ("format", c_int),
        ("data", c_void_p),
        ("byte_order", c_int),
        ("bitmap_unit", c_int),
        ("bitmap_bit_order", c_int),
        ("bitmap_pad", c_int),
        ("depth", c_int),
        ("bytes_per_line", c_int),
        ("bits_per_pixel", c_int),
    ]


class XWindowAttributes(ctypes.Structure):
    # only the leading fields are used; padded to cover the full struct
    _fields_ = [(f, c_int) for f in ("x", "y", "width", "height")] + [("_rest", c_char * 256)]


def _load():
    # NixOS has no global lib dirs, so fall back to the store
    paths = [ctypes.util.find_library("X11"), "libX11.so.6"]
    paths += sorted(glob.glob("/nix/store/*-libX11-*/lib/libX11.so.6"), reverse=True)
    for path in filter(None, paths):
        try:
            x = ctypes.CDLL(path)
            break
        except OSError:
            pass
    else:
        raise OSError("libX11 not found")

    x.XOpenDisplay.restype = c_void_p
    x.XOpenDisplay.argtypes = [c_char_p]
    x.XCloseDisplay.argtypes = [c_void_p]
    x.XDefaultRootWindow.restype = c_ulong
    x.XDefaultRootWindow.argtypes = [c_void_p]
    x.XQueryTree.argtypes = [
        c_void_p, c_ulong, POINTER(c_ulong), POINTER(c_ulong),
        POINTER(POINTER(c_ulong)), POINTER(c_uint),
    ]
    x.XFetchName.argtypes = [c_void_p, c_ulong, POINTER(c_void_p)]
    x.XFree.argtypes = [c_void_p]
    x.XGetWindowAttributes.argtypes = [c_void_p, c_ulong, c_void_p]
    x.XGetImage.restype = c_void_p
    x.XGetImage.argtypes = [c_void_p, c_ulong, c_int, c_int, c_uint, c_uint, c_ulong, c_int]
    x.XDestroyImage.argtypes = [c_void_p]
    # X errors (e.g. window gone) would otherwise kill the process
    x.XSetErrorHandler(_ignore_errors)
    return x


_ignore_errors = ctypes.CFUNCTYPE(c_int, c_void_p, c_void_p)(lambda display, event: 0)
_x11 = None


class X11Window(object):
    """Pixels of an (Xwayland) window found by title. One per thread (Xlib displays aren't
    shared). Coordinates are window px."""

    def __init__(self, title):
        global _x11
        self.title = title.encode() if isinstance(title, str) else title
        if _x11 is None:
            _x11 = _load()
        self.display = _x11.XOpenDisplay(None)
        if not self.display:
            raise OSError("can't open X display")
        self.window = None
        self.width = self.height = 0

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    def close(self):
        if self.display:
            _x11.XCloseDisplay(self.display)
            self.display = None

    def find(self):
        if self.window is not None:
            return True
        stack = [_x11.XDefaultRootWindow(self.display)]
        while stack:
            root, parent = c_ulong(), c_ulong()
            children, n = POINTER(c_ulong)(), c_uint()
            if not _x11.XQueryTree(self.display, stack.pop(), byref(root), byref(parent),
                                   byref(children), byref(n)):
                continue
            ids = children[:n.value]
            if children:
                _x11.XFree(children)
            for w in ids:
                if self._title(w) == self.title:
                    attrs = XWindowAttributes()
                    if _x11.XGetWindowAttributes(self.display, w, byref(attrs)):
                        self.window, self.width, self.height = w, attrs.width, attrs.height
                        return True
                stack.append(w)
        return False

    def _title(self, w):
        name = c_void_p()
        if not _x11.XFetchName(self.display, w, byref(name)) or not name.value:
            return None
        title = ctypes.string_at(name.value)
        _x11.XFree(name)
        return title

    def grab(self, x, y, w, h):
        """BGR image of a rect, or None."""
        if not self.find():
            return None
        x, y = max(0, int(x)), max(0, int(y))
        w, h = min(int(w), self.width - x), min(int(h), self.height - y)
        if w <= 0 or h <= 0:
            return None
        ZPixmap, AllPlanes = 2, 0xFFFFFFFF
        ptr = _x11.XGetImage(self.display, self.window, x, y, w, h, AllPlanes, ZPixmap)
        if not ptr:
            self.window = None  # recreated or resized, look it up again
            return None
        try:
            im = XImage.from_address(ptr)
            if im.bits_per_pixel != 32:
                return None
            buf = (ctypes.c_uint8 * (im.bytes_per_line * im.height)).from_address(im.data)
            bgra = np.frombuffer(buf, np.uint8).reshape(im.height, im.bytes_per_line // 4, 4)
            return cv2.cvtColor(bgra[:, :im.width], cv2.COLOR_BGRA2BGR)
        finally:
            _x11.XDestroyImage(ptr)

    def grab_region(self, region):
        """(image, origin) for a region given as (x0, y0, x1, y1) window fractions."""
        if not self.find():
            return None, None
        x0, y0, x1, y1 = region
        origin = (x0 * self.width, y0 * self.height)
        img = self.grab(*origin, (x1 - x0) * self.width, (y1 - y0) * self.height)
        return img, origin


def grab_output(name=None):
    """BGR image of a whole monitor (physical pixels) via grim; name None = active window's monitor."""
    if name is None:
        name = hypr.monitor_of()["name"]
    out = subprocess.run(["grim", "-t", "png", "-o", name, "-"], capture_output=True, check=True).stdout
    img = cv2.imdecode(np.frombuffer(out, np.uint8), cv2.IMREAD_COLOR)
    if img is None:
        raise RuntimeError("grim returned no image for output %r" % name)
    return img


def grab_client(title=None, cls=None):
    """(img, origin) of a window: its monitor screenshot cropped to the window rect.

    `origin` is the crop's top-left in the monitor screenshot (physical px).
    """
    client = hypr.find_client(title=title, cls=cls)
    if client is None:
        raise RuntimeError("window not found: %r" % (title or cls))
    monitor = hypr.monitor_of(client)
    img = grab_output(monitor["name"])
    scale = monitor["scale"]
    x, y, w, h = hypr.window_rect(client)
    x0, y0 = max(0, round((x - monitor["x"]) * scale)), max(0, round((y - monitor["y"]) * scale))
    x1, y1 = round((x - monitor["x"] + w) * scale), round((y - monitor["y"] + h) * scale)
    return img[y0:y1, x0:x1], (x0, y0)
