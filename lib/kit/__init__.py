"""Reusable toolkit for the mappings: tasks, input, Hyprland, screen/vision/OCR, workers.

`screen`, `vision`, `ocr` and `worker` are loaded on first access so importing `lib.kit`
doesn't pull in OpenCV/NumPy.
"""

import importlib

from . import hypr, io, tasks
from .notify import notify
from .proc import sh, spawn_cmd
from .tasks import Cancelled, Task, after, check, every, sleep

_lazy = ("screen", "vision", "ocr", "worker")


def __getattr__(name):
    if name in _lazy:
        module = importlib.import_module("." + name, __name__)
        globals()[name] = module
        return module
    raise AttributeError("module %r has no attribute %r" % (__name__, name))


def __dir__():
    return sorted(set(globals()) | set(_lazy))
