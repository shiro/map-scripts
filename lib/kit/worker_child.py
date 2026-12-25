"""Child side of lib/kit/worker.py. STDLIB ONLY: runs under a foreign interpreter.

    python worker_child.py --module drebin --path /home/shiro/project/drebin

Imports the module, then serves `call`/`cancel` requests from stdin. The module can
`import map2_worker` to get `input` (remote Input proxy), `sleep`, `check`, `Cancelled`, `notify`.
Protocol: JSON lines; stdout is reserved for it (prints of the library go to stderr).
"""

import argparse
import importlib
import json
import os
import sys
import threading
import traceback
import types

INPUT_METHODS = (
    "send", "press", "release", "tap", "combo", "type", "type_unicode",
    "mouse_down", "mouse_up", "click", "double_click", "move", "scroll", "move_to", "release_all",
)
# these run even while cancelled (cleanup in `finally` blocks must still release keys)
CLEANUP_METHODS = ("release", "mouse_up", "release_all")


class Cancelled(Exception):
    """Raised by sleep()/check()/input calls after the job was cancelled."""


_out = None  # protocol channel (the real stdout)
_out_lock = threading.Lock()
_cancel = threading.Event()
_pending = {}  # rid -> [Event, error, woken_by_cancel]
_pending_lock = threading.Lock()
_next_rid = [0]


def _emit(msg):
    with _out_lock:
        _out.write(json.dumps(msg) + "\n")
        _out.flush()


def check():
    if _cancel.is_set():
        raise Cancelled()


def sleep(seconds):
    if _cancel.wait(max(0.0, seconds)):
        raise Cancelled()


def notify(msg, title="map2", ms=3000):
    _emit({"op": "notify", "msg": str(msg), "title": title, "ms": ms})


def log(msg, level="info"):
    _emit({"op": "log", "level": level, "msg": str(msg)})


def _remote_call(method, args, kwargs):
    if method not in CLEANUP_METHODS:
        check()
    with _pending_lock:
        _next_rid[0] += 1
        rid = _next_rid[0]
        entry = _pending[rid] = [threading.Event(), None, False]
    _emit({"op": "input", "rid": rid, "method": method, "args": list(args), "kwargs": kwargs})
    entry[0].wait()
    with _pending_lock:
        _pending.pop(rid, None)
    if entry[2]:
        raise Cancelled()
    if entry[1]:
        raise RuntimeError(entry[1])


class RemoteInput:
    """Same methods as the kit `Input`; every call runs in the parent and returns when done."""

    def __getattr__(self, name):
        if name not in INPUT_METHODS:
            raise AttributeError(name)
        return lambda *args, **kwargs: _remote_call(name, args, kwargs)


def _cancel_job():
    _cancel.set()
    with _pending_lock:
        for entry in _pending.values():
            entry[2] = True
            entry[0].set()


def _ack(msg):
    with _pending_lock:
        entry = _pending.get(msg.get("rid"))
        if entry is not None:
            entry[1] = msg.get("error")
            entry[0].set()


def _resolve(module, name):
    obj = module
    for part in name.split("."):
        obj = getattr(obj, part)
    return obj


class Runner:
    def __init__(self, module):
        self.module = module
        self.thread = None

    def start(self, job_id, fn_name, args):
        # never block the reader loop: it must keep delivering acks to the job being stopped
        previous = self.thread
        if previous is not None and previous.is_alive():
            _cancel_job()
        self.thread = threading.Thread(target=self._run, args=(previous, job_id, fn_name, args), daemon=True)
        self.thread.start()

    def _run(self, previous, job_id, fn_name, args):
        if previous is not None:
            previous.join(5)
            if previous.is_alive():
                log("previous job did not stop in 5s", "warning")
        _cancel.clear()
        error = None
        try:
            _resolve(self.module, fn_name)(*args)
        except Cancelled:
            pass
        except BaseException:
            error = traceback.format_exc()
        _emit({"op": "done", "id": job_id, "error": error, "cancelled": _cancel.is_set()})


def main():
    global _out
    ap = argparse.ArgumentParser()
    ap.add_argument("--module", required=True)
    ap.add_argument("--path", action="append", default=[])
    opts = ap.parse_args()

    # keep the real stdout for the protocol, send everything else the library prints to stderr
    _out = os.fdopen(os.dup(1), "w", encoding="utf-8")
    os.dup2(2, 1)
    sys.stdout = sys.stderr

    host = types.ModuleType("map2_worker")
    host.input = RemoteInput()
    host.sleep, host.check, host.Cancelled, host.notify, host.log = sleep, check, Cancelled, notify, log
    host.IS_WORKER = True
    sys.modules["map2_worker"] = host

    for p in reversed(opts.path):
        sys.path.insert(0, p)
    try:
        module = importlib.import_module(opts.module)
    except BaseException:
        log("cannot import %s:\n%s" % (opts.module, traceback.format_exc()), "error")
        return 1

    runner = Runner(module)
    for line in sys.stdin:
        try:
            msg = json.loads(line)
        except ValueError:
            continue
        op = msg.get("op")
        if op == "call":
            runner.start(msg["id"], msg["fn"], msg.get("args", []))
        elif op == "cancel":
            _cancel_job()
        elif op == "ack":
            _ack(msg)
        elif op == "quit":
            break
    _cancel_job()  # parent went away
    return 0


if __name__ == "__main__":
    sys.exit(main())
