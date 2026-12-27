"""Arknights (Proton; the class is a generic "steam_proton"): mouse extra key 2 double clicks."""

from lib.keys import edge

MATCH = {"title": "Arknights"}


def setup(app):
    app.mouse.map("%mouse2", edge(lambda: app.task(app.io.click, "left", count=2, interval=0.05)))
