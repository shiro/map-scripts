"""Generic USB "Gaming Keyboard" (no remapping, it just gets the layers)."""

import re

FILTER = {"name": re.compile("Gaming Keyboard"), "kind": "keyboard"}
