"""AgentMinder, simple diagram for the blog (English, light, raimes.ai palette). Usage: diagram-agentminder-101.py <temporary Chrome profile folder>. Writes SVG and PNG into the image folder of the post."""
import os, subprocess, sys
from html import escape
sys.path.insert(0, "/Users/raiko/claude-projects/raimes.ai/scripts")
from raimes_palette import theme
T = theme("light"); B, O = T.cat("blue"), T.cat("orange"); H = "/Users/raiko/claude-projects/raimes.ai/static/images/agentminder-on-vks-a-first-agent-with-read-access"
W, HT, BW, BH, LX, RX = 1200, 750, 500, 92, 50, 650
s = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d" font-family="-apple-system, Helvetica, Arial, sans-serif">' % (W, HT, W, HT),
     '<title>AgentMinder: what you set up once and what happens when the agent works</title>',
     '<defs><marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto"><path d="M0 0L10 5L0 10z" fill="%s"/></marker></defs>' % T.muted,
     '<rect width="100%%" height="100%%" fill="%s"/>' % T.bg]
def text(x, y, t, size, color, weight=400, anchor="start"):
    s.append('<text x="%d" y="%d" font-size="%d" fill="%s" font-weight="%d" text-anchor="%s">%s</text>' % (x, y, size, color, weight, anchor, escape(t)))
def box(x, y, title, sub, c, n=None):
    s.append('<rect x="%d" y="%d" width="%d" height="%d" rx="8" fill="%s" stroke="%s" stroke-width="1.5"/><rect x="%d" y="%d" width="6" height="%d" fill="%s"/>' % (x, y, BW, BH, T.box, T.line, x, y, BH, c.mark))
    tx = x + 30
    if n:
        s.append('<circle cx="%d" cy="%d" r="19" fill="%s"/>' % (x + 44, y + BH // 2, c.mark)); text(x + 44, y + BH // 2 + 7, str(n), 20, T.badge_text, 700, "middle"); tx = x + 82
    name, _, note = title.partition(" (")
    text(tx, y + 39, name, 23, T.ink, 600)
    if note: s[-1] = s[-1].replace("</text>", '<tspan font-size="19" font-weight="400" fill="%s"> (%s</tspan></text>' % (T.muted, escape(note)))
    text(tx, y + 69, sub, 19, T.muted)
def arrow(x1, y1, x2, y2): s.append('<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="%s" stroke-width="2" marker-end="url(#a)"/>' % (x1, y1, x2, y2, T.muted))
text(LX, 58, "Set up once", 28, B.text, 700); text(RX, 58, "When the agent works", 28, O.text, 700)
Y = [90 + i * 134 for i in range(5)]
for y, t, u in ((Y[0], "Intents", "vcf_read, vcf_logs, vcf_write"), (Y[1], "AI Agent (identity)", "platform-observer: who is asking?"),
                (Y[2], "Policy (on the resource server)", "platform-observer gets vcf_read"), (Y[3], "Tool bindings (on the resource server)", "which tool needs which intent?")): box(LX, y, t, u, B)
for i, (y, t, u) in enumerate(((Y[1], "The agent signs in", "with client ID and secret"), (Y[2], "AgentMinder issues a token", "it contains only vcf_read"),
                               (Y[3], "The gateway checks each call", "token, policy and tool binding"), (Y[4], "The MCP server runs the tool", "only if the call is allowed")), 1): box(RX, y, t, u, O, i)
for i in (1, 2, 3): arrow(LX + BW, Y[i] + BH // 2, RX - 4, Y[i] + BH // 2); arrow(RX + BW // 2, Y[i] + BH, RX + BW // 2, Y[i + 1] - 4)
arrow(LX + BW, Y[2] + 72, RX - 4, Y[3] + 22)
s.append("</svg>"); open(H + "/how-the-parts-fit.svg", "w").write("\n".join(s))
open(H + "/.p.html", "w").write('<style>body{margin:0}svg{display:block}</style>' + "\n".join(s))
subprocess.run(["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "--headless=new", "--disable-gpu", "--force-device-scale-factor=2", "--window-size=%d,%d" % (W, HT), "--user-data-dir=" + sys.argv[1],
                "--screenshot=" + H + "/how-the-parts-fit@2x.png", "file://" + H + "/.p.html"], check=True, capture_output=True, timeout=60)
os.remove(H + "/.p.html")
