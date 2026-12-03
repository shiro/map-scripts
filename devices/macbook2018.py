import map2
import re

r = map2.Reader(filters=[{"path": re.compile(r"/dev/input/by-id/.*_Apple_Internal_Keyboard.*-event-kbd")}])
m = map2.Mapper()

m.map_key("fn", "leftctrl")
m.map_key("leftctrl", "fn")
m.map_key("leftmeta", "leftalt")
m.map_key("leftalt", "leftmeta")
# mapper_kbd_macbook.map_key("capslock", "leftctrl")
m.map_key("hanja", "leftalt")
m.map_key("hangeul", "rightalt")
m.map_key("yen", "grave")
m.map_key("+yen", "~")
m.map_key("ro", "rightshift")
m.map_key("volumeup", "f12")
m.map_key("volumedown", "f11")
m.map_key("mute", "f10")
m.map_key("rightmeta", "capslock")


# trackpad
trackpad_on = True
def toggle_touchpad(*args):
    import subprocess
    global trackpad_on
    trackpad_on = not trackpad_on
    on = "true" if trackpad_on else "false"
    subprocess.run(['zsh', '-c', "hyprctl keyword '$TRACKPAD_ENABLED' '" + on + "' -r"])

m.map("rightalt", lambda k, s: toggle_touchpad() if s == "down" else None)

chain = [r, m]
