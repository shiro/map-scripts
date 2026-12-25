"""Logitech USB receiver mouse; its extra buttons send f13-f21.

They become the virtual keys %mouse1 .. %mouse9 for apps to map (they do nothing otherwise).
"""

FILTER = "/dev/input/by-id/usb-Logitech_USB_Receiver-if02-event-mouse"


def setup(m):
    for i in range(1, 10):
        m.map_key(f"*f{12 + i}", f"%mouse{i}")
