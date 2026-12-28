#!/usr/bin/env python3
"""Draws the animated SVGs in ../assets. Needs: pip install fonttools

Everything runs on one 16 second loop split into four modes (web, mobile, AI agents,
automation), so the hero, the route and the skills panel stay in step.
Edit the content blocks below, then run: python3 make.py
"""
import math, re
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen

HERE = Path(__file__).parent
OUT = HERE.parent / "assets"

# ------------------------------------------------------------------ content
NAME = "Shubham Temak"
ROLE = "Full-stack engineer in Pune, India"
MODES = [  # label, headline, tools, course, fixes near that course (degrees off, distance, name)
    ("WEB", "Web platforms with payments, roles and live data", "Next.js  React  tRPC  PostgreSQL", 40,
     [(-20, .44, "STRIPE"), (21, .52, "TRPC"), (-20, .82, "CONVEX")]),
    ("MOBILE", "React Native apps with calls, camera and push", "React Native  Expo  LiveKit", 130,
     [(-20, .46, "EXPO"), (21, .50, "PUSH"), (-22, .80, "LIVEKIT")]),
    ("AI AGENTS", "Tools that let AI agents do real work, safely", "MCP  OpenAI  Gemini  tool calling", 220,
     [(-20, .44, "TOOLS"), (21, .52, "OAUTH"), (-20, .82, "GEMINI")]),
    ("AUTOMATION", "Spreadsheet work turned into software that runs itself", "Cron  webhooks  queues  n8n", 310,
     [(-20, .46, "CRON"), (21, .50, "QUEUE"), (-22, .80, "SHEETS")]),
]
ROUTE = [
    ("2018", "AVIONICS", "Aircraft maintenance engineering, Pune"),
    ("2022", "FREELANCE", "Web apps and automations for clients"),
    ("2024", "FOTOVILLA", "Order automation for an e-commerce store"),
    ("FEB 2025", "KUMPANIO", "Companion-booking app with 8,200+ users"),
    ("DEC 2025", "ENTRY USA", "Lease platform, billing and AI agent tools"),
]
W_, M_, A_, O_ = 0, 1, 2, 3  # which modes light the chip
SKILLS = [
    ("LANGUAGES", [("TypeScript", "typescript", (W_, M_, A_, O_)), ("JavaScript", "javascript", (W_, M_, O_)),
                   ("SQL", None, (W_, O_)), ("Python", "python", (A_, O_))]),
    ("FRONTEND", [("Next.js", "nextdotjs", (W_,)), ("React", "react", (W_, M_)), ("Tailwind CSS", "tailwindcss", (W_, M_)),
                  ("shadcn/ui", "shadcnui", (W_,)), ("TanStack Query", "reactquery", (W_, M_)), ("Electron", "electron", (W_,))]),
    ("MOBILE", [("React Native", "react", (M_,)), ("Expo", "expo", (M_,)), ("LiveKit", "livekit", (M_,)),
                ("Push notifications", None, (M_,))]),
    ("BACKEND", [("Node.js", "nodedotjs", (W_, M_, A_, O_)), ("Express", "express", (W_, M_)), ("tRPC", "trpc", (W_, M_)),
                 ("Fastify", "fastify", (W_, O_)), ("Socket.IO", "socketdotio", (W_, M_)), ("PostgreSQL", "postgresql", (W_, M_)),
                 ("Prisma", "prisma", (W_, M_)), ("Drizzle", "drizzle", (W_,)), ("SQLite", "sqlite", (W_, O_)),
                 ("Convex", "convex", (W_, A_, O_))]),
    ("AI", [("MCP", "modelcontextprotocol", (A_,)), ("OpenAI API", "openai", (A_, O_)), ("Gemini", "googlegemini", (A_,)),
            ("Vercel AI SDK", "vercel", (A_,)), ("Tool calling", None, (A_,)), ("Structured outputs", None, (A_, O_)),
            ("Claude Code", "claude", (A_,)), ("Codex", "openai", (A_,))]),
    ("AUTOMATION", [("n8n", "n8n", (O_, A_)), ("Webhooks", None, (O_,)), ("Cron and queues", None, (O_,)),
                    ("Google Calendar", "googlecalendar", (O_,)), ("Recall.ai", None, (O_, A_)), ("Voiceflow", None, (O_, A_)),
                    ("WordPress", "wordpress", (O_,))]),
    ("PAYMENTS, AUTH", [("Stripe", "stripe", (W_, O_)), ("Cashfree", None, (W_, M_)), ("Better Auth", "betterauth", (W_, A_)),
                        ("WorkOS", None, (W_,)), ("OAuth", None, (W_, A_)), ("AWS S3", "amazons3", (W_, M_)),
                        ("Resend", "resend", (W_, O_)), ("SendGrid", None, (O_,))]),
    ("SHIP AND WATCH", [("Vitest", "vitest", (W_, A_, O_)), ("Playwright", "playwright", (W_,)), ("Docker", "docker", (W_, O_)),
                        ("GitHub Actions", "githubactions", (W_, M_, O_)), ("Vercel", "vercel", (W_,)),
                        ("Turborepo", "turborepo", (W_, M_)), ("Sentry", "sentry", (W_, M_)), ("PostHog", "posthog", (W_, M_))]),
]

# ------------------------------------------------------------------ look
BG, LINE, TEXT, DIM = "#0A0E12", "#27323B", "#EAF0F4", "#93A1AC"
MAGENTA, CYAN, GREEN = "#F26BE8", "#5AD7EA", "#54E08C"
LOOP, STEP, FADE = 16, 25.0, 2.2  # seconds, % of loop per mode, % spent fading

FONTS = {k: TTFont(HERE / "fonts" / f"{n}.ttf") for k, n in
         {"r": "B612-Regular", "b": "B612-Bold", "m": "B612Mono-Regular", "mb": "B612Mono-Bold"}.items()}


class Svg:
    """Text is drawn as outlines, so it looks the same on every device."""

    def __init__(self, w, h, title, desc):
        self.w, self.h, self.title, self.desc = w, h, title, desc
        self.glyphs, self.icons, self.body, self.css = {}, {}, [], []

    def width(self, s, size, f="r"):
        font = FONTS[f]; cmap = font.getBestCmap()
        return sum(font["hmtx"][cmap[ord(c)]][0] for c in s) * size / font["head"].unitsPerEm

    def text(self, x, y, s, size, f="r", fill=None, anchor="start", attrs=""):
        font = FONTS[f]; cmap = font.getBestCmap(); gs = font.getGlyphSet(); k = size / font["head"].unitsPerEm
        if anchor != "start":
            x -= self.width(s, size, f) / (2 if anchor == "middle" else 1)
        adv, uses = 0, []
        for c in s:
            g = cmap[ord(c)]
            if c != " ":
                if (f, g) not in self.glyphs:
                    pen = SVGPathPen(gs, ntos=lambda v: str(round(v))); gs[g].draw(pen)
                    self.glyphs[(f, g)] = (f"{f}{len(self.glyphs)}", pen.getCommands())
                uses.append(f'<use href="#{self.glyphs[(f, g)][0]}"' + (f' x="{adv}"' if adv else "") + "/>")
            adv += font["hmtx"][g][0]
        col = f' fill="{fill}"' if fill else ""
        t = f'<g transform="translate({x:.1f} {y:.1f}) scale({k:.5f} {-k:.5f})"{col}>{"".join(uses)}</g>'
        return f"<g {attrs}>{t}</g>" if attrs else t

    def icon(self, x, y, name, size):
        if name is None:  # no logo: the four-pointed waypoint mark
            c = size / 2
            return f'<path transform="translate({x + c:.1f} {y + c:.1f})" d="{star(size * .42)}"/>'
        if name not in self.icons:
            self.icons[name] = re.search(r'<path d="([^"]+)"', (HERE / "icons" / f"{name}.svg").read_text()).group(1)
        return f'<use href="#i-{name}" transform="translate({x:.1f} {y:.1f}) scale({size / 24:.4f})"/>'

    def add(self, *s): self.body += s

    def save(self, name):
        defs = "".join(f'<path id="{i}" d="{d}"/>' for i, d in self.glyphs.values())
        defs += "".join(f'<path id="i-{n}" d="{d}"/>' for n, d in self.icons.items())
        css = "".join(dict.fromkeys(self.css)) + "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
        out = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" width="{self.w}" height="{self.h}" role="img">'
               f"<title>{self.title}</title><desc>{self.desc}</desc><style>{css}</style><defs>{defs}</defs>"
               f'<rect x=".5" y=".5" width="{self.w - 1}" height="{self.h - 1}" rx="12" fill="{BG}" stroke="{LINE}"/>'
               + "".join(self.body) + "</svg>")
        (OUT / name).write_text(out)
        print(f"{name}: {self.w}x{self.h}, {len(out) // 1024} KB")


def star(r):
    q = r * .28
    return f"M0 {-r:.1f}L{q:.1f} {-q:.1f}L{r:.1f} 0L{q:.1f} {q:.1f}L0 {r:.1f}L{-q:.1f} {q:.1f}L{-r:.1f} 0L{-q:.1f} {-q:.1f}Z"


def on_off(modes, on, off):
    """Keyframe stops for something that is `on` during `modes` and `off` otherwise."""
    st = [(0, on if 0 in modes else off)]
    for m in range(4):
        a, b = m in modes, (m + 1) % 4 in modes
        end = (m + 1) * STEP
        if a != b:
            st += [(end - FADE, on if a else off), (end, on if b else off)]
    st.append((100, on if 0 in modes else off))
    return "".join(f"{p:g}%{{{v}}}" for p, v in dict(st).items())


def phase_css(s):
    for m in range(4):
        s.css.append(f"@keyframes p{m}{{{on_off({m}, 'opacity:1', 'opacity:0')}}}"
                     f".p{m}{{opacity:{int(m == 0)};animation:p{m} {LOOP}s linear infinite}}")


def mode_strip(s, x0, y0, w, h, size):
    """The row at the top: which mode is live right now."""
    phase_css(s); cw = w / 4
    s.add(f'<path d="M{x0} {y0 + h}H{x0 + w}" stroke="{LINE}"/>')
    for m, (label, *_) in enumerate(MODES):
        x, cx, base = x0 + m * cw, x0 + (m + .5) * cw, y0 + h / 2 + size * .36
        if m: s.add(f'<path d="M{x:.1f} {y0 + 10}V{y0 + h - 10}" stroke="{LINE}"/>')
        s.add(s.text(cx, base, label, size, "m", DIM, "middle"))
        bw = s.width(label, size, "m") + size * 1.3
        s.add(f'<g class="p{m}"><rect x="{cx - bw / 2:.1f}" y="{y0 + h / 2 - size:.1f}" width="{bw:.1f}" height="{size * 2:.1f}" fill="{BG}" stroke="{GREEN}" stroke-width="1.5"/>'
              + s.text(cx, base, label, size, "m", GREEN, "middle") + "</g>")


def wrap(s, text, size, maxw, f="r"):
    lines, cur = [], ""
    for w in text.split():
        t = f"{cur} {w}".strip()
        if cur and s.width(t, size, f) > maxw: lines.append(cur); cur = w
        else: cur = t
    return lines + [cur]


# ------------------------------------------------------------------ hero
def hero(mobile=False):
    w, h = (400, 560) if mobile else (840, 400)
    s = Svg(w, h, NAME, f"{ROLE}. " + ". ".join(m[1] for m in MODES) + ".")
    sh = 40 if mobile else 50
    # navigation display: the map turns under a fixed aircraft
    cx, cy, r, half = (200, 528, 212, 180) if mobile else (656, 366, 236, 172)
    top = cy - r - 44
    s.add(f'<defs><clipPath id="nd"><rect x="{cx - half}" y="{top}" width="{half * 2}" height="{h - top - 1}"/></clipPath>'
          f'<linearGradient id="lg" x1="0" x2="1" y1="0" y2="0"><stop offset="0" stop-color="#000"/><stop offset=".16" stop-color="#fff"/><stop offset=".84" stop-color="#fff"/><stop offset="1" stop-color="#000"/></linearGradient>'
          f'<mask id="mk"><rect x="{cx - half}" y="{top}" width="{half * 2}" height="{h - top}" fill="url(#lg)"/></mask></defs>')
    turn = [-m[3] for m in MODES] + [-(MODES[0][3] + 360)]
    kf = f"0%{{transform:rotate({turn[0]}deg)}}"
    for m in range(4):
        e = (m + 1) * STEP
        kf += f"{e - 6:g}%{{transform:rotate({turn[m]}deg);animation-timing-function:cubic-bezier(.6,0,.3,1)}}{e:g}%{{transform:rotate({turn[m + 1]}deg)}}"
    s.css.append(f"@keyframes turn{{{kf}}}.map{{transform-origin:{cx}px {cy}px;transform:rotate({turn[0]}deg);animation:turn {LOOP}s linear infinite}}"
                 f"@keyframes flow{{to{{stroke-dashoffset:-36}}}}.flow{{animation:flow 1.6s linear infinite}}")
    g = [f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{DIM}" stroke-width="1.3"/>',
         f'<circle cx="{cx}" cy="{cy}" r="{r / 2:.0f}" fill="none" stroke="{LINE}" stroke-width="1.3" stroke-dasharray="3 7"/>']
    ticks5, ticks10 = "", ""
    for d in range(0, 360, 5):
        a = math.radians(d); ln = 11 if d % 10 == 0 else 6
        seg = f"M{cx + r * math.sin(a):.1f} {cy - r * math.cos(a):.1f}L{cx + (r - ln) * math.sin(a):.1f} {cy - (r - ln) * math.cos(a):.1f}"
        if d % 10 == 0: ticks10 += seg
        else: ticks5 += seg
        if d % 30 == 0:
            g.append(f'<g transform="rotate({d} {cx} {cy})">' + s.text(cx, cy - r + 27, str(d // 10), 13, "m", TEXT, "middle") + "</g>")
    g.append(f'<path d="{ticks10}{ticks5}" stroke="{TEXT}" stroke-width="1.2"/>')
    pts = []
    for m, (label, _, _, course, fixes) in enumerate(MODES):
        rr = r * .70
        a = math.radians(course); px, py = cx + rr * math.sin(a), cy - rr * math.cos(a); pts.append((px, py))
        for off, dist, name in fixes:
            q = f"translate({cx} {cy - r * dist * .93:.1f})"
            g.append(f'<g transform="rotate({course + off} {cx} {cy})"><g transform="{q}"><path d="M0 -4.5L4 3H-4Z" fill="none" stroke="{CYAN}" stroke-width="1.2"/></g>'
                     + s.text(cx + (8 if off > 0 else -8), cy - r * dist * .93 + 4, name, 10, "m", CYAN, "start" if off > 0 else "end") + "</g>")
    ring = "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in pts) + "Z"
    g.append(f'<path d="{ring}" fill="none" stroke="{TEXT}" stroke-opacity=".45" stroke-width="1.4" stroke-dasharray="7 6"/>')
    for m, (label, _, _, course, _) in enumerate(MODES):
        x, y = pts[m]
        up = f'<g transform="rotate({course} {cx} {cy}) translate({cx} {cy - r * .70:.1f})">'
        lab = f'<g transform="rotate({course} {cx} {cy})">'
        ty = cy - r * .70 + 4.5
        g.append(f'<g class="p{m}"><path class="flow" d="M{cx} {cy}L{x:.1f} {y:.1f}" stroke="{MAGENTA}" stroke-width="2.4" stroke-dasharray="26 10" fill="none"/></g>')
        g.append(up + f'<path d="{star(9)}" fill="{BG}" stroke="{TEXT}" stroke-width="1.4"/></g>' + lab + s.text(cx + 14, ty, label, 12, "mb", TEXT) + "</g>")
        g.append(f'<g class="p{m}">' + up + f'<path d="{star(9)}" fill="{MAGENTA}" stroke="{MAGENTA}" stroke-width="1.4"/></g>' + lab + s.text(cx + 14, ty, label, 12, "mb", MAGENTA) + "</g></g>")
    s.add(f'<g clip-path="url(#nd)"><g mask="url(#mk)"><g class="map">{"".join(g)}</g></g></g>')
    # fixed aircraft, lubber line, heading box
    s.add(f'<path d="M{cx} {cy - 17}L{cx + 11} {cy + 13}H{cx - 11}Z" fill="{BG}" stroke="{TEXT}" stroke-width="1.8" stroke-linejoin="round"/>')
    s.add(f'<path d="M{cx - 7} {cy - r - 12}H{cx + 7}L{cx} {cy - r - 1}Z" fill="{TEXT}"/>')
    by = cy - r - 38
    s.add(f'<rect x="{cx - 27}" y="{by}" width="54" height="23" fill="{BG}" stroke="{TEXT}" stroke-width="1.3"/>')
    mode_strip(s, 0, 0, w, sh, 10.5 if mobile else 14)
    for m in range(4):
        s.add(s.text(cx, by + 16.5, f"{MODES[m][3]:03d}", 14, "mb", GREEN, "middle", f'class="p{m}"'))
    # words
    x = 24 if mobile else 40
    ny, ns = (94, 34) if mobile else (154, 44)
    s.add(s.text(x, ny, NAME, ns, "b", TEXT), s.text(x, ny + (26 if mobile else 31), ROLE, 13.5 if mobile else 16, "r", DIM))
    hs, hy, mw = (18, ny + 66, 350) if mobile else (23, 246, 372)
    for m, (_, head, tools, _, _) in enumerate(MODES):
        ls = wrap(s, head, hs, mw)
        t = "".join(s.text(x, hy + i * hs * 1.38, l, hs, "r", TEXT) for i, l in enumerate(ls))
        t += s.text(x, hy + len(ls) * hs * 1.38 + (4 if mobile else 8), tools, 11.5 if mobile else 13.5, "m", CYAN)
        s.add(f'<g class="p{m}">{t}</g>')
    s.save("hero-mobile.svg" if mobile else "hero.svg")


# ------------------------------------------------------------------ route
def route(mobile=False):
    n = len(ROUTE)
    if mobile:
        w, h = 400, 446; P = [(44, 46 + i * 88) for i in range(n)]
    else:
        w, h = 840, 276; P = [(44 + i * 156, y) for i, y in enumerate((168, 146, 118, 86, 52))]
    s = Svg(w, h, "Route so far", "; ".join(f"{d}: {a.title()}, {t}" for d, a, t in ROUTE))
    L = [math.dist(P[i], P[i + 1]) for i in range(n - 1)]; tot = sum(L)
    d = "M" + "L".join(f"{x} {y}" for x, y in P)
    # one leg per mode; the aircraft holds at the last stop, then starts again
    fly, dash, acc = "", "", 0
    for i in range(n):
        x, y = P[i]
        t = min(i * STEP, 100 - 6)
        ang = [math.degrees(math.atan2(P[j + 1][0] - P[j][0], P[j][1] - P[j + 1][1])) for j in (min(i, n - 2),)][0]
        ease = ";animation-timing-function:cubic-bezier(.45,0,.3,1)"
        off = tot - acc
        fly += f"{t:g}%{{transform:translate({x}px,{y}px) rotate({ang:.0f}deg);opacity:1{ease}}}"
        dash += f"{t:g}%{{stroke-dashoffset:{off:.1f};opacity:1{ease}}}"
        if i < n - 1: acc += L[i]
    x, y = P[-1]
    fly += f"98%{{transform:translate({x}px,{y}px) rotate({ang:.0f}deg);opacity:1}}100%{{transform:translate({x}px,{y}px) rotate({ang:.0f}deg);opacity:0}}"
    dash += "98%{stroke-dashoffset:0;opacity:1}100%{stroke-dashoffset:0;opacity:0}"
    s.css.append(f"@keyframes fly{{{fly}}}@keyframes dash{{{dash}}}"
                 f".fly{{transform:translate({x}px,{y}px) rotate({ang:.0f}deg);animation:fly {LOOP}s linear infinite}}"
                 f".dash{{stroke-dasharray:{tot:.1f};animation:dash {LOOP}s linear infinite}}")
    s.add(f'<path d="{d}" fill="none" stroke="{TEXT}" stroke-opacity=".4" stroke-width="1.5" stroke-dasharray="7 6"/>')
    s.add(f'<path class="dash" d="{d}" fill="none" stroke="{MAGENTA}" stroke-width="3" stroke-linecap="round"/>')
    for i, (date, name, what) in enumerate(ROUTE):
        x, y = P[i]
        t = min(i * STEP, 94)
        a, b = f"fill:{BG};stroke:{TEXT}", f"fill:{MAGENTA};stroke:{MAGENTA}"
        if i == 0: k = f"0%,98%{{{b}}}100%{{{b}}}"
        else: k = f"0%,{t - 1.5:g}%{{{a}}}{t:g}%,98%{{{b}}}100%{{{a}}}"
        s.css.append(f"@keyframes w{i}{{{k}}}.w{i}{{{b};animation:w{i} {LOOP}s linear infinite}}")
        s.add(f'<path class="w{i}" transform="translate({x} {y})" d="{star(10)}" stroke-width="1.5"/>')
        if mobile: tx, ty, mw = x + 32, y - 6, 300
        else: tx, ty, mw = x - 8, y + 36, 146
        s.add(s.text(tx, ty, date, 11.5, "m", CYAN), s.text(tx, ty + 19, name, 14, "mb", TEXT))
        for j, l in enumerate(wrap(s, what, 12, mw)):
            s.add(s.text(tx, ty + 38 + j * 16.5, l, 12, "r", DIM))
    s.add(f'<g class="fly"><path d="M0 -13L8.5 9L0 5L-8.5 9Z" fill="{TEXT}" stroke="{BG}" stroke-width="2.5" paint-order="stroke"/></g>')
    s.save("route-mobile.svg" if mobile else "route.svg")


# ------------------------------------------------------------------ skills
def skills(mobile=False):
    w = 400 if mobile else 840
    s = Svg(w, 0, "Skills", "; ".join(f"{g.capitalize()}: {', '.join(c[0] for c in cs)}" for g, cs in SKILLS))
    sh, pad = (40, 20) if mobile else (50, 28)
    left = pad if mobile else 190
    ch, fs, ic, gap = 32, 12.5, 15, 8
    y = sh + 22
    seen = {}
    for gi, (group, chips) in enumerate(SKILLS):
        if gi: s.add(f'<path d="M{pad} {y - 11}H{w - pad}" stroke="{LINE}" stroke-opacity=".7"/>'); y += 3
        if mobile: s.add(s.text(pad, y + 12, group, 11, "m", DIM)); y += 23
        else: s.add(s.text(pad, y + ch / 2 + 4, group, 12, "m", DIM))
        x = left
        for label, icon, modes in chips:
            cw = 10 + ic + 7 + s.width(label, fs) + 11
            if x + cw > w - pad: x = left; y += ch + gap
            key = "".join(map(str, sorted(set(modes))))
            if key not in seen:
                seen[key] = 1
                lit, dim = f"color:{GREEN}", "color:#B9C4CC"
                s.css.append(f"@keyframes c{key}{{{on_off(set(modes), lit, dim)}}}.c{key}{{{lit if 0 in modes else dim};animation:c{key} {LOOP}s linear infinite}}")
            s.add(f'<g class="c{key}" fill="currentColor"><rect x="{x:.1f}" y="{y}" width="{cw:.1f}" height="{ch}" rx="3" fill-opacity=".07" stroke="currentColor" stroke-opacity=".42"/>'
                  + s.icon(x + 10, y + (ch - ic) / 2, icon, ic) + s.text(x + 10 + ic + 7, y + ch / 2 + 4.4, label, fs) + "</g>")
            x += cw + gap
        y += ch + 20
    s.h = round(y)
    mode_strip(s, 0, 0, w, sh, 10.5 if mobile else 14)
    s.save("skills-mobile.svg" if mobile else "skills.svg")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for f in (hero, route, skills):
        f(); f(True)
