#!/usr/bin/env python3
"""Logical view of the lab: model as a service on NVIDIA Run:ai, agentgateway and VCF Automation.

Usage: scripts/diagram-runai-maas.py
Writes into static/images/model-endpoint-from-the-catalog-on-run-ai-with-weights-from-harbor/:
  environment.svg, environment@2x.png              dark
  environment-light.svg, environment-light@2x.png  light, for LinkedIn
Colours: palette B from design/palette.json through raimes_palette.
The picture shows the built state, without load values.
"""
import html
import os
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from raimes_palette import theme  # noqa: E402

SLUG = "model-endpoint-from-the-catalog-on-run-ai-with-weights-from-harbor"
W, H = 1200, 892
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
FONT = "Helvetica, Arial, sans-serif"


def build(mode):
    T = theme(mode)
    blue, orange, purple = T.cat("blue"), T.cat("orange"), T.cat("aubergine")
    out = []

    def text(x, y, s, size=13, weight=400, fill=None, anchor="start"):
        out.append(f'<text x="{x}" y="{y}" font-family="{FONT}" font-size="{size}" font-weight="{weight}" '
                   f'fill="{fill or T.muted}" text-anchor="{anchor}">{html.escape(s)}</text>')

    def card(x, y, w, h, cat, title, sub, lines):
        out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{T.box}" stroke="{T.line}"/>')
        out.append(f'<rect x="{x}" y="{y}" width="{w}" height="4" rx="2" fill="{cat.mark}"/>')
        text(x + 14, y + 28, title, 15, 700, T.ink)
        text(x + 14, y + 47, sub, 12, 700, cat.text)
        yy = y + 69
        for line in lines:
            text(x + 14, yy, line, 13, 400, T.ink if mode == "light" else T.muted)
            yy += 18

    def zone(x, y, w, h, title, note="", nx=0):
        out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" fill="{T.band}" stroke="{T.line}" '
                   f'stroke-dasharray="6 5"/>')
        text(x + 18, y + 26, title, 14, 700, T.ink)
        if note:
            text(x + nx, y + 26, note, 12, 400, T.muted)

    def arrow(points, cat, label="", lx=0, ly=0, anchor="start"):
        d = "M" + " L".join(f"{x} {y}" for x, y in points)
        out.append(f'<path d="{d}" fill="none" stroke="{cat.mark}" stroke-width="2" marker-end="url(#m{cat.mark[1:]})"/>')
        if label:
            text(lx, ly, label, 12, 700, cat.text, anchor)

    out.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">')
    out.append("<defs>")
    for c in (blue, orange, purple):
        out.append(f'<marker id="m{c.mark[1:]}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
                   f'orient="auto-start-reverse"><path d="M1 1L9 5L1 9" fill="none" stroke="{c.mark}" stroke-width="1.8"/></marker>')
    out.append("</defs>")
    out.append(f'<rect width="{W}" height="{H}" fill="{T.bg}"/>')

    text(40, 46, "Model as a service on NVIDIA Run:ai and VMware Cloud Foundation", 24, 700, T.ink)
    text(40, 72, "Logical view of the lab: one host, one GPU, everything in the cluster comes from Git", 14, 400, T.muted)

    # legend
    for i, (c, s) in enumerate(((orange, "order and GitOps"), (blue, "model call"), (purple, "model weights"))):
        x = 800 + i * 0
        y = 32 + i * 18
        out.append(f'<line x1="{x + 170}" y1="{y - 4}" x2="{x + 200}" y2="{y - 4}" stroke="{c.mark}" stroke-width="3"/>')
        text(x + 210, y, s, 12, 700, c.text)

    # top row: who and what
    card(40, 100, 200, 104, orange, "Platform user", "restricted role", ["orders in the portal,", "sees her own orders"])
    card(290, 100, 270, 104, orange, "VCF Automation", "catalog item Model Endpoint",
         ["blueprint: one order creates", "one ArgoCD Application"])
    card(600, 100, 280, 104, orange, "Git repository", "single source",
         ["platform, chart model-endpoint,", "list of models"])
    card(920, 100, 240, 104, blue, "Application", "OpenAI-compatible client", ["calls with the API key", "of its team"])

    # Supervisor namespace with ArgoCD
    zone(270, 225, 630, 128, "Supervisor namespace")
    card(290, 258, 590, 84, orange, "ArgoCD", "Supervisor Service",
         ["Applications for the platform, and one Application per order"])

    # left column: registry and source
    card(40, 405, 200, 104, purple, "Harbor", "registry in the lab", ["model weights as", "OCI artifacts"])
    card(40, 565, 200, 104, purple, "Hugging Face", "source of the models", ["pinned revision,", "checksum per file"])

    # VKS cluster
    zone(270, 365, 890, 340, "vSphere Kubernetes Service (VKS) cluster", "built by ArgoCD from Git", 330)
    card(290, 405, 270, 100, purple, "Model store jobs", "run on every sync",
         ["import to Harbor,", "pull to the volume"])
    card(590, 405, 270, 100, orange, "NVIDIA Run:ai", "KAI Scheduler",
         ["project per team, places pods", "on shares of the GPU"])
    card(890, 405, 250, 100, blue, "agentgateway", "VKS add-on",
         ["address per endpoint, API key", "per team, token count"])

    zone(290, 525, 850, 165, "GPU node", "one RTX A5000 (24 GB) in passthrough", 560)
    card(308, 563, 240, 112, purple, "Model volume", "shared by all model pods",
         ["weights from Harbor,", "pulled once per model"])
    card(572, 563, 270, 112, blue, "Standing model", "60 % share, from Git",
         ["Gemma 4 12B on vLLM"])
    card(866, 563, 256, 112, blue, "Ordered endpoint", "40 % share, from the catalog",
         ["Gemma 4 12B on llama.cpp"])

    # foundation: the VKS stack in front, VCF below
    out.append(f'<rect x="40" y="722" width="1120" height="92" rx="10" fill="{T.brand.blue}"/>')
    text(58, 749, "vSphere Kubernetes Service (VKS) 3.8.1  ·  Kubernetes v1.36", 16, 700, "#ffffff")
    text(1142, 749, "CNCF Kubernetes AI Conformance: VKS 3.7 (v1.36), VKS 3.8 (v1.37)", 13, 700, "#ffffff", "end")
    cx = 58
    for chip in ("Cluster API, ClusterClass", "DRA API", "Gateway API", "Antrea CNI", "vSphere CSI",
                 "VKS add-ons: Istio, agentgateway", "Ubuntu 24.04, containerd"):
        cw = int(len(chip) * 6.7) + 24
        out.append(f'<rect x="{cx}" y="766" width="{cw}" height="30" rx="15" fill="#ffffff" fill-opacity="0.16" '
                   f'stroke="#ffffff" stroke-opacity="0.45"/>')
        text(cx + cw / 2, 786, chip, 12, 700, "#ffffff", "middle")
        cx += cw + 10
    out.append(f'<rect x="40" y="826" width="1120" height="42" rx="10" fill="{T.brand.navy}"/>')
    text(600, 852, "VMware Cloud Foundation 9.1.2  ·  vSphere Supervisor  ·  NSX  ·  vSAN  ·  one ESX host",
         14, 700, "#ffffff", "middle")

    # order and GitOps (orange)
    arrow([(240, 152), (286, 152)], orange)
    arrow([(500, 204), (500, 254)], orange, "creates", 508, 222)
    arrow([(740, 204), (740, 254)], orange, "reads", 748, 222)
    arrow([(585, 342), (585, 361)], orange, "applies", 597, 361)
    arrow([(725, 505), (725, 559)], orange)

    # model call (blue)
    arrow([(1040, 204), (1040, 401)], blue, "https", 1048, 300)
    arrow([(1104, 505), (1104, 559)], blue)
    arrow([(900, 505), (790, 559)], blue)

    # model weights (purple)
    arrow([(140, 565), (140, 513)], purple, "import", 148, 544)
    arrow([(240, 457), (286, 457)], purple)
    arrow([(425, 505), (425, 559)], purple)

    out.append("</svg>")
    return "\n".join(out)


def main():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    dest = os.path.join(root, "static", "images", SLUG)
    for mode, suffix in (("dark", ""), ("light", "-light")):
        svg = build(mode)
        path = os.path.join(dest, f"environment{suffix}.svg")
        open(path, "w").write(svg)
        with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False) as f:
            f.write(f'<html><body style="margin:0">{svg}</body></html>')
        png = os.path.join(dest, f"environment{suffix}@2x.png")
        subprocess.run([CHROME, "--headless=new", "--hide-scrollbars", "--force-device-scale-factor=2",
                        f"--window-size={W},{H}", f"--screenshot={png}", "file://" + f.name],
                       check=True, capture_output=True)
        os.unlink(f.name)
        print(path, png)


if __name__ == "__main__":
    main()
