#!/usr/bin/env python3
"""The stack of the Building Block page in one picture: server and GPUs, ESX with passthrough,
one vSphere Kubernetes Service node per server, NVIDIA Run:ai with one pool per workload,
and the gateway in front. Palette B.

Usage: scripts/diagram-building-block-stack.py
Writes into static/images/private-ai-building-block/:
  stack.svg                          dark, for the page
  stack-portrait.svg                 dark, one column, for phones (the page shows it below 700 px)
  stack-portrait-light.svg           light, one column
  stack-light.svg, stack-light@2x.png  light, for other uses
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
W, H = 1200, 838
LX, LW = 36, 250      # label column
CX = 306              # content column
CW = W - CX - 36

WORKLOADS = [("Coding agents", "long prompts, fast output"), ("Agents", "tool calls, many steps"),
             ("Chatbot", "short dialogs"), ("RAG", "answers from documents"), ("Long context", "contracts, code bases")]


def build(mode):
    T = theme(mode)
    cats = [T.cat(i) for i in range(5)]
    blue, orange = T.cat("blue"), T.cat("orange")
    out = []
    add = out.append

    def text(x, y, s, size=13, weight=400, fill=None, anchor="start"):
        add(f'<text x="{x}" y="{y}" font-family="{FONT}" font-size="{size}" font-weight="{weight}" '
            f'fill="{fill or T.muted}" text-anchor="{anchor}">{html.escape(s)}</text>')

    def band(y, h, n, title, sub):
        add(f'<rect x="{LX - 12}" y="{y}" width="{W - 2 * (LX - 12)}" height="{h}" rx="12" fill="{T.band}" stroke="{T.border}"/>')
        add(f'<circle cx="{LX + 14}" cy="{y + 30}" r="13" fill="{blue.mark}"/>')
        text(LX + 14, y + 35, str(n), 13, 700, T.badge_text, "middle")
        text(LX + 36, y + 35, title, 16, 700, T.ink)
        for i, line in enumerate(sub):
            text(LX + 36, y + 57 + i * 18, line, 12.5)

    def box(x, y, w, h, accent=None, dashed=False):
        dash = ' stroke-dasharray="6 5"' if dashed else ""
        add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="9" fill="{T.box}" stroke="{T.line}"{dash}/>')
        if accent:
            add(f'<rect x="{x}" y="{y}" width="{w}" height="4" rx="2" fill="{accent}"/>')

    def arrow(x, y1, y2):
        add(f'<line x1="{x}" y1="{y1}" x2="{x}" y2="{y2 - 7}" stroke="{T.dim}" stroke-width="1.6"/>')
        add(f'<path d="M{x - 5} {y2 - 8} L{x + 5} {y2 - 8} L{x} {y2} Z" fill="{T.dim}"/>')

    add(f'<rect width="{W}" height="{H}" fill="{T.bg}"/>')
    text(LX - 12, 40, "One model and one pool per workload, on GPUs in passthrough", 21, 700, T.ink)
    text(LX - 12, 64, "NVIDIA Run:ai on vSphere Kubernetes Service (VKS), on VMware Cloud Foundation (VCF)", 14)

    # 1 gateway
    y = 88
    band(y, 100, 1, "Gateway", ["one address for all teams"])
    box(CX, y + 16, CW, 68, orange.mark)
    text(CX + 18, y + 46, "API key and token budget per team", 14, 700, T.ink)
    text(CX + 18, y + 68, "one route per workload, each route leads to one pool", 13)
    arrow(CX + CW / 2, y + 100, y + 120)

    # 2 Run:ai pools
    y = 208
    band(y, 150, 2, "NVIDIA Run:ai", ["places the model instances", "on the GPUs of the VKS nodes,", "whole GPUs or GPU fractions"])
    gap = 10
    pw = (CW - 4 * gap) / 5
    for i, (name, sub) in enumerate(WORKLOADS):
        x = CX + i * (pw + gap)
        box(x, y + 16, pw, 118, cats[i].mark)
        text(x + 12, y + 44, name, 14, 700, cats[i].text)
        text(x + 12, y + 64, sub, 11.5)
        text(x + 12, y + 92, "one model", 12.5, 400, T.ink)
        text(x + 12, y + 110, "one pool of instances", 12.5, 400, T.ink)
    arrow(CX + CW / 2, y + 150, y + 170)

    # 3 VKS workers
    y = 378
    band(y, 122, 3, "VKS cluster", ["one VKS node (a VM) per server,", "it gets all GPUs of the server"])
    ww = (CW - 3 * gap) / 4
    labels = ["VKS node 1", "VKS node 2", "VKS node 3", "VKS node n"]
    for i, lab in enumerate(labels):
        x = CX + i * (ww + gap)
        box(x, y + 16, ww, 90, dashed=(i == 3))
        text(x + 12, y + 42, lab, 14, 700, T.ink)
        n = 4
        gw = (ww - 24 - (n - 1) * 6) / n
        for g in range(n):
            gx = x + 12 + g * (gw + 6)
            add(f'<rect x="{gx}" y="{y + 56}" width="{gw}" height="36" rx="5" fill="{T.band}" stroke="{blue.mark}"/>')
            text(gx + gw / 2, y + 79, "GPU", 11.5, 400, blue.text, "middle")
    arrow(CX + CW / 2, y + 122, y + 142)

    # 4 ESX passthrough
    y = 520
    band(y, 100, 4, "ESX host", ["GPUs in passthrough", "(DirectPath I/O)"])
    box(CX, y + 16, CW, 68, blue.mark)
    text(CX + 18, y + 46, "The VKS node owns the GPUs", 14, 700, T.ink)
    text(CX + 18, y + 68, "memory fully reserved, no vMotion for this VM, the driver runs in the node", 13)
    arrow(CX + CW / 2, y + 100, y + 120)

    # 5 servers
    y = 640
    band(y, 122, 5, "Server and GPUs", ["two kinds of server"])
    hw = (CW - gap) / 2
    box(CX, y + 16, hw, 90)
    text(CX + 18, y + 44, "Server with PCIe cards", 14, 700, T.ink)
    text(CX + 18, y + 66, "2, 4 or 8 cards per server", 13)
    text(CX + 18, y + 86, "starter block, building block, expansion", 13)
    box(CX + hw + gap, y + 16, hw, 90)
    text(CX + hw + gap + 18, y + 44, "NVIDIA HGX system", 14, 700, T.ink)
    text(CX + hw + gap + 18, y + 66, "8 GPUs on one board", 13)
    text(CX + hw + gap + 18, y + 86, "all 8 go to one VKS node", 13)

    text(LX - 12, H - 28, "Sizes above one GPU are model values, not measured. In my lab this stack runs on one RTX A5000.", 12.5)
    text(W - LX + 12, H - 28, "raimes.ai/building-block", 12.5, 400, T.dim, "end")
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img">' + "".join(out) + "</svg>"


PW = 420  # portrait version for phones: the layers stacked in one column, larger type


def build_portrait(mode):
    T = theme(mode)
    cats = [T.cat(i) for i in range(5)]
    blue, orange = T.cat("blue"), T.cat("orange")
    out = []
    add = out.append
    M = 12            # outer margin
    BX = M + 14       # content inset inside a band
    BW = PW - 2 * BX

    def text(x, y, s, size=15, weight=400, fill=None, anchor="start"):
        add(f'<text x="{x}" y="{y}" font-family="{FONT}" font-size="{size}" font-weight="{weight}" '
            f'fill="{fill or T.muted}" text-anchor="{anchor}">{html.escape(s)}</text>')

    def band(y, h, n, title, sub):
        add(f'<rect x="{M}" y="{y}" width="{PW - 2 * M}" height="{h}" rx="12" fill="{T.band}" stroke="{T.border}"/>')
        add(f'<circle cx="{BX + 13}" cy="{y + 28}" r="13" fill="{blue.mark}"/>')
        text(BX + 13, y + 33, str(n), 14, 700, T.badge_text, "middle")
        text(BX + 36, y + 34, title, 18, 700, T.ink)
        for i, line in enumerate(sub):
            text(BX, y + 62 + i * 20, line, 14.5)
        return y + 62 + len(sub) * 20 - 6

    def box(x, y, w, h, accent=None, dashed=False):
        dash = ' stroke-dasharray="6 5"' if dashed else ""
        add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="9" fill="{T.box}" stroke="{T.line}"{dash}/>')
        if accent:
            add(f'<rect x="{x}" y="{y}" width="4" height="{h}" rx="2" fill="{accent}"/>')

    def arrow(y1, y2):
        x = PW / 2
        add(f'<line x1="{x}" y1="{y1}" x2="{x}" y2="{y2 - 7}" stroke="{T.dim}" stroke-width="1.8"/>')
        add(f'<path d="M{x - 6} {y2 - 8} L{x + 6} {y2 - 8} L{x} {y2} Z" fill="{T.dim}"/>')

    text(M, 34, "One model and one pool per workload,", 19, 700, T.ink)
    text(M, 58, "on GPUs in passthrough", 19, 700, T.ink)
    text(M, 82, "NVIDIA Run:ai on vSphere Kubernetes Service (VKS),", 14.5)
    text(M, 101, "on VMware Cloud Foundation (VCF)", 14.5)

    # 1 gateway
    y = 118
    c = band(y, 0, 1, "Gateway", ["one address for all teams"])
    box(BX, c, BW, 92, orange.mark)
    text(BX + 16, c + 28, "API key and token budget per team", 15, 700, T.ink)
    text(BX + 16, c + 52, "one route per workload,", 14.5)
    text(BX + 16, c + 72, "each route leads to one pool", 14.5)
    h1 = c + 92 + 14 - y
    out[out.index(next(o for o in out if f'y="{y}" width="{PW - 2 * M}" height="0"' in o))] = \
        f'<rect x="{M}" y="{y}" width="{PW - 2 * M}" height="{h1}" rx="12" fill="{T.band}" stroke="{T.border}"/>'
    arrow(y + h1, y + h1 + 22)

    # 2 Run:ai pools
    y = y + h1 + 22
    c = band(y, 0, 2, "NVIDIA Run:ai", ["places the model instances on the GPUs", "of the VKS nodes, whole GPUs or fractions"])
    for i, (name, sub) in enumerate(WORKLOADS):
        by = c + i * 62
        box(BX, by, BW, 54, cats[i].mark)
        text(BX + 16, by + 23, name, 15.5, 700, cats[i].text)
        text(BX + 16, by + 43, "one model, one pool of instances", 14.5, 400, T.ink)
    h2 = c + 5 * 62 - 8 + 14 - y
    out[out.index(next(o for o in out if f'y="{y}" width="{PW - 2 * M}" height="0"' in o))] = \
        f'<rect x="{M}" y="{y}" width="{PW - 2 * M}" height="{h2}" rx="12" fill="{T.band}" stroke="{T.border}"/>'
    arrow(y + h2, y + h2 + 22)

    # 3 VKS nodes
    y = y + h2 + 22
    c = band(y, 0, 3, "VKS cluster", ["one VKS node (a VM) per server,", "it gets all GPUs of the server"])
    gap = 10
    ww = (BW - gap) / 2
    for i, lab in enumerate(["VKS node 1", "VKS node 2", "VKS node 3", "VKS node n"]):
        x = BX + (i % 2) * (ww + gap)
        by = c + (i // 2) * 96
        box(x, by, ww, 86, dashed=(i == 3))
        text(x + 12, by + 26, lab, 15, 700, T.ink)
        gw = (ww - 24 - 3 * 5) / 4
        for g in range(4):
            gx = x + 12 + g * (gw + 5)
            add(f'<rect x="{gx}" y="{by + 40}" width="{gw}" height="34" rx="5" fill="{T.band}" stroke="{blue.mark}"/>')
            text(gx + gw / 2, by + 62, "GPU", 12.5, 400, blue.text, "middle")
    h3 = c + 2 * 96 - 10 + 14 - y
    out[out.index(next(o for o in out if f'y="{y}" width="{PW - 2 * M}" height="0"' in o))] = \
        f'<rect x="{M}" y="{y}" width="{PW - 2 * M}" height="{h3}" rx="12" fill="{T.band}" stroke="{T.border}"/>'
    arrow(y + h3, y + h3 + 22)

    # 4 ESX host
    y = y + h3 + 22
    c = band(y, 0, 4, "ESX host", ["GPUs in passthrough (DirectPath I/O)"])
    box(BX, c, BW, 112, blue.mark)
    text(BX + 16, c + 28, "The VKS node owns the GPUs", 15, 700, T.ink)
    text(BX + 16, c + 52, "memory fully reserved,", 14.5)
    text(BX + 16, c + 72, "no vMotion for this VM,", 14.5)
    text(BX + 16, c + 92, "the driver runs in the node", 14.5)
    h4 = c + 112 + 14 - y
    out[out.index(next(o for o in out if f'y="{y}" width="{PW - 2 * M}" height="0"' in o))] = \
        f'<rect x="{M}" y="{y}" width="{PW - 2 * M}" height="{h4}" rx="12" fill="{T.band}" stroke="{T.border}"/>'
    arrow(y + h4, y + h4 + 22)

    # 5 servers
    y = y + h4 + 22
    c = band(y, 0, 5, "Server and GPUs", ["two kinds of server"])
    for i, (name, l1, l2) in enumerate([("Server with PCIe cards", "2, 4 or 8 cards per server", "starter block, building block, expansion"),
                                        ("NVIDIA HGX system", "8 GPUs on one board", "all 8 go to one VKS node")]):
        by = c + i * 100
        box(BX, by, BW, 90)
        text(BX + 16, by + 28, name, 15, 700, T.ink)
        text(BX + 16, by + 52, l1, 14.5)
        text(BX + 16, by + 72, l2, 14.5)
    h5 = c + 2 * 100 - 10 + 14 - y
    out[out.index(next(o for o in out if f'y="{y}" width="{PW - 2 * M}" height="0"' in o))] = \
        f'<rect x="{M}" y="{y}" width="{PW - 2 * M}" height="{h5}" rx="12" fill="{T.band}" stroke="{T.border}"/>'

    fy = y + h5 + 28
    text(M, fy, "Sizes above one GPU are model values, not measured.", 14)
    text(M, fy + 20, "In my lab this stack runs on one RTX A5000.", 14)
    text(M, fy + 44, "raimes.ai/building-block", 14, 400, T.dim)
    PH = int(fy + 60)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {PW} {PH}" width="{PW}" height="{PH}" role="img">'
            f'<rect width="{PW}" height="{PH}" fill="{T.bg}"/>' + "".join(out) + "</svg>")


def png(svg_path, png_path):
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False) as f:
        f.write(f'<html><body style="margin:0"><img src="file://{svg_path}" width="{W}" height="{H}"></body></html>')
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=2",
                    f"--window-size={W},{H}", f"--screenshot={png_path}", "file://" + f.name],
                   check=True, capture_output=True)
    os.unlink(f.name)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for mode, name in (("dark", "stack.svg"), ("light", "stack-light.svg")):
        p = os.path.join(OUT, name)
        open(p, "w").write(build(mode))
        print("wrote", p)
    for mode, name in (("dark", "stack-portrait.svg"), ("light", "stack-portrait-light.svg")):
        p = os.path.join(OUT, name)
        open(p, "w").write(build_portrait(mode))
        print("wrote", p)
    png(os.path.join(OUT, "stack-light.svg"), os.path.join(OUT, "stack-light@2x.png"))
    png(os.path.join(OUT, "stack.svg"), os.path.join(tempfile.gettempdir(), "bb-stack-dark.png")) if "--dark-png" in sys.argv else None
