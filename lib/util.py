import time
import threading
import map2


def interp(x, src, dst):
    x1, x2 = src
    y1, y2 = dst
    return ((y2 - y1) * x + x2 * y1 - x1 * y2) / (x2 - x1)


def run_threaded(fn, args=()):
    thread = threading.Thread(target=fn, args=args)
    thread.start()


class setTimeout:
    def __init__(self, timeout, action):
        self.timeout = timeout / 1000
        self.action = action
        self.stopEvent = threading.Event()
        thread = threading.Thread(target=self.__setTimeout)
        thread.start()

    def __setTimeout(self):
        nextTime = time.time() + self.timeout
        if not self.stopEvent.wait(nextTime - time.time()):
            self.action()

    def cancel(self):
        self.stopEvent.set()


class setInterval:
    def __init__(self, interval, action):
        self.interval = interval / 1000
        self.action = action
        self.stopEvent = threading.Event()
        thread = threading.Thread(target=self.__setInterval)
        thread.start()

    def __setInterval(self):
        nextTime = time.time() + self.interval
        while not self.stopEvent.wait(nextTime - time.time()):
            nextTime += self.interval
            self.action()

    def setInterval(self, interval):
        self.interval = interval / 1000

    def cancel(self):
        self.stopEvent.set()


class customMod:
    def __init__(self, key):
        global mapper_kbd_mods
        self.active = False
        self.supressed = False
        self.key = key

    def __call__(self, key, state):
        if key == self.key:
            if state == "down":
                self.active = True
                self.supressed = False
                if hasattr(self, "on_down"):
                    return (True, self.on_down())
                return (True, None)
            if state == "up":
                _supressed = self.supressed
                self.active = False
                self.supressed = False
                ret = None
                if not _supressed:
                    if hasattr(self, "on_up"):
                        ret = self.on_up()
                    else:
                        ret = "{" + key + "}"
                elif hasattr(self, "on_reset"):
                    ret = self.on_reset()
                return (False, ret)

        if not self.active:
            return
        if state != "down" and not self.supressed:
            return

        self.supressed = True
        if hasattr(self, "on_action"):
            res = self.on_action(key, state)

            # early release modifier
            if res == True:
                self.active = False
                return (False, "{" + self.key + "}{" + key + " " + state + "}")

            return (True, res)
        else:
            return (True, "{" + key + "}")


def get_devices():
    from os.path import dirname, basename, isfile, join
    import glob
    import __main__

    modules = glob.glob(join(dirname(__main__.__file__), "devices", "*.py"))
    devices = [
        __import__("devices." + basename(m)[:-3], fromlist=["chain"]).chain
        for m in modules
        if isfile(m)
    ]
    return devices


def key_logger():
    logger = map2.Mapper()

    def fn(key, state):
        print("input:", key, state)
        return True

    logger.map_fallback(fn)
    return logger
