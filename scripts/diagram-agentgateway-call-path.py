#!/usr/bin/env python3
"""The path of one chat call through agentgateway: every station a call meets in the policy lab,
with the status code and log reason of each exit. Style of diagram-runai-maas.py, palette B.

Usage: scripts/diagram-agentgateway-call-path.py [--dark-png PATH]
Writes into static/images/what-agentgateway-checks-before-a-model-sees-a-prompt/:
  call-path.svg                                   dark, with footer, for the post
  call-path-light.svg, call-path-light@2x.png     light, no footer, LinkedIn candidate
--dark-png PATH also renders the dark SVG as a 2x PNG to PATH (preview only).

Facts (end state, no load values) from homelab/vcf-lab/gateway-policy-plan.md (blocks 1 to 3c),
the raw data in homelab/vcf-lab/gateway-policy-runs/2026-12-12/, the manifests in
agentic-ops/platform/policy-lab/ and agentic-ops/demo/manifests/route-context.yaml.
Phase names and order follow the agentgateway 1.3.x page "Policy processing order".
"""
import html
import os
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from raimes_palette import theme  # noqa: E402

SLUG = "what-agentgateway-checks-before-a-model-sees-a-prompt"
W = 1200
H_BODY = 1256
FOOT = 34
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
FONT = "Helvetica, Arial, sans-serif"
MONO = "Menlo, Consolas, monospace"

# columns: phase labels | station cards | exits
LX = 40          # phase label x
BX = 244         # bracket line x
CX, CW = 262, 560  # station cards
EX, EW = 872, 288  # exit pills


def build(mode, footer):
    T = theme(mode)
    blue, orange, purple = T.cat("blue"), T.cat("orange"), T.cat("aubergine")
    H = H_BODY + (FOOT if footer else 0)
    out = []
    add = out.append

    def text(x, y, s, size=13, weight=400, fill=None, anchor="start", family=FONT, opacity=None):
        op = f' fill-opacity="{opacity}"' if opacity else ""
        add(f'<text x="{x}" y="{y}" font-family="{family}" font-size="{size}" font-weight="{weight}" '
            f'fill="{fill or T.muted}"{op} text-anchor="{anchor}">{html.escape(s)}</text>')

    def lines_at(x, y, lines, light=False):
        for line in lines:
            mono = line.startswith("`")
            s = line.strip("`")
            if mono:
                text(x, y, s, 12.5, 400, T.muted if light else T.ink, family=MONO)
            else:
                text(x, y, s, 13, 400, T.muted if (light or mode == "dark") else T.ink)
            y += 19

    def card(y, h, title, lines, accent, optional=False, tag=None):
        if optional:
            add(f'<rect x="{CX}" y="{y}" width="{CW}" height="{h}" rx="10" fill="none" stroke="{T.line}" '
                f'stroke-width="1.4" stroke-dasharray="6 5"/>')
            add(f'<rect x="{CX}" y="{y}" width="{CW}" height="4" rx="2" fill="{accent.mark}" fill-opacity="0.4"/>')
            text(CX + 16, y + 27, title, 15, 700, T.muted)
        else:
            add(f'<rect x="{CX}" y="{y}" width="{CW}" height="{h}" rx="10" fill="{T.box}" stroke="{T.line}"/>')
            add(f'<rect x="{CX}" y="{y}" width="{CW}" height="4" rx="2" fill="{accent.mark}"/>')
            text(CX + 16, y + 27, title, 15, 700, T.ink)
        if tag:
            text(CX + CW - 16, y + 27, tag, 12, 700, T.muted if optional else accent.text, "end")
        lines_at(CX + 16, y + 48, lines, light=optional)

    def down(y1, y2, label=None):
        x = CX + CW / 2
        add(f'<line x1="{x}" y1="{y1}" x2="{x}" y2="{y2 - 1}" stroke="{T.muted}" stroke-width="1.6" '
            f'marker-end="url(#am)"/>')
        if label:
            text(x + 12, (y1 + y2) / 2 + 4, label, 12, 400, T.muted)

    def phase(y1, y2, title, sub=None, light=False):
        add(f'<line x1="{BX}" y1="{y1 + 4}" x2="{BX}" y2="{y2 - 4}" stroke="{T.line}" stroke-width="2"/>')
        ty = (y1 + y2) / 2 + (-2 if sub else 4)
        text(BX - 14, ty, title, 12, 700, T.muted, "end")
        if sub:
            text(BX - 14, ty + 17, sub, 12, 400, T.muted, "end")

    def exit_(cy, code, reason, why, y=None):
        """Refusal pill to the right of a card; cy is the y of the connector."""
        ph = 46
        py = (cy - ph / 2) if y is None else y
        add(f'<line x1="{CX + CW}" y1="{cy}" x2="{EX - 2}" y2="{py + ph / 2}" stroke="{orange.mark}" '
            f'stroke-width="1.6" stroke-dasharray="5 4" marker-end="url(#ao)"/>')
        add(f'<rect x="{EX}" y="{py}" width="{EW}" height="{ph}" rx="10" fill="{orange.mark}" '
            f'fill-opacity="{0.10 if mode == "light" else 0.14}" stroke="{orange.mark}" stroke-width="1.4"/>')
        text(EX + 16, py + 30, code, 20, 700, T.ink)
        text(EX + 66, py + 20, reason, 13, 700, orange.text)
        text(EX + 66, py + 37, why, 12, 400, T.ink if mode == "light" else T.muted)

    add(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">')
    add("<defs>")
    for mid, col in (("am", T.muted), ("ao", orange.mark)):
        add(f'<marker id="{mid}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
            f'orient="auto-start-reverse"><path d="M1 1L9 5L1 9" fill="none" stroke="{col}" stroke-width="1.8"/></marker>')
    add("</defs>")
    add(f'<rect width="{W}" height="{H}" fill="{T.bg}"/>')

    text(40, 50, "The path of one chat call through agentgateway", 26, 700, T.ink)
    text(40, 78, "Each check can end the call with its own status code and log reason. "
                 "Order as in the agentgateway 1.3.x docs; my lab runs 1.3.1.", 14, 400, T.muted)

    # column heads
    text(BX - 14, 124, "PHASE", 11, 700, T.muted, "end")
    text(CX, 124, "STATION", 11, 700, T.muted)
    text(EX, 124, "EXIT: STATUS AND LOG REASON", 11, 700, T.muted)

    G = 26  # gap between cards, holds the arrow
    y = 138

    # 1 caller
    h = 82
    card(y, h, "Caller", ["`Authorization: Bearer <API key of the team>",
                          "`x-policy-lab: 1   (only this header picks the trial route)"],
         T.cat("green"))
    phase(y, y + h, "CALLER")
    y1 = y + h
    y = y1 + G
    down(y1, y)

    # 2 PreRouting, optional
    h = 82
    card(y, h, "PreRouting policy", ["reads the body and sets the routing headers",
                                     "x-route-model and x-route-zone; used only for the routing tests"],
         blue, optional=True, tag="optional")
    phase(y, y + h, "PREROUTING", light=True)
    y1 = y + h
    y = y1 + G
    down(y1, y)

    # 3 route match
    h = 82
    card(y, h, "Route match", ["trial route lab-chat for marked calls,",
                               "live route for every other chat call"], blue)
    phase(y, y + h, "ROUTE", "selection")
    y1 = y + h
    y = y1 + G
    down(y1, y)

    # 4 API key, 5 policy service, 6 route rule: PostRouting
    post_top = y
    h = 82
    card(y, h, "API key check", ["one key per team, gives apiKey.team;",
                                 "runs in the default phase, so after routing"], blue)
    exit_(y + h / 2, "401", "APIKeyAuth", "no valid key")
    y1 = y + h
    y = y1 + G
    down(y1, y)

    h = 108
    card(y, h, "Outside policy service (extAuth)", ["gets team, model and prompt, never the key;",
                                                    "its rules change without a gateway change",
                                                    "`failureMode: FailClosed"], blue)
    exit_(y + 27, "403", "DirectResponse", "the service says no", y=y + 4)
    exit_(y + 81, "403", "ExtAuth", "the service is down", y=y + 58)
    y1 = y + h
    y = y1 + G
    down(y1, y)

    h = 82
    card(y, h, "Route rule (authorization)",["`apiKey.team  and  json(request.body).model",
                                                   "a second rule refuses streams on this route"], blue)
    exit_(y + h / 2, "403", "Authorization", "model not allowed, or a stream")
    phase(post_top, y + h, "POSTROUTING", "default phase")
    y1 = y + h
    y = y1 + G
    down(y1, y)

    # 7 prompt guard
    h = 82
    card(y, h, "Prompt guard (backend ai policy)", ["card number or marker word: blocked;",
                                                    "email address: masked before the model"], blue)
    exit_(y + h / 2, "422", "DirectResponse", "card number or marker word")
    phase(y, y + h, "BACKEND")
    y1 = y + h
    y = y1 + G
    down(y1, y, "request")

    # 8 model server
    h = 96
    msy = y
    add(f'<rect x="{CX}" y="{y}" width="{CW}" height="{h}" rx="10" fill="{T.box}" stroke="{purple.mark}" stroke-width="1.6"/>')
    add(f'<rect x="{CX}" y="{y}" width="{CW}" height="4" rx="2" fill="{purple.mark}"/>')
    text(CX + 16, y + 27, "Model server", 15, 700, T.ink)
    text(CX + CW - 16, y + 27, "chosen by the model name or the content", 12, 700, purple.text, "end")
    for i, name in enumerate(("vLLM", "llama.cpp")):
        bx = CX + 16 + i * 268
        add(f'<rect x="{bx}" y="{y + 42}" width="256" height="38" rx="19" fill="{purple.mark}" '
            f'fill-opacity="0.18" stroke="{purple.mark}" stroke-width="1.4"/>')
        text(bx + 128, y + 66, name, 14, 700, T.ink, "middle")
    phase(y, y + h, "MODEL")
    y1 = y + h
    y = y1 + G
    down(y1, y, "answer")

    # 9 answer mask
    h = 64
    card(y, h, "Answer mask", ["email address and card number masked on the way back"], blue)
    phase(y, y + h, "BACKEND", "way back")
    y1 = y + h
    y = y1 + G
    down(y1, y)

    # 10 log line
    h = 82
    card(y, h, "Access log", ["one line per call: team, request id and reason",
                              '`reason=Authorization team="team-b" request_id="…"'], blue)
    phase(y, y + h, "LOG")

    # note
    ny = msy + 18
    add(f'<rect x="{EX}" y="{ny}" width="{EW}" height="60" rx="10" fill="none" stroke="{T.line}" stroke-width="1.4"/>')
    text(EX + 16, ny + 26, "Refused calls: 0 tokens", 14, 700, T.ink)
    text(EX + 16, ny + 45, "no token fields in their log line", 12, 400, T.muted)

    if footer:
        text(40, H - 18, "raimes.ai  ·  policy lab of 12 and 13 December 2026  ·  trial route, single calls, "
                         "one key per team", 12, 400, T.dim)
    add("</svg>")
    return "\n".join(out), H


def render_png(svg, h, png):
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False) as f:
        f.write(f'<html><body style="margin:0">{svg}</body></html>')
    subprocess.run([CHROME, "--headless=new", "--hide-scrollbars", "--force-device-scale-factor=2",
                    f"--window-size={W},{h}", f"--screenshot={png}", "file://" + f.name],
                   check=True, capture_output=True)
    os.unlink(f.name)


def main():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    dest = os.path.join(root, "static", "images", SLUG)
    os.makedirs(dest, exist_ok=True)
    args = sys.argv[1:]
    dark_png = args[args.index("--dark-png") + 1] if "--dark-png" in args else None

    svg, h = build("dark", footer=True)
    path = os.path.join(dest, "call-path.svg")
    open(path, "w").write(svg)
    print(path)
    if dark_png:
        render_png(svg, h, dark_png)
        print(dark_png)

    svg, h = build("light", footer=False)
    path = os.path.join(dest, "call-path-light.svg")
    open(path, "w").write(svg)
    png = os.path.join(dest, "call-path-light@2x.png")
    render_png(svg, h, png)
    print(path, png)


if __name__ == "__main__":
    main()
