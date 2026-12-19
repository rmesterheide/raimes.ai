#!/usr/bin/env python3
"""Where the agents run and where the models run: two columns on one VKS cluster, the gateway on top,
the agent loop between them. Picture for the section "Where do the agents run?" of the Building Block
page (edition 3). Palette B, same style as diagram-building-block-stack.py.

Usage: scripts/diagram-building-block-agents.py
Writes into static/images/private-ai-building-block/:
  agents.svg                           dark, for the page
  agents-portrait.svg                  dark, one column, for phones (the page shows it below 700 px)
  agents-light.svg, agents-portrait-light.svg, agents-light@2x.png   light, for other uses
"""
import html
import os
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from raimes_palette import theme  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "static", "images", "private-ai-building-block")
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
FONT = "Helvetica, Arial, sans-serif"

AGENTS = [("Short sessions", "seconds", "a chat with tools"),
          ("Coding agents", "minutes", "one workspace per issue"),
          ("Long-running agents", "hours, around the clock", "CI runners, test environments"),
          ("Tools and MCP servers", "called by the agents", "behind a defined path")]
POOLS = ["Coding agents", "Agents", "Chatbot", "RAG", "Long context"]
LOOP = ["1  model call", "2  answer", "3  tool call", "4  result", "then the next call"]
FOOT = "The GPU side is sized on this page. The CPU side for the agents is not sized yet."


class Canvas:
    def __init__(self, T):
        self.T, self.out = T, []

    def add(self, s):
        self.out.append(s)

    def text(self, x, y, s, size=13, weight=400, fill=None, anchor="start"):
        self.add(f'<text x="{x}" y="{y}" font-family="{FONT}" font-size="{size}" font-weight="{weight}" '
                 f'fill="{fill or self.T.muted}" text-anchor="{anchor}">{html.escape(s)}</text>')

    def rect(self, x, y, w, h, fill, stroke, rx=10, dashed=False):
        dash = ' stroke-dasharray="6 5"' if dashed else ""
        self.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}"{dash}/>')

    def box(self, x, y, w, h, accent=None, side=False):
        self.rect(x, y, w, h, self.T.box, self.T.line, 9)
        if accent and side:
            self.add(f'<rect x="{x}" y="{y}" width="4" height="{h}" rx="2" fill="{accent}"/>')
        elif accent:
            self.add(f'<rect x="{x}" y="{y}" width="{w}" height="4" rx="2" fill="{accent}"/>')

    def head(self, x1, y1, x2, y2, color):
        import math
        a = math.atan2(y2 - y1, x2 - x1)
        p1 = (x2 - 10 * math.cos(a) + 5 * math.sin(a), y2 - 10 * math.sin(a) - 5 * math.cos(a))
        p2 = (x2 - 10 * math.cos(a) - 5 * math.sin(a), y2 - 10 * math.sin(a) + 5 * math.cos(a))
        self.add(f'<path d="M{x2} {y2} L{p1[0]:.1f} {p1[1]:.1f} L{p2[0]:.1f} {p2[1]:.1f} Z" fill="{color}"/>')

    def svg(self, w, h):
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img">'
                f'<rect width="{w}" height="{h}" fill="{self.T.bg}"/>' + "".join(self.out) + "</svg>")


W, H = 1200, 760


def build(mode):
    T = theme(mode)
    c = Canvas(T)
    blue, orange = T.cat("blue"), T.cat("orange")
    cats = [T.cat(i) for i in range(5)]
    M = 24
    c.text(M, 40, "Where the agents run and where the models run", 21, 700, T.ink)
    c.text(M, 64, "One vSphere Kubernetes Service (VKS) cluster on VMware Cloud Foundation (VCF): "
                  "nodes without GPUs for the agents, nodes with GPUs for the models", 14)

    # gateway
    gy = 86
    c.rect(M, gy, W - 2 * M, 66, T.band, T.border, 12)
    c.add(f'<rect x="{M}" y="{gy}" width="{W - 2 * M}" height="4" rx="2" fill="{orange.mark}"/>')
    c.text(M + 20, gy + 30, "Gateway", 16, 700, T.ink)
    c.text(M + 20, gy + 52, "identity and token budget per team, one route per workload, egress through one path", 13)

    # columns
    cy, ch = 174, 380
    gap = 170
    cw = (W - 2 * M - gap) / 2
    lx, rx = M, M + cw + gap
    for x, title, sub in ((lx, "Where the agents run", "VKS nodes without GPUs"),
                          (rx, "Where the models run", "VKS nodes with GPUs in passthrough")):
        c.rect(x, cy, cw, ch, T.band, T.border, 12)
        c.text(x + 20, cy + 34, title, 17, 700, T.ink)
        c.text(x + 20, cy + 56, sub, 13)

    # left: agents, 2 x 2 boxes
    bw = (cw - 40 - 12) / 2
    bh = 92
    for i, (name, dur, what) in enumerate(AGENTS):
        x = lx + 20 + (i % 2) * (bw + 12)
        y = cy + 76 + (i // 2) * (bh + 12)
        c.box(x, y, bw, bh, blue.mark if i < 3 else T.dim)
        c.text(x + 14, y + 30, name, 14, 700, blue.text if i < 3 else T.ink)
        c.text(x + 14, y + 52, dur, 12.5, 400, T.ink)
        c.text(x + 14, y + 72, what, 12.5)
    # sessions as dots
    dy = cy + 76 + 2 * (bh + 12) + 6
    for row in range(3):
        for k in range(int((cw - 40) / 10.6) + 1):
            c.add(f'<circle cx="{lx + 26 + k * 10.6:.1f}" cy="{dy + row * 10}" r="2.4" fill="{blue.mark}" opacity="0.55"/>')
    c.text(lx + 20, dy + 46, "1,000 or 10,000 sessions, each with its own sandbox,", 12.5, 400, T.ink)
    c.text(lx + 20, dy + 64, "a network rule that denies by default and its own secrets", 12.5, 400, T.ink)

    # right: Run:ai pools
    c.text(rx + 20, cy + 86, "NVIDIA Run:ai: one model and one pool per workload", 12.5, 400, T.ink)
    ph = 44
    for i, name in enumerate(POOLS):
        y = cy + 102 + i * (ph + 10)
        c.box(rx + 20, y, cw - 40, ph, cats[i].mark, side=True)
        c.text(rx + 38, y + 28, name, 14, 700, cats[i].text)
        c.text(rx + cw - 34, y + 28, "pool of instances", 12.5, 400, T.muted, "end")

    # agent loop in the gap
    x1, x2 = lx + cw + 14, rx - 14
    top, bot = cy + 40, cy + ch - 40
    r = (x2 - x1) / 2
    col = orange.mark
    c.add(f'<path d="M{x1} {top + r} A{r} {r} 0 0 1 {x2} {top + r} L{x2} {bot - r} A{r} {r} 0 0 1 {x1} {bot - r} Z" '
          f'fill="none" stroke="{col}" stroke-width="2.4"/>')
    c.head(x2, top + r + 30, x2, top + r + 46, col)
    c.head(x1, bot - r - 30, x1, bot - r - 46, col)
    mx, my = (x1 + x2) / 2, (top + bot) / 2
    c.text(mx, my - 56, "agent loop", 14, 700, orange.text, "middle")
    for i, line in enumerate(LOOP):
        c.text(mx, my - 28 + i * 20, line, 12.5, 400, T.ink, "middle")
    c.text(mx, top - 8, "through the gateway", 11.5, 400, T.muted, "middle")

    # VKS and hosts
    vy = cy + ch + 18
    c.rect(M, vy, W - 2 * M, 54, T.band, T.border, 12)
    c.text(M + 20, vy + 33, "VKS cluster", 15, 700, T.ink)
    c.text(M + 140, vy + 33, "a cluster or a namespace per team, each with a quota", 13)
    hy = vy + 66
    c.rect(M, hy, W - 2 * M, 54, T.band, T.border, 12)
    c.add(f'<rect x="{M}" y="{hy}" width="4" height="54" rx="2" fill="{blue.mark}"/>')
    c.text(M + 20, hy + 33, "ESX hosts on VCF", 15, 700, T.ink)
    c.text(M + 190, hy + 33, "CPU servers for the agents, GPU servers with PCIe cards or HGX for the models", 13)

    c.text(M, H - 22, FOOT, 12.5)
    c.text(W - M, H - 22, "raimes.ai/building-block", 12.5, 400, T.dim, "end")
    return c.svg(W, H)


PW = 420


def build_portrait(mode):
    T = theme(mode)
    c = Canvas(T)
    blue, orange = T.cat("blue"), T.cat("orange")
    cats = [T.cat(i) for i in range(5)]
    M, BX = 12, 26
    BW = PW - 2 * BX
    c.text(M, 34, "Where the agents run", 19, 700, T.ink)
    c.text(M, 58, "and where the models run", 19, 700, T.ink)
    c.text(M, 82, "One VKS cluster on VMware Cloud Foundation", 14.5)

    def band(y, h, title, sub, accent=None):
        c.rect(M, y, PW - 2 * M, h, T.band, T.border, 12)
        if accent:
            c.add(f'<rect x="{M}" y="{y}" width="{PW - 2 * M}" height="4" rx="2" fill="{accent}"/>')
        c.text(BX, y + 32, title, 18, 700, T.ink)
        for i, s in enumerate(sub):
            c.text(BX, y + 56 + i * 20, s, 14.5)

    def arrow(y1, y2, label):
        x = PW / 2
        c.add(f'<line x1="{x}" y1="{y1}" x2="{x}" y2="{y2 - 7}" stroke="{orange.mark}" stroke-width="2"/>')
        c.head(x, y2 - 14, x, y2, orange.mark)
        c.text(x + 14, (y1 + y2) / 2 + 5, label, 13.5, 400, orange.text)

    y = 100
    band(y, 104, "Where the agents run", ["VKS nodes without GPUs,", "own sandbox per session"])
    y += 116
    for i, (name, dur, what) in enumerate(AGENTS):
        c.box(BX, y, BW, 58, blue.mark if i < 3 else T.dim, side=True)
        c.text(BX + 16, y + 24, name, 15, 700, blue.text if i < 3 else T.ink)
        c.text(BX + 16, y + 45, f"{dur}, {what}", 13.5)
        y += 66
    y += 4
    arrow(y, y + 40, "model call")
    y += 48
    band(y, 82, "Gateway", ["identity, budget, one route per workload"], orange.mark)
    y += 90
    arrow(y, y + 40, "to one pool")
    y += 48
    band(y, 104, "Where the models run", ["VKS nodes with GPUs in passthrough,", "NVIDIA Run:ai, one pool per workload"])
    y += 116
    for i, name in enumerate(POOLS):
        c.box(BX, y, BW, 40, cats[i].mark, side=True)
        c.text(BX + 16, y + 26, name, 15, 700, cats[i].text)
        y += 48
    y += 4
    c.text(M, y + 18, "The answer goes back the same way. The agent", 14)
    c.text(M, y + 38, "calls a tool, sends the result, calls the model", 14)
    c.text(M, y + 58, "again: the agent loop.", 14)
    y += 78
    band(y, 82, "ESX hosts on VCF", ["CPU servers and GPU servers"])
    y += 82 + 30
    c.text(M, y, "The GPU side is sized on this page.", 14)
    c.text(M, y + 20, "The CPU side for the agents is not sized yet.", 14)
    c.text(M, y + 44, "raimes.ai/building-block", 14, 400, T.dim)
    return c.svg(PW, int(y + 60))


def png(svg_path, png_path):
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False) as f:
        f.write(f'<html><body style="margin:0"><img src="file://{svg_path}" width="{W}" height="{H}"></body></html>')
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=2",
                    f"--window-size={W},{H}", f"--screenshot={png_path}", "file://" + f.name],
                   check=True, capture_output=True)
    os.unlink(f.name)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for mode, suffix in (("dark", ""), ("light", "-light")):
        for fn, name in ((build, "agents"), (build_portrait, "agents-portrait")):
            p = os.path.join(OUT, f"{name}{suffix}.svg")
            open(p, "w").write(fn(mode))
            print("wrote", p)
    png(os.path.join(OUT, "agents-light.svg"), os.path.join(OUT, "agents-light@2x.png"))
    if "--dark-png" in sys.argv:
        png(os.path.join(OUT, "agents.svg"), os.path.join(tempfile.gettempdir(), "bb-agents-dark.png"))
