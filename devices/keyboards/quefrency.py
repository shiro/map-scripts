"""Keebio Quefrency rev. 2 (thumb keys send f13-f16)."""

FILTER = {"name": "Keebio Quefrency Rev. 2", "kind": "keyboard"}


def setup(m):
    m.map_key("*f13", "capslock")
    m.map_key("*f14", "space")
    m.map_key("*f15", "space")
    m.map_key("*f16", "space")
