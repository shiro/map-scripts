import map2

r = map2.Reader(filters=[{"path":".*Glove80.*-event-kbd"}])
m = map2.Mapper()

# left side
m.map_key("esc", "capslock")
m.map_key("`", "leftshift")
# left cluster
m.map_key("backspace", "leftalt")
m.map_key("leftmeta", "space")
m.map_key("leftctrl", "capslock")
m.map_key("delete", "leftshift")
# right cluster
m.map_key("rightalt", "meta")
m.map_key("enter", "space")
m.map_key("rightalt", "ctrl")
# right side
m.map_key("up", "[")
m.map_key("down", "]")
m.map_key("[", "delete")
m.map_key("]", "enter")

chain = [r, m]
