"""MacBook 2018 (Intel)."""

from devices.keyboards.macbook2018 import toggle_touchpad
from lib import runtime

# the touchpad starts disabled; right alt toggles it
runtime.run(on_start=[toggle_touchpad])
