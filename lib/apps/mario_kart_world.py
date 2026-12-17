import map2
import re
import threading

_cleanup_lock = threading.Lock()


kpd_filters = [
    # kernel `playstation` driver names
    {
        "path": re.compile(r".*/event.*"),
        "properties": {
            "NAME": '"DualSense Edge Wireless Controller"'
        },
    },
    {
        "path": re.compile(r".*/event.*"),
        "properties": {
            "NAME": '"DualSense Wireless Controller"'
        },
    },
    # legacy `hid-sony` driver names
    {
        "path": re.compile(r".*/event.*"),
        "properties": {"NAME": '"Sony Interactive Entertainment DualSense Edge Wireless Controller"'},
    },
    {
        "path": re.compile(r".*/event.*"),
        "properties": {"NAME": '"Sony Interactive Entertainment DualSense Wireless Controller"'},
    },
]


def _find_controller_path():
    """Event node of the physical DualSense (not its motion sensor / touchpad)."""
    import glob

    names = {
        "DualSense Edge Wireless Controller",
        "DualSense Wireless Controller",
        "Sony Interactive Entertainment DualSense Edge Wireless Controller",
        "Sony Interactive Entertainment DualSense Wireless Controller",
    }
    for name_file in sorted(glob.glob("/sys/class/input/event*/device/name")):
        try:
            with open(name_file) as f:
                if f.read().strip() in names:
                    return "/dev/input/" + name_file.split("/")[4]
        except OSError:
            pass
    return None


class app(object):
    name = "mario_kart_world"

    def focus(window_info):
        return window_info.get("class") == "mkw-recomp"

    reader_kpd = mapper_kpd = writer_kpd = ds = None

    def __init__(self, **kwargs):
        try:
            self._init(**kwargs)
        except Exception as e:
            # never let a grab/uinput error escape; release whatever was set up
            # so a leaked reader doesn't keep the controller grabbed
            print(f"mario_kart_world init error: {e!r}")
            self.cleanup()

    def _init(self, **kwargs):
        self.chain_kbd = kwargs["kbd_chain"]
        self.chain_mouse = kwargs["mouse_chain"]

        self.ds = None
        self.mapper_kbd = map2.Mapper()
        self.chain_kbd[-1].insert_after(self.mapper_kbd)

        self.mapper_kpd = map2.Mapper()
        # R1 -> triangle
        self.mapper_kpd.map_key("btn_tr", "btn_north")

        # Clone the physical pad into a virtual one (grabbed by the reader) so the
        # back paddles can be injected on the device the game reads. The game must
        # run with SDL_JOYSTICK_HIDAPI=0, otherwise it reads the pad via hidraw.
        if _find_controller_path():
            self.writer_kpd = map2.Writer(
                clone_from=_find_controller_path(), device_name="Virtual Controller"
            )
            self.reader_kpd = map2.Reader(filters=kpd_filters)
            map2.link([self.reader_kpd, self.mapper_kpd, self.writer_kpd])
        else:
            print("No DualSense controller found")

        try:
            from ..external.pydualsense.pydualsense import pydualsense

            self.ds = pydualsense()
            self.ds.init()

            def trigger(button, axis):
                # SDL reads the triggers as analog axes, so drive both axis and button
                def handler(pressed):
                    try:
                        if self.writer_kpd:
                            self.writer_kpd.send(
                                "{%s %s}{absolute %s %d}"
                                % (button, "down" if pressed else "up", axis, 255 if pressed else 0)
                            )
                    except Exception as e:
                        print(f"mario_kart_world send error: {e!r}")

                return handler

            # lower back paddles: R5 -> R2, L5 -> L2
            self.ds.r5_changed += trigger("btn_tr2", "RZ")
            self.ds.l5_changed += trigger("btn_tl2", "Z")
        except Exception as e:
            print(f"dualsense error: {e!r}")

    def cleanup(self):
        # Idempotent and thread-safe: blur/focus callbacks run on separate
        # threads and may call this concurrently; a double hid_close aborts
        # the whole process (free(): invalid pointer).
        with _cleanup_lock:
            reader, self.reader_kpd = self.reader_kpd, None
            mapper, self.mapper_kpd = self.mapper_kpd, None
            writer, self.writer_kpd = self.writer_kpd, None
            ds, self.ds = self.ds, None

            for fn in (
                lambda: reader and reader.unlink_all(),
                lambda: mapper and mapper.unlink_all(),
                lambda: writer and writer.unlink_from_all(),
                lambda: ds and ds.close(),
            ):
                try:
                    fn()
                except Exception as e:
                    print(f"mario_kart_world cleanup error: {e!r}")
