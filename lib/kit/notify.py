"""Desktop notifications."""

import subprocess


def notify(msg, title="map2", ms=3000):
    """Show a notification via notify-send without blocking; never raises."""
    try:
        subprocess.Popen(
            ["notify-send", "-t", str(int(ms)), str(title), str(msg)],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    except Exception:
        pass
