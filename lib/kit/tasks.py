"""Background work that can be stopped: tasks, timers and a cancellable sleep.

Everything started here is a daemon thread and registered globally, so app switches
(`App` cleanup) and shutdown (`cancel_all`) stop it. Long-running automation should call
`sleep()`/`check()` regularly; both raise `Cancelled` once the task was cancelled, which
unwinds the task cleanly.
"""

import logging
import threading
import time

log = logging.getLogger("mappings")

_local = threading.local()
_live = set()
_live_lock = threading.Lock()


class Cancelled(Exception):
    """Raised inside a task by `sleep()`/`check()` after it was cancelled."""


def _register(obj):
    with _live_lock:
        _live.add(obj)


def _unregister(obj):
    with _live_lock:
        _live.discard(obj)


class Task:
    """Runs `fn(*args, **kwargs)` on a daemon thread; `cancel()` stops it at its next `sleep()`/`check()`."""

    def __init__(self, fn, *args, name=None, on_done=None, **kwargs):
        self.name = name or getattr(fn, "__name__", "task")
        self._stop = threading.Event()
        self._done = threading.Event()
        self._on_done = on_done
        self.error = None
        self.result = None
        _register(self)
        self._thread = threading.Thread(target=self._run, args=(fn, args, kwargs), name=self.name, daemon=True)
        self._thread.start()

    def _run(self, fn, args, kwargs):
        _local.task = self
        try:
            self.result = fn(*args, **kwargs)
        except Cancelled:
            pass
        except Exception as e:
            self.error = e
            log.exception("task %r failed", self.name)
        finally:
            _local.task = None
            self._done.set()
            _unregister(self)
            if self._on_done:
                try:
                    self._on_done(self)
                except Exception:
                    log.exception("on_done of task %r failed", self.name)

    def cancel(self):
        self._stop.set()

    @property
    def cancelled(self):
        return self._stop.is_set()

    @property
    def done(self):
        return self._done.is_set()

    @property
    def running(self):
        return not self._done.is_set()

    def join(self, timeout=None):
        return self._done.wait(timeout)

    def __repr__(self):
        return f"<Task {self.name} {'done' if self.done else 'running'}>"


def current():
    """The Task running on this thread, or None."""
    return getattr(_local, "task", None)


def check():
    """Raise `Cancelled` if the current task was cancelled (no-op outside tasks)."""
    task = current()
    if task is not None and task.cancelled:
        raise Cancelled()


def sleep(seconds):
    """`time.sleep` that wakes up and raises `Cancelled` when the current task is cancelled."""
    task = current()
    if task is None:
        time.sleep(max(0.0, seconds))
        return
    if task._stop.wait(max(0.0, seconds)):
        raise Cancelled()


def seconds_to_millis(seconds):
    """Convert seconds (e.g. from time.monotonic) to milliseconds."""
    return seconds * 1000


def spawn(fn, *args, **kwargs):
    """Start `fn` as a Task (shorthand)."""
    return Task(fn, *args, **kwargs)


class Timer:
    """Calls `fn()` after `ms` milliseconds, then every `ms` if `repeat`. `cancel()` stops it.

    The interval can be changed while running (`timer.interval = 20`).
    """

    def __init__(self, ms, fn, repeat=True, name=None):
        self.interval = ms
        self._fn = fn
        self._repeat = repeat
        self._stop = threading.Event()
        _register(self)
        self._thread = threading.Thread(target=self._run, name=name or "timer", daemon=True)
        self._thread.start()

    def _run(self):
        try:
            next_time = time.monotonic() + self.interval / 1000
            while not self._stop.wait(max(0.0, next_time - time.monotonic())):
                try:
                    self._fn()
                except Cancelled:
                    return
                except Exception:
                    log.exception("timer callback failed")
                if not self._repeat:
                    return
                next_time += self.interval / 1000
                # don't try to catch up after a stall (e.g. suspend)
                if next_time < time.monotonic():
                    next_time = time.monotonic() + self.interval / 1000
        finally:
            _unregister(self)

    def cancel(self):
        self._stop.set()

    @property
    def cancelled(self):
        return self._stop.is_set()


def every(ms, fn):
    """Call `fn()` every `ms` milliseconds until cancelled."""
    return Timer(ms, fn, repeat=True, name="every")


def after(ms, fn):
    """Call `fn()` once after `ms` milliseconds unless cancelled first."""
    return Timer(ms, fn, repeat=False, name="after")


def cancel_all(timeout=0.5):
    """Cancel every task and timer (used at shutdown)."""
    with _live_lock:
        live = list(_live)
    for obj in live:
        obj.cancel()
    deadline = time.monotonic() + timeout
    for obj in live:
        if isinstance(obj, Task):
            obj.join(max(0.0, deadline - time.monotonic()))


class Group:
    """Tracks tasks/timers/cleanups so they can be stopped together (one per active app)."""

    def __init__(self):
        self._items = []
        self._lock = threading.Lock()

    def add(self, item):
        with self._lock:
            self._items.append(item)
        return item

    def task(self, fn, *args, **kwargs):
        return self.add(Task(fn, *args, **kwargs))

    def every(self, ms, fn):
        return self.add(every(ms, fn))

    def after(self, ms, fn):
        return self.add(after(ms, fn))

    def cancel(self):
        with self._lock:
            items, self._items = self._items, []
        for item in reversed(items):
            try:
                item.cancel()
            except Exception:
                log.exception("cancelling %r failed", item)
