import map2

# map_mouse("f13", "{ctrl down}{page_down}", None, "{ctrl up}")
# map_mouse("f14", "{ctrl down}{page_up}", None, "{ctrl up}")
# mapper_kbd.map_key("^tab", "^page_down")
# mapper_kbd.map_key("^+tab", "^page_up")


class app(object):
    name = "discord"

    def focus(window_info):
        return window_info.get("class") == "discord"

    def __init__(self, **kwargs):
        self.chain_kbd = kwargs["kbd_chain"]
        self.chain_mouse = kwargs["mouse_chain"]

        mapper_mouse = map2.Mapper()
        self.mapper_mouse = mapper_mouse

        mapper_mouse.map("keypad_1 down", "{ctrl down}{page_down}")
        mapper_mouse.nop("keypad_1 repeat")
        mapper_mouse.map("keypad_1 up", "{ctrl up}")
        mapper_mouse.map("keypad_2 down", "{ctrl down}{page_up}")
        mapper_mouse.nop("keypad_2 repeat")
        mapper_mouse.map("keypad_2 up", "{ctrl up}")

        for node in self.chain_kbd:
            if node.name() != "space mod":
                continue
            node.map("i", "{ctrl down}{page_up}{ctrl up}")
            node.map("o", "{ctrl down}{page_down}{ctrl up}")

        mapper_mouse.link_to(self.chain_mouse[-1].next()[-1])
        self.chain_mouse[-1].unlink_to_all()
        mapper_mouse.link_from(self.chain_mouse[-1])

    def cleanup(self):
        pass
