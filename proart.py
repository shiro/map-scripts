"""ASUS ProArt laptop."""

from devices.keyboards.proart import IDS, toggle_touchpad
from lib import runtime

# the touchpad starts disabled; the copilot key toggles it
runtime.run(on_start=[toggle_touchpad], kbd_ids=IDS)
