# import map2
# import time
# from reaper_mappings import *
#
#
# reader = map2.Reader(patterns=[
#     "/dev/input/by-id/usb-Logitech_USB_Receiver-if01-event-.*",
#     "/dev/input/by-id/usb-Logitech_USB_Receiver-if02-event-.*",
#     "/dev/input/by-id/usb-Logitech_G700s_Rechargeable_Gaming_Mouse_017DF9570007-.*-event-.*",
#     "/dev/input/by-id/usb-0416_Gaming_Keyboard-event-kbd",
# ])
# mapper = map2.Mapper(reader)
# # writer = map2.Writer(mapper)
# writer = map2.Writer(mapper, options={"clone_from": "/dev/input/by-id/usb-0416_Gaming_Keyboard-event-kbd"})
# writer_mouse = map2.Writer(mapper, options={"capabilities": {"rel": True, "buttons": True}})
#
# print("start")
#
# mapper.map("pagedown", lambda: map2.exit())
#
#
# mapper.map_key("d", "j")
# mapper.map_key("f", "k")
# mapper.map_key("g", "l")
# mapper.map_key("h", ";")
#
# mapper.map_key("e", "u")
# mapper.map_key("r", "i")
#
#
#
# mapper.map_key("s", "'")
#
# map2.wait()
