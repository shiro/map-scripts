import subprocess


class app(object):
    name = "keepassxc"

    def focus(window_info):
        return window_info.get("class") == "org.keepassxc.KeePassXC"

    def __init__(self, **kwargs):
        self.chain_kbd = kwargs["kbd_chain"]
        tab_mod = next((node for node in self.chain_kbd if node.name() == "tab mod"))

        def fn():
            subprocess.run("hyprctl dispatch hl.dsp.window.close()".split(" "))

        tab_mod.map("y", lambda k, s: fn() if s == "down" else None)

    def cleanup(self):
        pass
