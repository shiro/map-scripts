import map2
import subprocess
from lib.main import *


reader_kbd_internal = map2.Reader(patterns=["/dev/input/by-path/platform-2a9b30000.input-event-kbd"])
reader_kbd_external = map2.Reader(patterns=["/dev/input/by-id/usb-.*_Gaming_Keyboard-event-kbd"])
reader_mouse = map2.Reader(patterns=[
    # "/dev/input/by-id/usb-Logitech_USB_Receiver-if01-event-.*",
    # "/dev/input/by-id/usb-Logitech_USB_Receiver-if02-event-.*",
    # "/dev/input/by-id/usb-Logitech_G700s_Rechargeable_Gaming_Mouse_017DF9570007-.*-event-.*",
    # "/dev/input/by-path/platform-2a9b30000.input-mouse"
    # "/dev/input/by-path/platform-2a9b30000.input-event-mouse"
])

writer_kbd = map2.Writer(clone_from="/dev/input/by-path/platform-2a9b30000.input-event-kbd")
writer_mouse = map2.Writer(capabilities={"rel": True, "buttons": True})

mapper_kbd_macbook = map2.Mapper()


map2.link([reader_kbd_internal, mapper_kbd_macbook] + default_kbd_pipeline + [writer_kbd])
map2.link([reader_kbd_external] + default_kbd_pipeline + [writer_kbd])
map2.link([reader_mouse] + default_mouse_pipeline + [writer_mouse])

virtual_mouse.init(writer_mouse)

# macbook layer
mapper_kbd_macbook.map_key("leftctrl", "capslock")
mapper_kbd_macbook.map_key("capslock", "leftctrl")
mapper_kbd_macbook.map_key("hanja", "leftalt")
mapper_kbd_macbook.map_key("hangeul", "rightalt")
mapper_kbd_macbook.map_key("yen", "grave")
mapper_kbd_macbook.map_key("+yen", "~")
mapper_kbd_macbook.map_key("ro", "rightshift")
mapper_kbd_macbook.map_key("volumeup", "f12")
mapper_kbd_macbook.map_key("volumedown", "f11")
mapper_kbd_macbook.map_key("mute", "f10")


mapper_kbd_macbook.map("^2", lambda: subprocess.run(['zsh', '-c', "systemctl --user restart map2" ]))

# trackpad
def fn():
    pid = subprocess.run(["pgrep", "evtest"], stdout=subprocess.PIPE).stdout.decode("utf-8").strip()
    trackpad_enabled = pid == ""

    # TODO move to hyprland version when it stops crashing
    # trackpad_on = not trackpad_on
    # enabled = "true" if trackpad_on else "false"
    # subprocess.run(['zsh', '-c', "hyprctl keyword '$TRACKPAD_ENABLED' '" + enabled + "' -r"])

    if trackpad_enabled:
        cmd = "evtest --grab /dev/input/by-path/platform-2a9b30000.input-event-mouse"
        subprocess.Popen(cmd, stdout=subprocess.PIPE, shell=True, preexec_fn=os.setsid) 

        # TODO move to hyprland version when it stops crashing
        # os.killpg(os.getpgid(trackpad_lock_process.pid), signal.SIGTERM)
        # trackpad_lock_process = None
    else:
        subprocess.run(['kill', "-9", pid], stdout=open(os.devnull, 'wb'))
mapper_kbd.map("fn", fn)
fn()


print("start")
map2.wait()
