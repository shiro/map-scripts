import map2
import subprocess
import time
from lib.main import *
from lib.util import *
import re


reader_mouse = map2.Reader(filters=[
    # "/dev/input/by-id/usb-Logitech_USB_Receiver-if01-event-.*",
    # { "path": re.compile(r"/dev/input/by-id/usb-Logitech_USB_Receiver-if01-event-mouse") },
    # "/dev/input/by-id/usb-Logitech_USB_Receiver-if02-event-.*",
    { "path": re.compile(r"/dev/input/by-id/usb-Logitech_USB_Receiver-if02-event-mouse") },
    # "/dev/input/by-id/usb-Logitech_G700s_Rechargeable_Gaming_Mouse_017DF9570007-.*-event-.*",
    # { "path": re.compile(r"/dev/input/by-id/usb-Logitech_G700s_Rechargeable_Gaming_Mouse_017DF9570007-.*-event-.*") },
])

# print(reader_mouse.devices)


# writer_kbd = map2.Writer(clone_from="/dev/input/by-path/platform-2a9b30000.input-event-kbd")
writer_kbd = map2.Writer(capabilities={"keys": True})
writer_mouse = map2.Writer(capabilities={"rel": True, "buttons": True})

mapper_kbd_macbook = map2.Mapper()

# mod = map2.ModifierMapper("a")
# # mod.map_key("a", "shift")
# mod.map("s", "d")
# # mod.map("z", "{shift up}d{shift down}")
# def fn(): return "hello"
# mod.map("w", fn)
#
# def fn(*args):
#     print('got', args)
#     return True
# mod.map_fallback(fn)

# map2.link([reader_kbd] + default_kbd_pipeline + [writer_kbd])
# map2.link([reader_mouse] + default_mouse_pipeline + [writer_mouse])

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



map2.wait()
