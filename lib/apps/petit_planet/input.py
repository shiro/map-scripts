"""Simulated key/mouse clicks with human-like hold durations."""

import random
import time

LOW = 10  # ms
HIGH = 100  # ms


def click(mapper, key, low=LOW, high=HIGH):
    """Press and release a key or mouse button after a random pause."""
    key = key.strip("{}")
    mapper.send("{" + key + " down}")
    time.sleep(random.uniform(low, high) / 1000)
    mapper.send("{" + key + " up}")
