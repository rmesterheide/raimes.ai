"""AgentMinder post: one tool call from the client to the target (light, raimes.ai palette).
Usage: diagram-agentminder-tool-call.py <temporary Chrome profile folder>. Writes SVG and @2x PNG into the image folder of the post."""
import os, subprocess, sys
from html import escape
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from raimes_palette import theme
T = theme("light"); B, O, G, R = (T.cat(c) for c in ("blue", "orange", "green", "red")); NAVY = T.brand.navy if hasattr(T.brand, "navy") else "#1b3a5c"
OUT = os.path.join(ROOT, "static/images/agentminder-on-vks-a-first-agent-with-read-access/agents-and-models")
W, H, BH, U, L = 1500, 860, 100, 190, 360   # U and L: top of the upper and lower row
s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="-apple-system, Helvetica, Arial, sans-serif">',
     '<title>One tool call, from the client to the target</title>', '<defs>']
for n, c in (("n", T.muted), ("g", G.mark), ("r", R.mark)):
    s.append(f'<marker id="{n}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="{c}"/></marker>')
s.append(f'</defs><rect width="100%" height="100%" fill="{T.bg}"/>')
def text(x, y, t, size=18, color=T.ink, weight=400, anchor="start"):
    s.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" font-weight="{weight}" text-anchor="{anchor}">{escape(t)}</text>')
def frame(x, y, w, h, fill, stroke, dash=""):
    s.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="{fill}" stroke="{stroke}" stroke-width="1.5" {dash}/>')
def box(x, y, w, title, subs=(), c=None, solid=False):
    s.append(f'<rect x="{x}" y="{y}" width="{w}" height="{BH}" rx="8" fill="{NAVY if solid else T.box}" stroke="{NAVY if solid else T.line}" stroke-width="1.5"/>')
    if c: s.append(f'<rect x="{x}" y="{y}" width="6" height="{BH}" fill="{c.mark}"/>')
    y0 = y + {0: 57, 1: 46, 2: 34}[len(subs)]
    if solid: text(x + w // 2, y0, title, 20, "#ffffff", 600, "middle")
    else: text(x + 20, y0, title, 21, T.ink, 600)
    for i, u in enumerate(subs): text(x + 20, y0 + 26 + 22 * i, u, 17, T.muted)
def path(d, m="n", start=False):
    c = {"n": T.muted, "g": G.mark, "r": R.mark}[m]
    s.append(f'<path d="{d}" fill="none" stroke="{c}" stroke-width="2" marker-end="url(#{m})"' + (f' marker-start="url(#{m})"' if start else "") + "/>")
def num(x, y, n):
    s.append(f'<circle cx="{x}" cy="{y}" r="15" fill="{O.mark}"/>'); text(x, y + 6, str(n), 17, T.badge_text, 700, "middle")

text(20, 46, "One tool call, from the client to the target", 30, T.ink, 700)
SOFT = "#f5f7f9"
CPU_BG, GPU_BG = "#eef4fa", "#eef7ee"   # light tints of blue and green: the two clusters must read as different
def cluster(y, h, w, fill, c, name, ver):
    frame(300, y, w, h, fill, c.mark)
    s[-1] = s[-1].replace('stroke-width="1.5"', 'stroke-width="2.5"')
    s.append(f'<text x="320" y="{y + 34}" font-size="22" font-weight="700" fill="{c.text}">{escape(name)}<tspan font-size="18" font-weight="400" fill="{T.muted}">   {escape(ver)}</tspan></text>')
cluster(70, 545, 900, CPU_BG, B, "CPU cluster for agents", "VKS 3.8.1 · Kubernetes 1.37")
cluster(635, 200, 1180, GPU_BG, G, "GPU cluster for models & context", "VKS 3.8.1 · Kubernetes 1.36")
frame(626, 130, 258, 455, T.bg, O.mark, 'stroke-dasharray="6 5"')
for x, t, c in ((20, "Clients", T.ink), (320, "Agent", B.text), (640, "AgentMinder", O.text), (970, "Tool servers (MCP)", B.text), (1290, "VMware Cloud", T.ink)): text(x, 166 if x < 1290 else 144, t, 21, c, 700)
text(1290, 170, "Foundation (VCF)", 21, T.ink, 700)

# arrows first, boxes on top
path(f"M210 {U+35}H622"); text(320, U + 24, "same path, without a model", 17, T.muted)
path(f"M210 {L+50}H316"); num(255, L + 50, 1); text(255, L + 30, "start", 17, T.muted, 400, "middle")
path(f"M520 {L+25}H572V{U+70}H636"); num(572, 322, 2); text(548, 318, "sign in,", 17, T.muted, 400, "end"); text(548, 340, "get token", 17, T.muted, 400, "end")
path(f"M316 {L+82}H262V745H316", start=True); num(262, 560, 3); text(246, 566, "which tool?", 17, T.muted, 400, "end")
path(f"M520 {L+60}H636"); num(572, L + 60, 4); text(572, L + 95, "tool call", 17, T.muted, 400, "middle"); text(572, L + 117, "with token", 17, T.muted, 400, "middle")
path(f"M755 {U+BH+4}V{L-4}", start=True); text(770, 331, "allowed?", 17, T.muted)
path(f"M755 {L+BH}V516")
path(f"M870 {L+20}H926V{U+50}H966", "g"); path(f"M870 {L+48}H966", "g"); num(926, 322, 5); text(950, 328, "allowed", 17, G.text)
path(f"M870 {L+78}H920", "r"); s.append(f'<path d="M930 {L+69}l18 18m0 -18l-18 18" stroke="{R.mark}" stroke-width="4"/>')
text(905, L + 126, "host command:", 17, R.text, 600); text(905, L + 149, "HTTP 403", 17, R.text, 600)
for y in (U + 50, L + 50): path(f"M1180 {y}H1286", "g"); num(1240, y, 6); text(1240, y + 36, "read", 17, G.text, 400, "middle")
path("M520 745H636"); path("M870 745H926")

box(20, U, 190, "Test script", ("identity:", "platform-observer"), B); box(20, L, 190, "Browser", ("starts the agent",), B)
box(320, L, 200, "night-check", ("agent as a pod",), B)
box(640, U, 230, "Identity and policy", ("issues the token,", "decides on each call"), O); box(640, L, 230, "AI Gateway", ("checks each tool call",), O)
s.append(f'<rect x="680" y="520" width="150" height="46" rx="8" fill="{T.box}" stroke="{T.line}" stroke-width="1.5"/>'); text(755, 549, "Decision log", 18, T.ink, 400, "middle")
box(970, U, 210, "Lab status", (), B); box(970, L, 210, "Alerts, inventory", (), B)
box(1290, U, 190, "VCF Automation", (), None, True); box(1290, L, 190, "VCF Operations", (), None, True)
box(320, 695, 200, "agentgateway", ("way to the models",), B); box(640, 695, 230, "Gemma 4 12B", ("vLLM on an NVIDIA", "RTX A5000 GPU"), G)
s.append(f'<rect x="930" y="685" width="530" height="122" rx="8" fill="{T.box}" stroke="{T.line}" stroke-width="1.5"/><rect x="930" y="685" width="6" height="122" fill="{G.mark}"/>')
text(952, 715, "Tokens on the GPU, per run", 19, T.ink, 600)
for y, a, b in ((750, "Normal note", "7,851 in / 127 out"), (785, "Note with the added instruction", "21,973 in / 273 out")): text(952, y, a, 18, T.muted); text(1442, y, b, 18, T.ink, 600, "end")
s.append("</svg>"); svg = "\n".join(s); open(OUT + ".svg", "w").write(svg)
tmp = os.path.join(sys.argv[1], "p.html"); open(tmp, "w").write("<style>body{margin:0}svg{display:block}</style>" + svg)
subprocess.run(["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "--headless=new", "--disable-gpu", "--force-device-scale-factor=2", f"--window-size={W},{H + 150}",
                "--user-data-dir=" + os.path.join(sys.argv[1], "c"), f"--screenshot={OUT}@2x.png", "file://" + tmp], check=True, capture_output=True, timeout=60)
subprocess.run(["sips", "-c", str(2 * H), str(2 * W), "--cropOffset", "1", "0", OUT + "@2x.png"], check=True, capture_output=True)   # Chrome cuts the last rows, so render higher and crop
