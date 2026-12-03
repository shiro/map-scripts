import map2


class app(object):
    name = "browser"

    def focus(window_info):
        return window_info.get("class") in ["firefox", "Chromium"]

    def __init__(self, **kwargs):
        self.chain_kbd = kwargs["kbd_chain"]
        self.chain_mouse = kwargs["mouse_chain"]

        mapper_mouse = map2.Mapper()
        mapper_mouse.map("keypad_1 down", "{ctrl down}{tab}")
        mapper_mouse.map("keypad_1 repeat", "{tab}")
        mapper_mouse.map("keypad_1 up", "{ctrl up}")
        mapper_mouse.map_key("keypad_2", "^t")
        mapper_mouse.map_key("keypad_4", "f5")
        mapper_mouse.map_key("keypad_9", "^w")

        for node in self.chain_kbd:
            if node.name() != "space mod":
                continue
            node.map("i", "{ctrl down}{shift down}{tab}{shift up}{ctrl up}")
            node.map("o", "{ctrl down}{tab}{ctrl up}")
            break

        for node in self.chain_kbd:
            if node.name() != "chord layer":
                continue
            node.map(["w", "e"], "{alt down}d{alt up}")
            node.map(["w", "r"], "{ctrl down}t{ctrl up}")
            node.map(["w", "q"], "{ctrl down}w{ctrl up}")
            break

        self.chain_mouse[-1].insert_after(mapper_mouse)

    def cleanup(self):
        pass
