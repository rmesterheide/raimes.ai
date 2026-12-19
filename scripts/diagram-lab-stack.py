#!/usr/bin/env python3
"""The lab stack for the /lab page in one picture, six layers from the host up to the gateway.
Palette B, light like the pictures of the Building Block page.

Usage: scripts/diagram-lab-stack.py
Writes into static/images/lab/:
  lab-stack-light.svg            wide, for the page
  lab-stack-portrait-light.svg   one column, for phones (the page shows it below 700 px)
"""
import html
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from raimes_palette import theme  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "static", "images", "lab")
FONT = "Helvetica, Arial, sans-serif"

# (title, wide line, portrait lines, accent: "blue" software, "orange" entry, None hardware)
LAYERS = [
    ("agentgateway", "one address for all models, an API key and a token budget per team",
     ["one address for all models,", "an API key and a token budget per team"], "orange"),
    ("Models", "models on fractions of the GPU, small models on a CPU node pool",
     ["models on fractions of the GPU,", "small models on a CPU node pool"], "blue"),
    ("NVIDIA Run:ai 3.0", "the open source release: projects, quotas, GPU fractions",
     ["the open source release:", "projects, quotas, GPU fractions"], "blue"),
    ("vSphere Kubernetes Service (VKS)", "one cluster with Kubernetes 1.36, built from Git with ArgoCD",
     ["one cluster with Kubernetes 1.36,", "built from Git with ArgoCD"], "blue"),
    ("VMware Cloud Foundation (VCF) 9.1.2", "on a single host, with VCF Automation and its catalog",
     ["on a single host,", "with VCF Automation and its catalog"], "blue"),
    ("One server", "AMD EPYC 7713, 512 GB memory plus memory tiering on Optane, NVIDIA RTX A5000 in passthrough",
     ["AMD EPYC 7713, 512 GB memory", "plus memory tiering on Optane,", "NVIDIA RTX A5000 in passthrough"], None),
]


def build(mode, portrait):
    T = theme(mode)
    W = 620 if portrait else 1200
    M = 24
    out = []
    add = out.append

    def text(x, y, s, size, weight=400, fill=None):
        add(f'<text x="{x}" y="{y}" font-family="{FONT}" font-size="{size}" font-weight="{weight}" '
            f'fill="{fill or T.muted}">{html.escape(s)}</text>')

    title_size, sub_size = (26, 16) if portrait else (24, 15)
    text(M, 42, "What runs in my lab", title_size, 700, T.ink)
    text(M, 68, "one host, one GPU, everything built from Git", sub_size)

    y = 92
    name_size, line_size, lh = (21, 19, 25) if portrait else (17, 15, 20)
    for title, wide, lines, accent in LAYERS:
        body = lines if portrait else [wide]
        h = 22 + name_size + 14 + lh * len(body)
        mark = T.cat(accent).mark if accent else T.dim
        add(f'<rect x="{M}" y="{y}" width="{W - 2 * M}" height="{h}" rx="10" fill="{T.box}" stroke="{T.line}"/>')
        add(f'<rect x="{M}" y="{y}" width="5" height="{h}" rx="2" fill="{mark}"/>')
        text(M + 22, y + 14 + name_size, title, name_size, 700, T.ink)
        for i, line in enumerate(body):
            text(M + 22, y + 22 + name_size + 4 + lh * (i + 1) - 4, line, line_size)
        y += h + 10

    text(M, y + 22, "raimes.ai/lab", 14, 400, T.dim)
    H = int(y + 38)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img">'
            f'<rect width="{W}" height="{H}" fill="{T.bg}"/>' + "".join(out) + "</svg>")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for portrait, name in ((False, "lab-stack-light.svg"), (True, "lab-stack-portrait-light.svg")):
        p = os.path.join(OUT, name)
        open(p, "w").write(build("light", portrait))
        print("wrote", p)
