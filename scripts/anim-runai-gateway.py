#!/usr/bin/env python3
"""Two teams, one gateway, one GPU, animated: team-a and team-b call agentgateway at
https://ai.vcf.internal with their own API key; the gateway counts the tokens of each answer per
team and routes chat to Gemma and audio to Whisper, which share one RTX A5000 by Run:ai GPU
fractions. team-b's four parallel calls use 6,087 tokens against its 5,000 per minute, the next
call gets 429, team-a keeps getting answers. Palette B, visual language of the setup diagram.

Usage: scripts/anim-runai-gateway.py                         writes the animated SVG for the post
       scripts/anim-runai-gateway.py --freeze 6.5 --out X    copy paused at 6.5 s (frame check)
       scripts/anim-runai-gateway.py --static --out X        copy in the reduced-motion state
       scripts/anim-runai-gateway.py ... --png Y [--width N] also renders the copy with Chrome

Writes static/images/two-models-on-one-gpu-behind-one-gateway/gateway-animated.svg
CSS keyframes only (no script, no external file), so it runs inside <img>. One loop of 19 s,
times not to scale. prefers-reduced-motion shows the end state: both bars filled, 6,087 tokens,
the 429 at team-b, the static caption.

Colours follow setup.svg of the same post: team-a blue, gateway orange, team-b aubergine,
GPU green (palette B categories 0 to 3).

Storyboard (seconds of the loop, exact times with --timeline):
  0.0  caption "Every call needs an API key."; 0.5 a team-a chat call, the key chip lights
       for every call that passes it
  1.2  four parallel team-b chat calls to Gemma (1.2 to 1.95); 2.6 a team-a audio call to Whisper
  3.9  caption "The gateway counts the tokens after each answer."; the budget chip lights when a
       chat answer passes it (not for audio, post line 195), a bar grows when the answer
       reaches the team (team-b's fourth step passes the 5,000 mark)
  ~7   "used 6,087 tokens in 38 seconds" under the team-b bar
  7.4  caption "The call after the budget gets HTTP 429."; 7.6 team-b calls again, stops at the
       budget check (chip shows "429" while it waits), back at the card: badge "429 rate limit
       exceeded", held to the end
  9.6  team-a calls again, 10.6 once more; both pass the budget check, its bar grows
 11.6  caption "team-a keeps getting answers."; end state held until 17.8
 17.8  fade to the start, 18.5 first caption fades in again
Every label and number is taken from the post text (lines noted in the report of 2026-12-13).
"""
import html
import math
import os
import subprocess
import sys

sys.dont_write_bytecode = True      # no __pycache__ next to the scripts
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from raimes_palette import theme  # noqa: E402

SLUG = "two-models-on-one-gpu-behind-one-gateway"
NAME = "gateway-animated.svg"
W, H = 900, 660
LOOP = 19.0
SPEED = 260.0          # px per second of a call dot
FADE = 0.15            # dot fade in and out
HOLD_MODEL = 0.6       # a call waits at the model
HOLD_REFUSED = 0.7     # the refused call waits at the budget check
RESET_A, RESET_B = 17.8, 18.5   # end state fades back to the start
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
FONT = "Helvetica, Arial, sans-serif"
MONO = "Menlo, Consolas, monospace"

T = theme("dark")
TA, GW, TB, GPU = (T.cat(i) for i in range(4))   # blue, orange, aubergine, green as in setup.svg

# geometry
TEAM_Y, TEAM_H = 100, 110
TEAMS = {"a": (40, "team-a", TA, 20000), "b": (470, "team-b", TB, 5000)}
CARD_W = 390
BAR_DX, BAR_W, BAR_DY, BAR_H = 18, 354, 46, 14
LIMIT_AT = 0.8                       # the budget mark sits at 80 % of the bar
GW_Y, GW_H = 262, 156                # gateway band 262..418
LANE_X = 450
ENTRY, EXIT = (LANE_X, GW_Y), (LANE_X, GW_Y + GW_H)
KEY_CHIP = (56, 300, 344, 50)        # x, y, w, h
BUDGET_CHIP = (56, 358, 344, 50)
ROUTE_CHIP = (500, 300, 344, 108)
KEY_Y, BUDGET_Y = 325, 383           # where the lane meets the two chips
CHAT_IN = (390, 494)                 # end of the drawn "chat" line at the Gemma box
GPU_Y, GPU_H = 478, 140
SEG_X, SEG_W, SEG_Y, SEG_H = 56, 788, 494, 78
DOT_Y = 533

# the calls: id, team, start second, kind, target in the model
CALLS = [
    ("a1", "a", 0.5, "chat", (420, DOT_Y)),
    ("b1", "b", 1.2, "chat", (300, DOT_Y)),
    ("b2", "b", 1.45, "chat", (328, DOT_Y)),
    ("b3", "b", 1.7, "chat", (356, DOT_Y)),
    ("b4", "b", 1.95, "chat", (384, DOT_Y)),
    ("a2", "a", 2.6, "audio", (618, DOT_Y)),
    ("b5", "b", 7.6, "refused", None),
    ("a3", "a", 9.6, "chat", (420, DOT_Y)),
    ("a4", "a", 10.6, "chat", (420, DOT_Y)),
]
B_TOKENS, B_LIMIT = 6087, 5000       # post line 185 and 44
A_SEG = 0.06                         # one team-a answer as a share of the bar (no number shown)

CAPTIONS = [  # text, from, to (seconds); post line in the report
    ("Every call needs an API key.", 0.0, 3.6),        # last key check (a2) at 3.84
    ("The gateway counts the tokens after each answer.", 3.9, 7.0),   # first count (a1) at 3.96
    ("The call after the budget gets HTTP 429.", 7.4, 11.2),
    ("team-a keeps getting answers.", 11.6, RESET_A),
]
STATIC_CAPTION = "The call after the budget gets HTTP 429, while team-a keeps getting answers."


def pct(t):
    s = f"{max(0.0, min(LOOP, t)) / LOOP * 100:.3f}".rstrip("0").rstrip(".")
    return (s or "0") + "%"


def dist(p, q):
    return math.hypot(q[0] - p[0], q[1] - p[1])


def team_start(team):
    x = TEAMS[team][0]
    return (x + CARD_W / 2, TEAM_Y + TEAM_H + 4)


def plan(call):
    """Way points with times for one call; returns frames and the event times."""
    cid, team, s, kind, target = call
    start = team_start(team)
    if kind == "refused":
        down = [start, ENTRY, (LANE_X, BUDGET_Y)]
        hold = HOLD_REFUSED
    else:
        # chat calls ride the drawn chat line to its end, then into the Gemma box
        down = [start, ENTRY, EXIT, CHAT_IN, target] if kind == "chat" else [start, ENTRY, EXIT, target]
        hold = HOLD_MODEL
    frames = [(0.0, start, 0.0), (s, start, 0.0), (s + FADE, start, 1.0)]
    t = s + FADE
    ev = {"start": s}
    for p, q in zip(down, down[1:]):
        if q == ENTRY:
            ev["entry"] = t + dist(p, q) / SPEED
        if p == ENTRY:
            ev["key"] = ev["entry"] + (KEY_Y - GW_Y) / SPEED
        t += dist(p, q) / SPEED
        frames.append((t, q, 1.0))
    ev["arrive"] = t
    t += hold
    frames.append((t, down[-1], 1.0))
    ev["leave"] = t
    back = list(reversed(down))
    for p, q in zip(back, back[1:]):
        if q == ENTRY and kind == "chat":   # the answer passes the budget check: tokens counted
            ev["count"] = t + (EXIT[1] - BUDGET_Y) / SPEED
        t += dist(p, q) / SPEED
        frames.append((t, q, 1.0))
    ev["return"] = t
    frames.append((t + FADE, start, 0.0))
    frames.append((LOOP, start, 0.0))
    return frames, ev


EVENTS = {c[0]: plan(c)[1] for c in CALLS}


def window(intervals, ramp=0.2, peak=1.0):
    """Opacity frames that are `peak` inside each interval and 0 outside."""
    fr = [(0.0, 0.0)]
    for a, b in sorted(intervals):
        fr += [(max(0.0, a - ramp), 0.0), (a, peak), (b, peak), (min(LOOP, b + ramp), 0.0)]
    fr.append((LOOP, 0.0))
    return fr


def merge(intervals, gap=0.0):
    out = []
    for a, b in sorted(intervals):
        if out and a <= out[-1][1] + gap:
            out[-1] = (out[-1][0], max(out[-1][1], b))
        else:
            out.append((a, b))
    return out


def build(extra_css=""):
    out = []
    add = out.append
    css = []
    kfs = []

    def text(x, y, s, size=14, weight=400, fill=None, anchor="start", family=FONT, cls=None, eid=None,
             tail=None):
        """tail = (string, size, weight, fill, gap): a second run in the same line, after the first."""
        c = (f' id="{eid}"' if eid else "") + (f' class="{cls}"' if cls else "")
        t2 = ""
        if tail:
            s2, z2, w2, f2, gap = tail
            t2 = (f'<tspan dx="{gap}" font-size="{z2}" font-weight="{w2}" fill="{f2}">'
                  f'{html.escape(s2)}</tspan>')
        add(f'<text{c} x="{x:g}" y="{y:g}" font-family="{family}" font-size="{size}" font-weight="{weight}" '
            f'fill="{fill or T.muted}" text-anchor="{anchor}">{html.escape(s)}{t2}</text>')

    def anim(eid, frames):
        """Opacity animation for the element with this id."""
        body = "".join(f"{pct(t)}{{opacity:{o:g}}}" for t, o in frames)
        kfs.append(f"@keyframes k{eid}{{{body}}}")
        css.append(f"#{eid}{{animation-name:k{eid}}}")

    # ---------- frame ----------
    add(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
        f'role="img" aria-label="Two teams call agentgateway with their own API key and token budget; '
        f'team-b gets HTTP 429 after its budget, team-a keeps getting answers.">')
    style_at = len(out)
    add("")  # placeholder for <style>
    add("<defs>")
    for team in "ab":
        x = TEAMS[team][0]
        add(f'<clipPath id="clip{team}"><rect x="{x + BAR_DX}" y="{TEAM_Y + BAR_DY}" width="{BAR_W}" '
            f'height="{BAR_H}" rx="{BAR_H / 2}"/></clipPath>')
    add("</defs>")
    add(f'<rect width="{W}" height="{H}" fill="{T.bg}"/>')
    text(40, 46, "Two models on one GPU behind one gateway", 24, 700, T.ink)
    for i, (cap, a, b) in enumerate(CAPTIONS):
        text(40, 78, cap, 16, 400, T.ink, cls=f"cap c{i}")
    text(40, 78, STATIC_CAPTION, 16, 400, T.ink, cls="rm")

    # ---------- tracks (behind everything that moves) ----------
    tr = f'stroke="{T.line}" stroke-width="2" fill="none"'
    for team in "ab":
        sx, sy = team_start(team)
        add(f'<line x1="{sx:g}" y1="{sy - 4:g}" x2="{ENTRY[0]}" y2="{ENTRY[1]}" {tr}/>')

    # ---------- team cards ----------
    for team in "ab":
        x, name, col, budget = TEAMS[team]
        y = TEAM_Y
        add(f'<rect x="{x}" y="{y}" width="{CARD_W}" height="{TEAM_H}" rx="12" fill="{T.box}" stroke="{T.line}"/>')
        add(f'<rect x="{x}" y="{y}" width="{CARD_W}" height="4" rx="2" fill="{col.mark}"/>')
        text(x + 18, y + 31, name, 18, 700, T.ink)
        # API key pill
        px = x + CARD_W - 18 - 76
        add(f'<rect x="{px}" y="{y + 14}" width="76" height="26" rx="13" fill="none" stroke="{col.mark}" stroke-width="1.4"/>')
        text(px + 38, y + 32, "API key", 13.5, 400, T.ink, "middle")
        # bar track, budget mark
        bx, by = x + BAR_DX, y + BAR_DY
        add(f'<rect x="{bx}" y="{by}" width="{BAR_W}" height="{BAR_H}" rx="{BAR_H / 2}" fill="{T.bg}"/>')
        add(f'<g clip-path="url(#clip{team})">')
        if team == "b":
            seg_w = B_TOKENS / 4 / B_LIMIT * LIMIT_AT * BAR_W
            ids = ["b1", "b2", "b3", "b4"]
        else:
            seg_w = A_SEG * BAR_W
            ids = ["a1", "a3", "a4"]
        for i, cid in enumerate(ids):
            sx = bx + i * seg_w
            add(f'<rect id="g{cid}" class="seg" x="{sx:.1f}" y="{by}" width="{seg_w - 1.5:.1f}" '
                f'height="{BAR_H}" fill="{col.mark}"/>')
            r = EVENTS[cid]["return"]
            fr = [(0, 0, 1), (r, 0, 1), (r + 0.5, 1, 1), (RESET_A, 1, 1), (RESET_B, 1, 0), (LOOP, 0, 0)]
            body = "".join(f"{pct(t)}{{transform:scaleX({s:g});opacity:{o:g}}}" for t, s, o in fr)
            kfs.append(f"@keyframes kg{cid}{{{body}}}")
            css.append(f"#g{cid}{{animation-name:kg{cid}}}")
        add("</g>")
        mx = bx + LIMIT_AT * BAR_W
        add(f'<line x1="{mx:g}" y1="{by - 5}" x2="{mx:g}" y2="{by + BAR_H + 5}" stroke="{T.ink}" stroke-width="2"/>')
        text(x + 18, y + 82, f"token budget {budget:,} per minute", 14, 400, T.muted)

    # team-b: used 6,087 tokens; 429 badge
    xb = TEAMS["b"][0]
    text(xb + 18, TEAM_Y + 101, "used 6,087 tokens in 38 seconds", 14, 700, TB.text, cls="end", eid="used")
    anim("used", window([(EVENTS["b4"]["return"] + 0.5, RESET_A)], 0.4))
    bx429 = xb + 100
    add(f'<g id="badge" class="end"><rect x="{bx429}" y="{TEAM_Y + 14}" width="182" height="26" rx="13" '
        f'fill="{TB.mark}" fill-opacity="0.2" stroke="{TB.mark}" stroke-width="1.4"/>')
    text(bx429 + 14, TEAM_Y + 32, "429", 14, 700, T.ink)
    text(bx429 + 48, TEAM_Y + 32, "rate limit exceeded", 13.5, 400, TB.text)
    add("</g>")
    anim("badge", window([(EVENTS["b5"]["return"], RESET_A)], 0.3))

    # ---------- gateway ----------
    add(f'<rect x="40" y="{GW_Y}" width="820" height="{GW_H}" rx="14" fill="{T.band}" stroke="{T.border}"/>')
    text(56, GW_Y + 26, "agentgateway, one entry point", 15, 700, GW.text)
    text(844, GW_Y + 26, "https://ai.vcf.internal", 14, 400, T.ink, "end", MONO)
    add(f'<rect x="{LANE_X - 25}" y="{GW_Y + 4}" width="50" height="{GW_H - 8}" rx="10" fill="{T.bg}" '
        f'stroke="{GW.mark}" stroke-width="1.4"/>')   # solid: dashed means "test" in this post
    add(f'<line x1="{LANE_X}" y1="{GW_Y - 2}" x2="{LANE_X}" y2="{GW_Y + GW_H + 2}" {tr}/>')

    def chip(box, title, lines, mono=False, cid=None):
        x, y, w, h = box
        add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{T.box}" stroke="{T.line}"/>')
        add(f'<rect x="{x}" y="{y}" width="4" height="{h}" rx="2" fill="{GW.mark}"/>')
        text(x + 16, y + 21, title, 15, 700, T.ink)
        ly = y + 40 if not mono else y + 50
        for ln in lines:
            text(x + 16, ly, ln, 13.5 if mono else 14, 400, T.ink if mono else T.muted, family=MONO if mono else FONT)
            ly += 26 if mono else 19

    chip(KEY_CHIP, "API key", ["a wrong key gets 401"])
    chip(BUDGET_CHIP, "Token budget", ["counts the tokens after each answer"])
    chip(ROUTE_CHIP, "Routes", ["/v1/chat/completions → Gemma", "/v1/audio → Whisper"], mono=True)
    for yy in (KEY_Y, BUDGET_Y):
        add(f'<line x1="{KEY_CHIP[0] + KEY_CHIP[2]}" y1="{yy}" x2="{LANE_X - 25}" y2="{yy}" {tr}/>')
    add(f'<line x1="{LANE_X + 25}" y1="{ROUTE_CHIP[1] + 54}" x2="{ROUTE_CHIP[0]}" y2="{ROUTE_CHIP[1] + 54}" {tr}/>')

    # key check flashes (one per call going down); the budget chip flashes when a chat answer
    # passes it (tokens counted) and shows "429" in team-b's colour while the refused call waits
    x, y, w, h = KEY_CHIP
    add(f'<rect id="fkey" class="fl" x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{GW.mark}" '
        f'fill-opacity="0.14" stroke="{GW.mark}" stroke-width="2"/>')
    keys = merge([(EVENTS[c[0]]["key"] - 0.05, EVENTS[c[0]]["key"] + 0.35) for c in CALLS], 0.2)
    anim("fkey", window(keys, 0.15))
    x, y, w, h = BUDGET_CHIP
    add(f'<rect id="fcnt" class="fl" x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{GW.mark}" '
        f'fill-opacity="0.14" stroke="{GW.mark}" stroke-width="2"/>')
    cnt = merge([(e["count"] - 0.05, e["count"] + 0.35) for e in EVENTS.values() if "count" in e], 0.2)
    anim("fcnt", window(cnt, 0.15))
    add(f'<g id="fbud" class="end"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{TB.mark}" '
        f'fill-opacity="0.14" stroke="{TB.mark}" stroke-width="2"/>')
    text(x + w - 14, y + 31, "429", 16, 700, TB.text, "end")
    add("</g>")
    anim("fbud", window([(EVENTS["b5"]["arrive"], EVENTS["b5"]["leave"])], 0.2))

    # ---------- routes to the card ----------
    add(f'<line x1="{EXIT[0]}" y1="{EXIT[1]}" x2="{CHAT_IN[0]}" y2="{CHAT_IN[1]}" {tr}/>')
    add(f'<line x1="{EXIT[0]}" y1="{EXIT[1]}" x2="{EXIT[0] + (618 - EXIT[0]) * (SEG_Y - EXIT[1]) / (DOT_Y - EXIT[1]):.1f}" '
        f'y2="{SEG_Y}" {tr}/>')
    text(396, 454, "chat", 14, 400, T.muted, "end")
    text(532, 454, "audio", 14, 400, T.muted)

    # ---------- GPU card ----------
    add(f'<rect x="40" y="{GPU_Y}" width="820" height="{GPU_H}" rx="12" fill="{T.box}" stroke="{GPU.mark}" stroke-width="2"/>')
    parts = ((0.50, "Gemma 4 12B", "50 %", "chat on llama.cpp", True, "gem"),
             (0.25, "Whisper", "25 %", "large-v3 turbo", True, "whi"),
             (0.25, "free", "25 %", "no workload", False, None))
    sx = SEG_X
    for frac, name, share, sub, solid, pid in parts:
        w = SEG_W * frac
        dash = "" if solid else ' stroke-dasharray="6 5"'
        fill = f'fill="{GPU.mark}" fill-opacity="0.22"' if solid else 'fill="none"'
        add(f'<rect x="{sx + 2:g}" y="{SEG_Y}" width="{w - 4:g}" height="{SEG_H}" rx="10" {fill} '
            f'stroke="{GPU.mark}" stroke-width="1.4"{dash}/>')
        if pid:
            add(f'<rect id="p{pid}" class="fl" x="{sx + 2:g}" y="{SEG_Y}" width="{w - 4:g}" height="{SEG_H}" rx="10" '
                f'fill="{GPU.mark}" fill-opacity="0.55"/>')
        text(sx + 18, SEG_Y + 30, name, 16, 700, T.ink, tail=(share, 16, 700, GPU.text, 10))
        text(sx + 18, SEG_Y + 54, sub, 14, 400, T.muted)
        sx += w
    gem = merge([(EVENTS[c[0]]["arrive"], EVENTS[c[0]]["leave"]) for c in CALLS if c[3] == "chat"], 0.1)
    whi = [(EVENTS[c[0]]["arrive"], EVENTS[c[0]]["leave"]) for c in CALLS if c[3] == "audio"]
    for pid, iv in (("gem", gem), ("whi", whi)):
        anim(f"p{pid}", window(iv, 0.2))
    text(56, GPU_Y + GPU_H - 18, "One RTX A5000 in passthrough", 15, 700, T.ink,
         tail=("Run:ai's scheduler, the KAI Scheduler, places both by GPU fraction", 14, 400, GPU.text, 14))

    # ---------- the call dots (on top) ----------
    for call in CALLS:
        cid, team = call[0], call[1]
        col = TEAMS[team][2]
        frames, _ = plan(call)
        add(f'<circle id="d{cid}" class="d" cx="0" cy="0" r="7" fill="{col.mark}" stroke="{T.bg}" stroke-width="2"/>')
        body = "".join(f"{pct(t)}{{transform:translate({p[0]:.1f}px,{p[1]:.1f}px);opacity:{o:g}}}"
                       for t, p, o in frames)
        kfs.append(f"@keyframes kd{cid}{{{body}}}")
        css.append(f"#d{cid}{{animation-name:kd{cid}}}")

    # captions
    for i, (cap, a, b) in enumerate(CAPTIONS):
        if a == 0.0:
            fr = [(0, 1), (b, 1), (b + 0.3, 0), (RESET_B, 0), (LOOP, 1)]
        else:  # fade in after the previous caption has faded out, no overlap
            fr = [(0, 0), (a, 0), (a + 0.3, 1), (b, 1), (b + 0.3, 0), (LOOP, 0)]
        kfs.append(f"@keyframes kc{i}{{{''.join(f'{pct(t)}{{opacity:{o:g}}}' for t, o in fr)}}}")
        css.append(f".c{i}{{animation-name:kc{i}}}")

    text(40, H - 18, "raimes.ai  ·  my lab, 11 December 2026  ·  times not to scale", 13, 400, T.dim)
    add("</svg>")

    style = ("<style>"
             f".d,.seg,.fl,.end,.cap{{animation-duration:{LOOP:g}s;animation-iteration-count:infinite;"
             "animation-timing-function:linear;animation-fill-mode:both}"
             ".d,.fl,.end{opacity:0}"
             ".seg{transform-box:fill-box;transform-origin:0 50%;transform:scaleX(0)}"
             ".rm{opacity:0}"
             + "".join(css) + "".join(kfs) +
             "@media (prefers-reduced-motion: reduce){"
             ".d,.fl,.cap{animation:none!important;opacity:0}"
             ".seg{animation:none!important;transform:none;opacity:1}"
             ".end,.rm{animation:none!important;opacity:1}}"
             + extra_css + "</style>")
    out[style_at] = style
    return "\n".join(out)


def render_png(svg_path, png, width):
    h = round(H * width / W)
    page = svg_path
    if width != W:   # the wrapper page goes next to the PNG, never into the image folder
        page = os.path.splitext(png)[0] + ".html"
        with open(page, "w") as f:
            f.write(f'<html><body style="margin:0;background:{T.bg}"><img src="file://{os.path.abspath(svg_path)}" '
                    f'width="{width}" height="{h}" style="display:block"></body></html>')
    subprocess.run([CHROME, "--headless=new", "--hide-scrollbars", f"--window-size={width},{h}",
                    f"--screenshot={png}", "file://" + os.path.abspath(page)], check=True, capture_output=True)


def main():
    args = sys.argv[1:]

    def opt(name, default=None):
        return args[args.index(name) + 1] if name in args else default

    extra = ""
    if "--freeze" in args:
        s = float(opt("--freeze"))
        extra = f"*{{animation-play-state:paused!important;animation-delay:-{s:g}s!important}}"
    svg = build(extra)
    if "--static" in args:
        svg = svg.replace("@media (prefers-reduced-motion: reduce)", "@media all")
    if "--timeline" in args:
        for c in CALLS:
            ev = EVENTS[c[0]]
            print(c[0], c[3], " ".join(f"{k}={v:.2f}" for k, v in ev.items()))
    if extra or "--static" in args:
        out = opt("--out")
        if not out:
            sys.exit("--freeze and --static need --out PATH (a copy, not the post file)")
    else:
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        out = os.path.join(root, "static", "images", SLUG, NAME)
    with open(out, "w") as f:
        f.write(svg)
    print(out, len(svg.encode()), "bytes")
    if "--png" in args:
        render_png(out, opt("--png"), int(opt("--width", W)))


if __name__ == "__main__":
    main()
