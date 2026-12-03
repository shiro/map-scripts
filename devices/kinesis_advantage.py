import map2

r = map2.Reader(filters=[
    { "path": ".*event-kbd", "uniq": ".*kinesis" },
])


m = map2.Mapper()
## fn keys
# m.map_key("f1", "btn_north")
## left side
m.map_key("=", "btn_north")
m.map_key("-", "backspace")
m.map("`", "{shift down}6{shift up}")
m.map_key("left", "'")
m.map_key("right", "\"")
m.nop("<")
## left cluster
m.map_key("end", "alt")
m.map_key("home", "shift")
m.map_key("delete", "space")
m.map_key("ctrl", "alt")
m.map_key("backspace", "capslock")
## right cluster
m.map_key("page_down", "meta")
m.map_key("page_up", "right_ctrl")
m.map_key("enter", "space")
# m.map_key("space", "space")
## right side
m.map_key("up", "[")
m.map_key("+up", "\\{")
m.map_key("down", "]")
m.map_key("+down", "\\}")
m.map_key("[", "delete")
# m.map_key("+[", "\\}")
m.map_key("]", "enter")
m.map_key("scrolllock", "page_down")



chain = [r, m]
