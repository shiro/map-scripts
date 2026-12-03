import map2

# elif active_window_class == "Alacritty":
# def app(**kwargs):
#     print("enter")
#     mod = map2.ModifierMapper("a")
#     # if info.active_window_class == "Alacritty":
#         # pass
#
#     def fn():
#         print("exit")
#         pass
#     return fn


class app(object):
    name = "alacritty"

    def focus(window_info):
        return window_info.get("class") == "Alacritty"

    def __init__(self, **kwargs):
        self.mapper_kbd = map2.Mapper()
        self.mapper_kbd.map("^+p", "{f12}")

        self.chain_kbd = kwargs["kbd_chain"]
        self.chain_mouse = kwargs["mouse_chain"]

        # def action(key, state):
        #     if (state == "down" or state == "repeat") and key == "f":
        #         return "{backspace}"
        #     if (state == "down" or state == "repeat") and key == "d":
        #         return "{enter}"
        #     if state == "down" and key == "i":
        #         return "{alt down}{left}{alt up}"
        #     if state == "down" and key == "o":
        #         return "{alt down}{right}{alt up}"
        #     if state == "down":
        #         return True
        # space_mod_action = action

        # setup chain
        # self.info = kwargs["info"]

        for node in self.chain_kbd:
            if node.name() != "space mod":
                continue
            node.map("i", "{alt down}{left}{alt up}")
            node.map("o", "{alt down}{right}{alt up}")
        # map2.unlink(chain)
        # map2.link(chain)

    def cleanup(self):
        pass
