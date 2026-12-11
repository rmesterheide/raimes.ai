"""raimes.ai colour palette for diagrams and covers. Single source: design/palette.json.

    import sys; sys.path.insert(0, "/Users/raiko/claude-projects/raimes.ai/scripts")
    from raimes_palette import theme
    T = theme("light")          # or "dark"
    T.bg, T.ink, T.mark[0], T.text[0], T.cat("orange")  # mark and text of a category
"""
import json, os
from types import SimpleNamespace

PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "design", "palette.json")
P = json.load(open(PATH))


def theme(mode="dark"):
    m = P[mode]
    t = SimpleNamespace(**{k: v for k, v in m.items()})
    t.mode = mode
    t.brand = SimpleNamespace(**P["brand"])
    t.names = P["categories"]
    t.badge_text = "#ffffff" if mode == "light" else "#1d1e20"

    def cat(name_or_index):
        i = name_or_index if isinstance(name_or_index, int) else P["categories"].index(name_or_index)
        return SimpleNamespace(mark=m["mark"][i], text=m["text"][i])
    t.cat = cat
    return t


def topic(name):
    return P["topics"][name]
