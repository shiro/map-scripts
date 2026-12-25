"""MacBook (Apple silicon, Asahi)."""

from devices.keyboards.macbook_asahi import toggle_trackpad
from lib import runtime

# the trackpad starts grabbed away (disabled); fn toggles it
runtime.run(on_start=[toggle_trackpad])
