"""Running external commands."""

import shlex
import subprocess


def _argv(cmd):
    return shlex.split(cmd) if isinstance(cmd, str) else [str(c) for c in cmd]


def sh(cmd, check=False, capture=True, text=True, timeout=None):
    """Run a command (str is shlex-split, list as is) and wait; returns CompletedProcess."""
    return subprocess.run(_argv(cmd), check=check, capture_output=capture, text=text, timeout=timeout)


def spawn_cmd(cmd):
    """Start a command without waiting for it (stdio -> /dev/null); returns the Popen."""
    return subprocess.Popen(
        _argv(cmd),
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
