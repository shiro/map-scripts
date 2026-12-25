"""Silver Palace (Proton; the class is a generic "steam_proton", the title has trailing spaces)."""

from devices.keyboards import kinesis_advantage360 as kinesis
from lib.keys import write_into

MATCH = {"title": "SilverPalace"}


def setup(app):
    app.hyper_mods(None)
    app.device(kinesis).map("*backspace", write_into(app.output_keyboard, "space"))
    app.mouse.map_key("%mouse1", "left_shift")
    app.mouse.map_key("%mouse2", "v")
    app.mouse.map_key("%mouse3", "tab")
    app.mouse.map_key("%mouse4", "esc")
    app.mouse.map_key("%mouse5", "space")
