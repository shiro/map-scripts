import map2

r = map2.Reader(filters=[
    # { "path": ".*event-kbd", "name": "Kinesis Kinesis Adv360" },
    { "path": "/dev/input/by-id/usb-Kinesis_Kinesis_Adv360_360555127546-if01-event-kbd" },
])


m = map2.Mapper()
## fn keys
# m.map_key("f1", "btn_north")
## left side
m.map_key("=", "btn_north")
m.map_key("-", "backspace")
m.map("`", "{shift down}6{shift up}")
m.map_key("left", "right")
m.map_key("right", "down")
m.nop("<")
## left cluster (top-down, right-left)
m.map_key("alt", "tab")
m.map_key("home", "shift")
m.map_key("end", "meta")
m.map_key("ctrl", "alt")
# m.map_key("\x7f", "capslock") this is a hex number... 
m.map_key("backspace", "capslock")
## right cluster (top-down, left-right)
m.map_key("rightmeta", "tab")
m.map_key("page_up", "rightshift")
m.map_key("page_down", "rightmeta")
m.map_key("rightctrl", "alt")
m.map_key("enter", "space")
m.map_key("space", "capslock")
## right side
m.map_key("up", "[")
m.map_key("+up", "\\{")
m.map_key("down", "]")
m.map_key("+down", "\\}")
m.map_key("[", "delete")
# m.map_key("+[", "\\}")
m.map_key("]", "enter")
m.map_key("scrolllock", "page_down")
m.nop("esc") # capslock key

def fn(k, s):
    if k == "\x7f": return "{{space {}}}".format(s)
    return True
m.map_fallback(fn)


chain = [r, m]
