#!/usr/bin/env python3
"""The path of one order, animated: a restricted user orders the catalog item Model Endpoint in
VCF Automation, the order runs through ArgoCD, Git, Harbor, Run:ai and agentgateway, and the first
call answers. Palette B, visual language of diagram-runai-maas.py.

Usage: scripts/anim-runai-order.py                       writes the animated SVG for the post
       scripts/anim-runai-order.py --freeze 6.5 --out X  writes a copy paused at 6.5 s (frame check)
       scripts/anim-runai-order.py ... --png Y           also renders the written SVG with Chrome

Writes static/images/model-endpoint-from-the-catalog-on-run-ai-with-weights-from-harbor/order-animated.svg
CSS keyframes only (no script, no external file), so it runs inside <img>. One loop of 19 s.
prefers-reduced-motion shows the end state: all steps lit, 71 s, 40 % filled, the first answer.

Storyboard (seconds of the loop):
  0.0  everything dim
  0.8  step 1 lit, clock starts (ring only, no numbers on the way: the post has no per-step times)
  2.2  step 2   3.6 step 3 (Git card lights)   5.0 step 4 (Harbor card, pull bar fills)
  6.4  step 5 (the 40 % share on the card fills)   7.8 step 6 (route /team-a-chat/v1 at the gateway)
  9.2  step 7   10.0 clock full: "Successful after 71 s", including the pull of 6.5 GB
  10.6 request dot: Application -> agentgateway (key check) -> team-a-chat; 13.3 answer dot back
  15.5 result line: 0.84 s, 25 tokens in, 47 out, 67 tokens per second
  18.0 fade to the start, loop of 19 s
Every label and number is taken from the post text (lines noted in the report of 2026-12-13).
"""
import html
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from raimes_palette import theme  # noqa: E402

SLUG = "model-endpoint-from-the-catalog-on-run-ai-with-weights-from-harbor"
NAME = "order-animated.svg"
W, H = 900, 692
LOOP = 19.0
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
FONT = "Helvetica, Arial, sans-serif"
MONO = "Menlo, Consolas, monospace"

STEPS_AT = [0.8 + 1.4 * i for i in range(7)]  # step i lights at this second
OUT_A, OUT_B = 18.0, 18.6                      # fade back to the start
CLOCK_END = 10.0
CALL0 = 10.6
RESULT_AT = 15.5

# left column: the seven steps
CX = 60            # x of the step circles
Y1, PITCH = 122, 52
# right column
RX, RW = 476, 392
# bottom band: the first call
APP = (50, 182)    # x, width
GW = (312, 260)
EP = (652, 198)
BY, BH = 522, 86   # box top, height


def pct(t):
    s = f"{t / LOOP * 100:.3f}".rstrip("0").rstrip(".")
    return s + "%"


def build(freeze=None):
    T = theme("dark")
    blue, orange, purple = T.cat("blue"), T.cat("orange"), T.cat("aubergine")
    out, css = [], []
    add = out.append

    def keyframes(name, frames, extra=""):
        """frames: list of (second, css declarations); 0 and LOOP are added when missing."""
        frames = sorted(frames)
        if frames[0][0] > 0:
            frames.insert(0, (0, frames[0][1]))
        if frames[-1][0] < LOOP:
            frames.append((LOOP, frames[-1][1]))
        body = "".join(f"{pct(t)}{{{d}}}" for t, d in frames)
        css.append(f"@keyframes {name}{{{body}}}")
        css.append(f".{name}{{animation-name:{name};{extra}}}")
        return f"a {name}"

    def appear(name, t_on, dur=0.35):
        return keyframes(name, [(t_on, "opacity:0"), (t_on + dur, "opacity:1"),
                                (OUT_A, "opacity:1"), (OUT_B, "opacity:0")])

    def dimmer(name, t_on, level=0.66):
        return keyframes(name, [(t_on, f"opacity:{level}"), (t_on + 0.4, "opacity:0"),
                                (OUT_A, "opacity:0"), (OUT_B, f"opacity:{level}")])

    def text(x, y, s, size=14, weight=400, fill=None, anchor="start", family=FONT, cls=None, opacity=None):
        s = s.replace("  ", "\u00a0 ")  # keep double spaces, SVG collapses plain ones
        c = f' class="{cls}"' if cls else ""
        o = f' opacity="{opacity}"' if opacity is not None else ""
        add(f'<text x="{x}" y="{y}" font-family="{family}" font-size="{size}" font-weight="{weight}" '
            f'fill="{fill or T.muted}" text-anchor="{anchor}"{c}{o}>{rich(s, size)}</text>')

    def rich(s, size):
        """`code` parts in the monospace font."""
        parts = s.split("`")
        r = []
        for i, p in enumerate(parts):
            if not p:
                continue
            if i % 2:
                r.append(f'<tspan font-family="{MONO}" font-size="{size - 1}">{html.escape(p)}</tspan>')
            else:
                r.append(html.escape(p))
        return "".join(r)

    def card(x, y, w, h, cat, title, lines=(), title_size=16):
        add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{T.box}" stroke="{T.line}"/>')
        add(f'<rect x="{x}" y="{y}" width="{w}" height="4" rx="2" fill="{cat.mark}"/>')
        if title:
            text(x + 16, y + 28, title, title_size, 700, T.ink)
        yy = y + 50
        for ln in lines:
            text(x + 16, yy, ln, 14, 400, T.muted)
            yy += 21

    # ---- canvas and title ------------------------------------------------------------------
    add(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
        f'role="img" aria-label="The path of one order from the catalog of VCF Automation to a model '
        f'endpoint on NVIDIA Run:ai, in seven steps, and the first call through agentgateway">')
    add("<!--STYLE-->")
    add("<defs>")
    for c in (blue,):
        add(f'<marker id="m{c.mark[1:]}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
            f'orient="auto-start-reverse"><path d="M1 1L9 5L1 9" fill="none" stroke="{c.mark}" '
            f'stroke-width="1.8"/></marker>')
    add("</defs>")
    add(f'<rect width="{W}" height="{H}" fill="{T.bg}"/>')
    text(32, 44, "The path of one order", 24, 700, T.ink)
    text(32, 70, "From the catalog of VMware Cloud Foundation (VCF) Automation to a model endpoint "
                 "on NVIDIA Run:ai", 15, 400, T.muted)

    # ---- left column: seven steps ----------------------------------------------------------
    steps = [
        (orange, "A restricted user orders", "Model Endpoint: Gemma 4 12B, 40 %, `team-a-chat`"),
        (orange, "One ArgoCD Application", "`model-team-a-chat`, form values as parameters"),
        (orange, "ArgoCD renders the chart", "`model-endpoint` from Git, applied to the cluster"),
        (purple, "Weights from Harbor", "a job pulls 6.5 GB to the shared volume"),
        (orange, "Run:ai places the pod", "llama.cpp on the 40 % share, vLLM keeps 60 %"),
        (blue, "Own path at agentgateway", "`/team-a-chat/v1`, API key of the team"),
        (orange, "Synced and Healthy", "VCF Automation reports success"),
    ]
    ys = [Y1 + PITCH * i for i in range(7)]
    cy = [y + 4 for y in ys]
    span = cy[-1] - cy[0]
    add(f'<rect x="{CX - 1}" y="{cy[0]}" width="2" height="{span}" fill="{T.line}"/>')
    # progress line, grows with the cursor
    frames = [(0, "transform:scaleY(0)")]
    for i, t in enumerate(STEPS_AT):
        if i:
            frames.append((t - 0.55, f"transform:scaleY({(i - 1) / 6:.4f})"))
        frames.append((t, f"transform:scaleY({i / 6:.4f})"))
    frames += [(OUT_A, "transform:scaleY(1);opacity:1"), (OUT_B, "transform:scaleY(1);opacity:0")]
    frames = [(t, d if "opacity" in d else d + ";opacity:1") for t, d in frames]
    cls = keyframes("prog", frames, "transform-box:fill-box;transform-origin:50% 0")
    add(f'<rect class="{cls} e" x="{CX - 1.5}" y="{cy[0]}" width="3" height="{span}" fill="{orange.mark}"/>')

    for i, ((cat, title, detail), y, c) in enumerate(zip(steps, ys, cy)):
        # dim state
        add(f'<circle cx="{CX}" cy="{c}" r="13" fill="{T.box}" stroke="{T.line}" stroke-width="1.5"/>')
        text(CX, c + 5, str(i + 1), 14, 700, T.dim, "middle")
        text(CX + 28, y, title, 16, 700, T.dim)
        # lit state
        add(f'<g class="{appear(f"st{i + 1}", STEPS_AT[i])}">')
        add(f'<circle cx="{CX}" cy="{c}" r="13" fill="{cat.mark}"/>')
        text(CX, c + 5, str(i + 1), 14, 700, T.badge_text, "middle")
        text(CX + 28, y, title, 16, 700, T.ink)
        text(CX + 28, y + 21, detail, 14, 400, T.muted)
        add("</g>")
    # cursor ring that walks down the steps
    frames = [(0, f"transform:translateY(0px);opacity:0"), (0.4, "transform:translateY(0px);opacity:0"),
              (STEPS_AT[0], "transform:translateY(0px);opacity:1")]
    for i in range(1, 7):
        frames.append((STEPS_AT[i] - 0.55, f"transform:translateY({cy[i - 1] - cy[0]}px);opacity:1"))
        frames.append((STEPS_AT[i], f"transform:translateY({cy[i] - cy[0]}px);opacity:1"))
    frames += [(CLOCK_END, f"transform:translateY({span}px);opacity:1"),
               (CLOCK_END + 0.4, f"transform:translateY({span}px);opacity:0")]
    cls = keyframes("cur", frames)
    add(f'<circle class="{cls} e" cx="{CX}" cy="{cy[0]}" r="19" fill="none" stroke="{orange.mark}" '
        f'stroke-width="2.5" opacity="0"/>')

    # ---- right column: clock ---------------------------------------------------------------
    y0 = 96
    card(RX, y0, RW, 94, orange, "")
    ccx, ccy, r = RX + 46, y0 + 48, 27
    # plain track, no tick marks: ticks would read as a 60-second dial, the post gives only the 71 s total
    add(f'<circle cx="{ccx}" cy="{ccy}" r="{r}" fill="none" stroke="{T.line}" stroke-width="6"/>')
    circ = 2 * 3.14159265 * r
    cls = keyframes("clk", [(0, f"stroke-dashoffset:{circ:.2f};opacity:1"),
                            (STEPS_AT[0], f"stroke-dashoffset:{circ:.2f};opacity:1"),
                            (CLOCK_END, "stroke-dashoffset:0;opacity:1"),
                            (OUT_A, "stroke-dashoffset:0;opacity:1"),
                            (OUT_B, "stroke-dashoffset:0;opacity:0")])
    add(f'<circle class="{cls}" cx="{ccx}" cy="{ccy}" r="{r}" fill="none" stroke="{orange.mark}" '
        f'stroke-width="6" stroke-dasharray="{circ:.2f}" transform="rotate(-90 {ccx} {ccy})"/>')
    tx = RX + 98
    text(tx, y0 + 30, "Order in VCF Automation", 13, 700, orange.text)
    cls = keyframes("prg", [(0.5, "opacity:0"), (STEPS_AT[0], "opacity:1"), (CLOCK_END - 0.1, "opacity:1"),
                            (CLOCK_END + 0.2, "opacity:0")])
    text(tx, y0 + 56, "In progress", 18, 700, T.muted, cls=cls, opacity=0)
    add(f'<g class="{appear("ok", CLOCK_END, 0.4)}">')
    text(ccx, ccy + 6, "71 s", 16, 700, T.ink, "middle")
    text(tx, y0 + 56, "Successful after 71 s", 18, 700, T.ink)
    text(tx, y0 + 78, "including the pull of 6.5 GB", 13, 400, T.muted)
    add("</g>")

    # ---- right column: the card ------------------------------------------------------------
    y0 = 206
    card(RX, y0, RW, 134, blue, "RTX A5000 in passthrough")
    text(RX + 16, y0 + 48, "Run:ai places the pods on shares of the GPU", 13, 700, blue.text)
    bx, by, bw, bh = RX + 18, y0 + 62, RW - 36, 56
    w60 = round(bw * 0.6, 1)
    add(f'<rect x="{bx}" y="{by}" width="{w60}" height="{bh}" rx="6" fill="{blue.mark}" fill-opacity="0.28" '
        f'stroke="{blue.mark}" stroke-width="1.5"/>')
    text(bx + 12, by + 24, "Gemma 4 12B · vLLM", 14, 700, T.ink)
    text(bx + 12, by + 44, "standing, 60 %", 13, 400, T.ink)
    x40, w40 = bx + w60 + 3, bw - w60 - 3
    add(f'<rect x="{x40}" y="{by}" width="{w40}" height="{bh}" rx="6" fill="none" stroke="{T.line}" '
        f'stroke-width="1.5" stroke-dasharray="5 4"/>')
    cls = keyframes("ph", [(STEPS_AT[4], "opacity:1"), (STEPS_AT[4] + 0.3, "opacity:0"),
                           (OUT_B, "opacity:0"), (LOOP, "opacity:1")])
    text(x40 + w40 / 2, by + 33, "40 % for orders", 13, 400, T.muted, "middle", cls=cls, opacity=0)
    cls = keyframes("f40", [(0, "transform:scaleX(0);opacity:1"), (STEPS_AT[4], "transform:scaleX(0);opacity:1"),
                            (STEPS_AT[4] + 1.0, "transform:scaleX(1);opacity:1"),
                            (OUT_A, "transform:scaleX(1);opacity:1"), (OUT_B, "transform:scaleX(1);opacity:0"),
                            (LOOP, "transform:scaleX(0);opacity:0")],
                    "transform-box:fill-box;transform-origin:0 50%")
    add(f'<rect class="{cls} e" x="{x40}" y="{by}" width="{w40}" height="{bh}" rx="6" fill="{orange.mark}"/>')
    add(f'<g class="{appear("l40", STEPS_AT[4] + 0.8)}">')
    text(x40 + 12, by + 24, "team-a-chat", 14, 700, T.badge_text)
    text(x40 + 12, by + 44, "llama.cpp, 40 %", 13, 400, T.badge_text)
    add("</g>")

    # ---- right column: Git and Harbor ------------------------------------------------------
    y0, hw = 356, (RW - 16) / 2
    card(RX, y0, hw, 100, orange, "Git", ["chart `model-endpoint`"])
    text(RX + 16, y0 + 90, "read by ArgoCD", 13, 400, T.muted)
    add(f'<rect class="{dimmer("dgit", STEPS_AT[2])}" x="{RX - 1}" y="{y0 - 1}" width="{hw + 2}" height="102" '
        f'rx="10" fill="{T.bg}" opacity="0"/>')
    hx = RX + hw + 16
    card(hx, y0, hw, 100, purple, "Harbor", ["registry inside the lab"])
    pbx, pby, pbw = hx + 16, y0 + 64, hw - 32
    add(f'<rect x="{pbx}" y="{pby}" width="{pbw}" height="8" rx="4" fill="{T.line}"/>')
    cls = keyframes("bar", [(0, "transform:scaleX(0);opacity:1"), (STEPS_AT[3], "transform:scaleX(0);opacity:1"),
                            (STEPS_AT[3] + 1.2, "transform:scaleX(1);opacity:1"),
                            (OUT_A, "transform:scaleX(1);opacity:1"), (OUT_B, "transform:scaleX(1);opacity:0"),
                            (LOOP, "transform:scaleX(0);opacity:0")],
                    "transform-box:fill-box;transform-origin:0 50%")
    add(f'<rect class="{cls}" x="{pbx}" y="{pby}" width="{pbw}" height="8" rx="4" fill="{purple.mark}"/>')
    text(pbx, y0 + 90, "weights to the volume", 13, 400, T.muted)
    add(f'<rect class="{dimmer("dhb", STEPS_AT[3])}" x="{hx - 1}" y="{y0 - 1}" width="{hw + 2}" height="102" '
        f'rx="10" fill="{T.bg}" opacity="0"/>')

    # ---- bottom band: the first call -------------------------------------------------------
    zy = 482
    add(f'<rect x="32" y="{zy}" width="{W - 64}" height="170" rx="14" fill="{T.band}" stroke="{T.line}" '
        f'stroke-dasharray="6 5"/>')
    text(50, zy + 26, "First call through the gateway", 15, 700, T.ink)
    mid = BY + BH / 2
    up, lo = mid - 12, mid + 12
    a_r, g_l, g_r, e_l = APP[0] + APP[1], GW[0], GW[0] + GW[1], EP[0]
    m = f"url(#m{blue.mark[1:]})"
    for x1, x2, yy in ((a_r + 4, g_l - 3, up), (g_r + 4, e_l - 3, up), (e_l - 4, g_r + 3, lo), (g_l - 4, a_r + 3, lo)):
        add(f'<line x1="{x1}" y1="{yy}" x2="{x2}" y2="{yy}" stroke="{blue.mark}" stroke-width="2" '
            f'stroke-opacity="0.75" marker-end="{m}"/>')
    # dots run behind the boxes, so they vanish inside a box and come out on the other side
    x_start, x_gw_in, x_gw_out, x_end = a_r - 24, g_l + 12, g_r - 12, e_l + 24

    def dot(name, y, path):
        fr = [(path[0][0] - 0.1, f"transform:translateX({path[0][1] - x_start}px);opacity:0")]
        fr += [(t, f"transform:translateX({x - x_start}px);opacity:1") for t, x in path]
        fr.append((path[-1][0] + 0.1, f"transform:translateX({path[-1][1] - x_start}px);opacity:0"))
        cls = keyframes(name, fr)
        add(f'<circle class="{cls}" cx="{x_start}" cy="{y}" r="8" fill="{blue.mark}" opacity="0"/>')

    # request: 0.7 s visible in each gap, 0.6 s inside the gateway (key check), then into the endpoint
    dot("rq", up, [(CALL0, x_start), (CALL0 + 0.15, a_r), (CALL0 + 0.85, x_gw_in), (CALL0 + 1.45, x_gw_out),
                   (CALL0 + 2.15, e_l), (CALL0 + 2.3, x_end)])
    a0 = CALL0 + 2.7
    dot("an", lo, [(a0, x_end), (a0 + 0.15, e_l), (a0 + 0.85, x_gw_out), (a0 + 1.45, x_gw_in),
                   (a0 + 2.15, a_r), (a0 + 2.3, x_start)])

    card(APP[0], BY, APP[1], BH, blue, "Application", ["API key of the team"])
    card(GW[0], BY, GW[1], BH, blue, "agentgateway", ["checks the key, counts tokens"])
    add(f'<g class="{appear("rt", STEPS_AT[5])}">')
    text(GW[0] + 16, BY + 71, "`/team-a-chat/v1`", 15, 700, blue.text)
    add("</g>")
    card(EP[0], BY, EP[1], BH, blue, "team-a-chat", ["Gemma 4 12B, llama.cpp", "on the 40 % share"])
    add(f'<rect class="{dimmer("dep", STEPS_AT[4])}" x="{EP[0] - 1}" y="{BY - 1}" width="{EP[1] + 2}" '
        f'height="{BH + 2}" rx="10" fill="{T.band}" opacity="0"/>')

    def pulse(name, x, w, spans):
        fr = []
        for t0, t1 in spans:
            fr += [(t0, "opacity:0"), (t0 + 0.2, "opacity:1"), (t1 - 0.2, "opacity:1"), (t1, "opacity:0")]
        cls = keyframes(name, fr)
        add(f'<rect class="{cls}" x="{x - 2}" y="{BY - 2}" width="{w + 4}" height="{BH + 4}" rx="11" fill="none" '
            f'stroke="{blue.mark}" stroke-width="3" opacity="0"/>')

    pulse("pg", GW[0], GW[1], [(CALL0 + 0.75, CALL0 + 1.55), (a0 + 0.75, a0 + 1.55)])
    pulse("pe", EP[0], EP[1], [(CALL0 + 2.05, a0 + 0.25)])
    add(f'<g class="{appear("res", RESULT_AT, 0.5)}">')
    text(50, zy + 156, "Answer in 0.84 s  ·  25 tokens in, 47 out  ·  67 tokens per second", 15, 700, blue.text)
    add("</g>")

    # ---- footer ----------------------------------------------------------------------------
    text(32, H - 18, "raimes.ai  ·  one order in the lab  ·  single run on one host with one card", 13, 400, T.dim)
    add("</svg>")

    style = [".a{animation-duration:%gs;animation-iteration-count:infinite;animation-timing-function:linear;"
             "animation-fill-mode:both}" % LOOP, ".e{animation-timing-function:ease-in-out}"]
    style += css
    style.append("@media (prefers-reduced-motion:reduce){.a{animation:none!important}}")
    if freeze is not None:
        style.append(".a{animation-play-state:paused!important;animation-delay:-%gs!important}" % freeze)
    svg = "\n".join(out).replace("<!--STYLE-->", "<style>" + "\n".join(style) + "</style>")
    return svg


def render(svg_path, png_path, width=W, height=H, extra=()):
    subprocess.run([CHROME, "--headless=new", "--hide-scrollbars", f"--window-size={width},{height}",
                    f"--screenshot={png_path}", *extra, "file://" + os.path.abspath(svg_path)],
                   check=True, capture_output=True)


def main():
    args = sys.argv[1:]

    def opt(flag):
        return args[args.index(flag) + 1] if flag in args else None

    freeze = opt("--freeze")
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    path = opt("--out") or os.path.join(root, "static", "images", SLUG, NAME)
    if freeze is not None and not opt("--out"):
        sys.exit("--freeze needs --out PATH (the post folder keeps only the live file)")
    svg = build(float(freeze) if freeze is not None else None)
    with open(path, "w", encoding="utf-8") as f:
        f.write(svg)
    print(path, len(svg.encode()), "bytes")
    png = opt("--png")
    if png:
        render(path, png)
        print(png)


if __name__ == "__main__":
    main()
