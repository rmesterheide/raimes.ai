#!/usr/bin/env python3
"""Timeline for the look back "2026 on a single-host VCF lab".

Usage: scripts/diagram-single-host-2026.py
Writes into static/images/2026-on-a-single-host-vcf-lab/:
  single-host-timeline-light.svg      light
  single-host-timeline-light@2x.png   light, 2400 px wide, for LinkedIn and the post
Colours come from design/palette.json through raimes_palette.py.
Dates are the dates of the posts, except the build (11 November) and the upgrade (6 and 7 December).
"""
import html
import os
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from raimes_palette import theme

SLUG = "2026-on-a-single-host-vcf-lab"
W, H = 1200, 675
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
FONT = "Helvetica, Arial, sans-serif"

STATIONS = [
    ("11 November", ["Fleet built on one host", "in 5 h 14 min"]),
    ("13 November", ["Model endpoint ordered", "from the catalog"]),
    ("24 November", ["ArgoCD service in", "VCF Automation"]),
    ("1 December", ["NVIDIA NIM as a", "catalog item"]),
    ("6 and 7 December", ["Upgrade from 9.1.1", "to 9.1.2, measured"]),
    ("14 December", ["NVIDIA Run:ai and", "agentgateway on VKS"]),
    ("20 December", ["AgentMinder", "on VKS"]),
]


def build():
    T = theme("light")
    blue, orange = T.cat("blue"), T.cat("orange")
    out = []

    def text(x, y, s, size=15, weight=400, fill=None, anchor="start"):
        out.append(f'<text x="{x}" y="{y}" font-family="{FONT}" font-size="{size}" font-weight="{weight}" '
                   f'fill="{fill or T.ink}" text-anchor="{anchor}">{html.escape(s)}</text>')

    out.append(f'<rect width="{W}" height="{H}" fill="{T.bg}"/>')
    text(60, 70, "One host, one VMware Cloud Foundation (VCF) fleet", 32, 700, T.brand.navy)
    text(60, 104, "Seven weeks in my lab in 2026, built along William Lam's single-host path", 18, 400, T.muted)

    # timeline
    y = 330
    x0, x1 = 100, W - 100
    step = (x1 - x0) / (len(STATIONS) - 1)
    out.append(f'<line x1="{x0}" y1="{y}" x2="{x1}" y2="{y}" stroke="{T.line}" stroke-width="4" stroke-linecap="round"/>')
    for i, (date, lines) in enumerate(STATIONS):
        x = round(x0 + i * step)
        c = orange if i == 0 else blue
        up = i % 2 == 0
        stem = 46
        ys = y - stem if up else y + stem
        out.append(f'<line x1="{x}" y1="{y}" x2="{x}" y2="{ys}" stroke="{T.line}" stroke-width="2"/>')
        out.append(f'<circle cx="{x}" cy="{y}" r="9" fill="{c.mark}" stroke="{T.bg}" stroke-width="3"/>')
        anchor = "start" if i == 0 else "end" if i == len(STATIONS) - 1 else "middle"
        tx = x - 12 if i == 0 else x + 12 if i == len(STATIONS) - 1 else x
        if up:
            base = ys - 12 - 20 * (len(lines) - 1)
            text(tx, base - 24, date, 15, 700, c.text, anchor)
            for k, line in enumerate(lines):
                text(tx, base + 20 * k, line, 15, 400, T.ink, anchor)
        else:
            text(tx, ys + 24, date, 15, 700, c.text, anchor)
            for k, line in enumerate(lines):
                text(tx, ys + 48 + 20 * k, line, 15, 400, T.ink, anchor)

    # host band
    by, bh = 520, 96
    out.append(f'<rect x="60" y="{by}" width="{W - 120}" height="{bh}" rx="12" fill="{T.band}" stroke="{T.line}"/>')
    out.append(f'<rect x="60" y="{by}" width="6" height="{bh}" rx="3" fill="{orange.mark}"/>')
    text(88, by + 38, "One physical host", 18, 700, T.brand.navy)
    text(88, by + 66, "64 cores, 512 GB of DRAM, one GPU. A lab setup, not a supported deployment.", 15, 400, T.muted)
    text(W - 84, by + 38, "28 December 2026", 15, 700, orange.text, "end")
    text(W - 84, by + 66, "235 vCPUs and 889 GiB configured", 15, 400, T.ink, "end")

    text(60, H - 22, "VKS: vSphere Kubernetes Service", 12, 400, T.dim)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">'
            + "".join(out) + "</svg>")


def main():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    d = os.path.join(root, "static", "images", SLUG)
    os.makedirs(d, exist_ok=True)
    svg = build()
    p_svg = os.path.join(d, "single-host-timeline-light.svg")
    open(p_svg, "w").write(svg)
    p_png = os.path.join(d, "single-host-timeline-light@2x.png")
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False) as f:
        f.write(f'<html><body style="margin:0;background:#fff">{svg}</body></html>')
    subprocess.run([CHROME, "--headless", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=2",
                    f"--window-size={W},{H}", f"--screenshot={p_png}", "file://" + f.name],
                   check=True, capture_output=True)
    os.unlink(f.name)
    print(p_svg)
    print(p_png)


if __name__ == "__main__":
    main()
