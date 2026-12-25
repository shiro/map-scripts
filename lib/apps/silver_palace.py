import map2


class app(object):
    name = "silver_palace"

    def focus(window_info):
        # window class is a generic "steam_proton", and the title has trailing spaces
        return window_info.get("title", "").strip() == "SilverPalace"

    def __init__(self, **kwargs):
        self.chain_kbd = kwargs["kbd_chain"]
        self.chain_mouse = kwargs["mouse_chain"]

        # drop the tab mod mappings so tab behaves like a regular key
        # (the global snapshot is restored when the game loses focus)
        for node in self.chain_kbd:
            if node.name() == "tab mod":
                node.reset()
                break

        self.mapper_mouse = map2.Mapper()
        self.mapper_mouse.map_key("keypad_1", "shift")
        self.mapper_mouse.map_key("keypad_4", "esc")
        self.mapper_mouse.map_key("keypad_2", "v")
        self.mapper_mouse.map_key("keypad_3", "tab")
        self.mapper_mouse.map_key("keypad_5", "space")
        self.chain_mouse[-1].insert_after(self.mapper_mouse)

    def cleanup(self):
        pass
