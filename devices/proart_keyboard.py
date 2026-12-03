import map2
import subprocess


touchpad_on = True


def toggle_touchpad(*args):
    global touchpad_on
    touchpad_on = not touchpad_on
    on = "true" if touchpad_on else "false"
    subprocess.run(
        [
            "zsh",
            "-c",
            f"hyprctl eval 'hl.device({{ name = \"ascp1a01:00-093a:3014-touchpad\", enabled = {on} }})'",
        ]
    )


r = map2.Reader(
    filters=[
        {"path": "/dev/input/by-id/usb-ITE_Tech._Inc._ITE_Device_8910_-event-mouse"}
    ]
)

m = map2.Mapper()

# top
m.map_key("yen", "a")

# left
m.map_key("muhenkan", "leftalt")

# right
m.map_key("henkan", "rightalt")
m.map_key("katakanahiragana", "rightctrl")
# copilot key
m.map("#+f23", lambda k, s: toggle_touchpad() if s == "down" else None)
m.map_key("ro", "backslash")


def fn(k, s):
    if k == "\x7f":
        return "{{a {}}}".format(s)
    return True


m.map_fallback(fn)


chain = [r, m]
