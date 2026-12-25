"""Run an out-of-tree automation library in a separate python process.

Use it when the library needs other dependencies than the map2 interpreter has (OpenCV, numpy,
its own nix env, ...). The library runs in its own interpreter, but all keyboard/mouse input it
produces is sent back over a pipe and written through map2's `Input`, so map2 still releases
held keys on shutdown and cancellation works.

    WORKER = Worker(["nix", "develop", "/path/to/lib", "-c", "python", WORKER_CHILD,
                     "--module", "x", "--path", "/path/to/lib"])
    WORKER.call("some_job", arg)      # runs x.some_job(arg) in the child, returns immediately
    WORKER.cancel()                   # raises Cancelled in the job at its next sleep()/check()
    WORKER.close()                    # at shutdown / app cleanup

Inside the library, `import map2_worker` works only when run by the worker (so the same code
can also run standalone):

    try:
        import map2_worker as host
        input, sleep, notify = host.input, host.sleep, host.notify
    except ImportError:
        ...  # standalone fallback (ydotool, time.sleep, ...)

`host.input` has the kit `Input` methods (tap, click, type, move_to, ...), `host.sleep`/`host.check`
raise `host.Cancelled` after `cancel()`.

Protocol: JSON lines. Parent -> child: call/cancel/ack/quit. Child -> parent: input (answered
by an ack), notify, log, done.
"""

import json
import logging
import os
import subprocess
import threading

from . import io
from .notify import notify

log = logging.getLogger("mappings")

WORKER_CHILD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "worker_child.py")

# Input methods the child may call
INPUT_METHODS = frozenset({
    "send", "press", "release", "tap", "combo", "type", "type_unicode",
    "mouse_down", "mouse_up", "click", "double_click", "move", "scroll", "move_to", "release_all",
})


class Worker:
    """One child process, one job at a time. The process starts on the first `call`."""

    def __init__(self, argv, cwd=None, env=None, input=None, on_done=None):
        self.argv, self.cwd, self.env = list(argv), cwd, env
        self._input = input
        self.on_done = on_done  # optional callback(job_id, error)
        self._proc = None
        self._lock = threading.Lock()  # guards writes to the child and the fields below
        self._job = 0
        self._running = False
        self._closed = False

    @property
    def input(self):
        return self._input if self._input is not None else io.get()

    @property
    def running(self):
        return self._running

    def _start(self):
        env = None if self.env is None else {**os.environ, **self.env}
        self._proc = subprocess.Popen(
            self.argv, cwd=self.cwd, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1,
        )
        threading.Thread(target=self._read, args=(self._proc,), name="worker-reader", daemon=True).start()

    def _send(self, msg):
        try:
            self._proc.stdin.write(json.dumps(msg) + "\n")
            self._proc.stdin.flush()
            return True
        except (OSError, ValueError, AttributeError):
            return False

    def call(self, fn_name, *args):
        """Start `fn_name(*args)` in the child (cancelling a running job first); returns the job id."""
        with self._lock:
            if self._closed:
                raise RuntimeError("worker is closed")
            if self._proc is None or self._proc.poll() is not None:
                self._start()
            elif self._running:
                self._send({"op": "cancel"})
            self._job += 1
            self._running = True
            if not self._send({"op": "call", "id": self._job, "fn": fn_name, "args": list(args)}):
                self._running = False
                raise RuntimeError("worker process is not accepting jobs")
            return self._job

    def cancel(self):
        with self._lock:
            if self._proc is not None and self._running:
                self._send({"op": "cancel"})

    def close(self):
        """Stop the child (terminate, kill after 1s) and release held keys. Idempotent."""
        with self._lock:
            if self._closed:
                return
            self._closed = True
            proc, self._proc, self._running = self._proc, None, False
        if proc is not None:
            proc.terminate()
            try:
                proc.wait(1)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
        try:
            self.input.release_all()
        except Exception:
            pass

    # child -> parent -----------------------------------------------------------------------------
    def _read(self, proc):
        for line in proc.stdout:
            try:
                msg = json.loads(line)
            except ValueError:
                log.debug("[worker] %s", line.rstrip())
                continue
            try:
                self._handle(proc, msg)
            except Exception:
                log.exception("worker message %r failed", msg.get("op"))
        proc.wait()
        with self._lock:
            if proc is self._proc:
                if self._running:
                    log.warning("worker exited (code %s) during a job", proc.returncode)
                self._running = False

    def _handle(self, proc, msg):
        op = msg.get("op")
        if op == "input":
            error = None
            method = msg.get("method")
            try:
                if method not in INPUT_METHODS:
                    raise ValueError("input method not allowed: %r" % method)
                getattr(self.input, method)(*msg.get("args", []), **msg.get("kwargs", {}))
            except Exception as e:
                log.warning("worker input %s failed: %s", method, e)
                error = str(e)
            if "rid" in msg:
                with self._lock:
                    if proc is self._proc:
                        self._send({"op": "ack", "rid": msg["rid"], "error": error})
        elif op == "notify":
            notify(msg.get("msg", ""), msg.get("title", "map2"), msg.get("ms", 3000))
        elif op == "log":
            log.log(getattr(logging, str(msg.get("level", "info")).upper(), logging.INFO), "[worker] %s", msg.get("msg"))
        elif op == "done":
            with self._lock:
                if msg.get("id") == self._job:
                    self._running = False
            if msg.get("error"):
                log.error("worker job %s failed: %s", msg.get("id"), msg["error"])
            if self.on_done:
                self.on_done(msg.get("id"), msg.get("error"))
