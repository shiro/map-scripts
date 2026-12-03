import map2
import subprocess
import time
from lib.main import *
from lib.util import *
from devices.proart_keyboard import toggle_touchpad
import re

# from devices.macbook2018 import toggle_touchpad


reader_mouse = map2.Reader(
    filters=[
        # "/dev/input/by-id/usb-Logitech_USB_Receiver-if01-event-.*",
        # "/dev/input/by-id/usb-Logitech_USB_Receiver-if02-event-.*",
        # "/dev/input/by-id/usb-Logitech_G700s_Rechargeable_Gaming_Mouse_017DF9570007-.*-event-.*",
        { "path": re.compile(r"/dev/input/by-id/usb-Logitech_USB_Receiver-if02-event-mouse") },
    ]
)

writer_kbd = map2.Writer(capabilities={"keys": True, "rel": True})
writer_mouse = map2.Writer(capabilities={"rel": True, "buttons": True})

mapper_kbd_macbook = map2.Mapper()


kbd_inputs = []
for chain in get_devices():
    map2.link(chain)
    kbd_inputs.append(chain[-1])


main(
    kbd_inputs=kbd_inputs,
    kbd_outputs=[writer_kbd],
    mouse_inputs=[reader_mouse],
    mouse_outputs=[writer_mouse],
)
virtual_mouse.init(writer_mouse)

toggle_touchpad()

map2.wait()
