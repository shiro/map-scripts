"""Silver Palace (Proton; the class is a generic "steam_proton", the title has trailing spaces)."""

MATCH = {"title": "SilverPalace"}


def setup(app):
    app.mouse.map_key("%mouse1", "left_shift")
    app.mouse.map_key("%mouse2", "v")
    app.mouse.map_key("%mouse3", "tab")
    app.mouse.map_key("%mouse4", "esc")
    app.mouse.map_key("%mouse5", "space")
