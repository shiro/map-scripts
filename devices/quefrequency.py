import map2

r = map2.Reader(filters=[
    { "path": ".*event-kbd", "name": "Keebio Quefrency Rev. 2" },
])

m = map2.Mapper()
m.map_key("f13", "capslock")
m.map_key("f14", "space")
m.map_key("f15", "space")
m.map_key("f16", "space")

chain = [r, m]
