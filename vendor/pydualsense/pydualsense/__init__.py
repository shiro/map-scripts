# [local patch] no sys.path.append(dirname(__file__)): the package uses relative imports, and
# the extra path entry let its modules (enums, checksum, ...) shadow unrelated imports

from .enums import LedOptions, Brightness, PlayerID, PulseOptions, TriggerModes # noqa : F401
from .event_system import Event # noqa : F401
from .pydualsense import pydualsense, DSLight, DSState, DSTouchpad, DSTrigger, DSAudio # noqa : F401

__version__ = "0.7.2"