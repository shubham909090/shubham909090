#!/usr/bin/env python3
"""Draws the animated SVGs in ../assets. Needs: pip install fonttools

Everything runs on one 16 second loop split into four modes (web, mobile, AI agents,
automation), so the dial, the skills and the route stay in step.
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
MODES = [  # label, glyph, headline, four tools with logos
    ("WEB", "globe", "Web platforms with payments, roles and live data",
     [("Next.js", "nextdotjs"), ("React", "react"), ("PostgreSQL", "postgresql"), ("Stripe", "stripe")]),
    ("MOBILE", "smartphone", "React Native apps with calls, camera and push",
     [("React Native", "react"), ("Expo", "expo"), ("LiveKit", "livekit"), ("Socket.IO", "socketdotio")]),
    ("AI AGENTS", "bot", "Tools that let AI agents do real work, safely",
     [("MCP", "modelcontextprotocol"), ("OpenAI", "openai"), ("Gemini", "googlegemini"), ("Claude Code", "claude")]),
    ("AUTOMATION", "workflow", "Spreadsheet work turned into software that runs itself",
     [("n8n", "n8n"), ("Convex", "convex"), ("Google Calendar", "googlecalendar"), ("Resend", "resend")]),
]
ROUTE = [
    ("2018", "Avionics", "Aircraft maintenance engineering, Pune"),
    ("2022", "Freelance", "Web apps and automations for clients"),
    ("2024", "Fotovilla", "Order automation for an e-commerce store"),
    ("Feb 2025", "Kumpanio", "Companion-booking app with 8,200+ users"),
    ("Dec 2025", "Entry USA", "Lease platform, billing and AI agent tools"),
]
W_, M_, A_, O_ = 0, 1, 2, 3  # the modes in which a skill lights up. "~" = line icon, not a logo
SKILLS = [
    ("Languages", [("TypeScript", "typescript", (W_, M_, A_, O_)), ("JavaScript", "javascript", (W_, M_, O_)),
                   ("SQL", "~database", (W_, O_)), ("Python", "python", (A_, O_))]),
    ("Frontend", [("Next.js", "nextdotjs", (W_,)), ("React", "react", (W_, M_)), ("Tailwind CSS", "tailwindcss", (W_, M_)),
                  ("shadcn/ui", "shadcnui", (W_,)), ("TanStack Query", "reactquery", (W_, M_)), ("Electron", "electron", (W_,))]),
    ("Mobile", [("React Native", "react", (M_,)), ("Expo", "expo", (M_,)), ("LiveKit", "livekit", (M_,)),
                ("Push notifications", "~bell", (M_,))]),
    ("Backend", [("Node.js", "nodedotjs", (W_, M_, A_, O_)), ("Express", "express", (W_, M_)), ("tRPC", "trpc", (W_, M_)),
                 ("Fastify", "fastify", (W_, O_)), ("Socket.IO", "socketdotio", (W_, M_)), ("PostgreSQL", "postgresql", (W_, M_)),
                 ("Prisma", "prisma", (W_, M_)), ("Drizzle", "drizzle", (W_,)), ("SQLite", "sqlite", (W_, O_)),
                 ("Convex", "convex", (W_, A_, O_))]),
    ("AI", [("MCP", "modelcontextprotocol", (A_,)), ("OpenAI API", "openai", (A_, O_)), ("Gemini", "googlegemini", (A_,)),
            ("Vercel AI SDK", "vercel", (A_,)), ("Tool calling", "~wrench", (A_,)), ("Claude Code", "claude", (A_,)),
            ("Codex", "openai", (A_,)), ("Structured outputs", "~braces", (A_, O_))]),
    ("Automation", [("n8n", "n8n", (O_, A_)), ("Webhooks", "~webhook", (O_,)), ("Cron and queues", "~clock", (O_,)),
                    ("Google Calendar", "googlecalendar", (O_,)), ("Recall.ai", "~video", (O_, A_)), ("Voiceflow", "~mic", (O_, A_)),
                    ("WordPress", "wordpress", (O_,))]),
    ("Payments, auth", [("Stripe", "stripe", (W_, O_)), ("Cashfree", "~credit-card", (W_, M_)), ("Better Auth", "betterauth", (W_, A_)),
                           ("WorkOS", "~shield-check", (W_,)), ("OAuth", "~key-round", (W_, A_)), ("AWS S3", "amazons3", (W_, M_)),
                           ("Resend", "resend", (W_, O_)), ("SendGrid", "~mail", (O_,))]),
    ("Ship and watch", [("Vitest", "vitest", (W_, A_, O_)), ("Playwright", "playwright", (W_,)), ("Docker", "docker", (W_, O_)),
                        ("GitHub Actions", "githubactions", (W_, M_, O_)), ("Vercel", "vercel", (W_,)),
                        ("Turborepo", "turborepo", (W_, M_)), ("Sentry", "sentry", (W_, M_)), ("PostHog", "posthog", (W_, M_))]),
]

# ------------------------------------------------------------------ look: near-black, white, one instrument-light amber
BG, TEXT, SOFT, DIM = "#0B0F14", "#F3F5F7", "#A9B4BE", "#84919D"
HAIR, AMBER = "#1E272F", "#FFB454"
LOOP, STEP = 16, 25.0  # seconds, % of the loop per mode. Every change happens in the last 6% of a mode.
EASE = "cubic-bezier(.65,0,.25,1)"
PLANE = ("M0 -11.5C1 -11.5 1.6 -10 1.6 -8.6V-3L11 3.2V5.6L1.6 2.9V7.4L4.4 9.6V11.2L0 10L-4.4 11.2V9.6L-1.6 7.4V2.9"
         "L-11 5.6V3.2L-1.6 -3V-8.6C-1.6 -10 -1 -11.5 0 -11.5Z")
FONTS = {k: TTFont(HERE / "fonts" / f"{n}.ttf") for k, n in {"r": "B612-Regular", "b": "B612-Bold"}.items()}


class Svg:
    """Text is drawn as outlines, so it looks the same on every device."""

    def __init__(self, w, h, title, desc):
        self.w, self.h, self.title, self.desc = w, h, title, desc
        self.glyphs, self.icons, self.body, self.css, self.defs = {}, {}, [], [], []

    def width(self, s, size, f="r", track=0):
        font = FONTS[f]; cmap = font.getBestCmap()
        return sum(font["hmtx"][cmap[ord(c)]][0] for c in s) * size / font["head"].unitsPerEm + track * (len(s) - 1)

    def text(self, x, y, s, size, f="r", fill=None, anchor="start", track=0):
        font = FONTS[f]; cmap = font.getBestCmap(); gs = font.getGlyphSet(); k = size / font["head"].unitsPerEm
        if anchor != "start":
            x -= self.width(s, size, f, track) / (2 if anchor == "middle" else 1)
        adv, uses = 0, []
        for c in s:
            g = cmap[ord(c)]
            if c != " ":
                if (f, g) not in self.glyphs:
                    pen = SVGPathPen(gs, ntos=lambda v: str(round(v))); gs[g].draw(pen)
                    self.glyphs[(f, g)] = (f"{f}{len(self.glyphs)}", pen.getCommands())
                uses.append(f'<use href="#{self.glyphs[(f, g)][0]}"' + (f' x="{adv:.0f}"' if adv else "") + "/>")
            adv += font["hmtx"][g][0] + track / k
        col = f' fill="{fill}"' if fill else ""
        return f'<g transform="translate({x:.1f} {y:.1f}) scale({k:.5f} {-k:.5f})"{col}>{"".join(uses)}</g>'

    def icon(self, cx, cy, name, size):
        """Centred on cx, cy. Takes its colour from the group's `color`."""
        line = name.startswith("~"); key = name.lstrip("~")
        if name not in self.icons:
            src = (HERE / "icons" / ("line" if line else "") / f"{key}.svg").read_text()
            if line:
                inner = re.sub(r"\s+", " ", re.search(r"<svg[^>]*>(.*)</svg>", src, re.S).group(1)).strip()
                self.icons[name] = f'<g id="l-{key}" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{inner}</g>'
            else:
                self.icons[name] = f'<path id="i-{key}" fill="currentColor" d="{re.search(r"<path d=.([^>]+?).[ /]*>", src).group(1)}"/>'
        return f'<use href="#{"l" if line else "i"}-{key}" transform="translate({cx - size / 2:.1f} {cy - size / 2:.1f}) scale({size / 24:.4f})"/>'

    def add(self, *s): self.body += s

    def save(self, name):
        defs = "".join(f'<path id="{i}" d="{d}"/>' for i, d in self.glyphs.values()) + "".join(self.icons.values()) + "".join(self.defs)
        css = "".join(dict.fromkeys(self.css)) + "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
        out = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" width="{self.w}" height="{self.h}" role="img">'
               f"<title>{self.title}</title><desc>{self.desc}</desc><style>{css}</style><defs>{defs}"
               f'<clipPath id="card"><rect width="{self.w}" height="{self.h}" rx="14"/></clipPath></defs>'
               f'<g clip-path="url(#card)"><rect width="{self.w}" height="{self.h}" fill="{BG}"/>' + "".join(self.body) + "</g>"
               f'<rect x=".5" y=".5" width="{self.w - 1}" height="{self.h - 1}" rx="13.5" fill="none" stroke="#fff" stroke-opacity=".09"/></svg>')
        (OUT / name).write_text(out)
        print(f"{name}: {self.w}x{self.h}, {len(out) // 1024} KB")


# ------------------------------------------------------------------ motion
def frames(stops):
    return "".join(f"{p:.2f}".rstrip("0").rstrip(".") + f"%{{{v}}}" for p, v in sorted(stops, key=lambda t: t[0]))


def lit(s, cls, modes, on, off, prop="color"):
    """Colour that is `on` during `modes`."""
    st = [(0, on if 0 in modes else off)]
    for m in range(4):
        a, b, e = m in modes, (m + 1) % 4 in modes, (m + 1) * STEP
        if a != b: st += [(e - 5, on if a else off), (e - 1, on if b else off)]
    st.append((100, on if 0 in modes else off))
    s.css.append(f"@keyframes {cls}{{{frames([(p, f'{prop}:{v}') for p, v in st])}}}"
                 f".{cls}{{{prop}:{on if 0 in modes else off};animation:{cls} {LOOP}s linear infinite}}")


def swap(s, cls, m, order=0, rise=7):
    """Content of mode m: the old one leaves first, then this rises in. `order` staggers neighbours."""
    shown = "opacity:1;transform:none"
    below, above = f"opacity:0;transform:translateY({rise}px)", f"opacity:0;transform:translateY({-rise * .7:.1f}px)"
    e = (m + 1) * STEP; a = (m * STEP) or 100
    st = [(e - 6, shown + ";animation-timing-function:ease-in"), (e - 4.2, above), (e - 4.19, below),
          (a - 3.6 + order * .4, below + ";animation-timing-function:cubic-bezier(.2,.8,.3,1)"), (a - 1.2 + order * .4, shown)]
    st += [(0, shown), (100, shown)] if m == 0 else [(0, below), (100, below)]
    if m == 3: st = [x for x in st if x[0] != 100] + [(100, below)]
    s.css.append(f"@keyframes {cls}{{{frames(st)}}}.{cls}{{opacity:{int(m == 0)};animation:{cls} {LOOP}s linear infinite}}")


def step_move(s, cls, fn, origin=""):
    """Moves one quarter further at the end of every mode."""
    st = [(0, f"transform:{fn(0)}")]
    for m in range(4):
        e = (m + 1) * STEP
        st += [(e - 6, f"transform:{fn(m)};animation-timing-function:{EASE}"), (e, f"transform:{fn(m + 1)}")]
    s.css.append(f"@keyframes {cls}{{{frames(st)}}}.{cls}{{{origin}transform:{fn(0)};animation:{cls} {LOOP}s linear infinite}}")


def tabs(s, h, size, icon):
    cw = s.w / 4
    step_move(s, "slide", lambda i: f"translateX({i * cw:g}px)")
    bar = lambda x: (f'<rect x="{x}" width="{cw}" height="{h}" fill="url(#tab)"/><rect x="{x}" y="{h - 2}" width="{cw}" height="2" fill="{AMBER}"/>')
    s.defs.append(f'<linearGradient id="tab" x2="0" y2="1"><stop stop-color="{AMBER}" stop-opacity="0"/><stop offset="1" stop-color="{AMBER}" stop-opacity=".13"/></linearGradient>')
    s.add(f'<rect y="{h - 1}" width="{s.w}" height="1" fill="{HAIR}"/><g class="slide">{bar(0)}{bar(-s.w)}</g>')
    for m, (label, glyph, *_) in enumerate(MODES):
        lit(s, f"tt{m}", {m}, TEXT, DIM); lit(s, f"ti{m}", {m}, AMBER, DIM)
        tw = s.width(label, size, "r", .6); full = tw + (icon + 8 if icon else 0); x = (m + .5) * cw - full / 2
        if icon: s.add(f'<g class="ti{m}">' + s.icon(x + icon / 2, h / 2 - .5, "~" + glyph, icon) + "</g>")
        s.add(f'<g class="tt{m}">' + s.text(x + full - tw, h / 2 + size * .36, label, size, "r", "currentColor", track=.6) + "</g>")


def wrap(s, text, size, maxw, f="r"):
    lines, cur = [], ""
    for w in text.split():
        t = f"{cur} {w}".strip()
        if cur and s.width(t, size, f) > maxw: lines.append(cur); cur = w
        else: cur = t
    lines.append(cur)
    if len(lines) == 2:  # even out the two lines instead of leaving a short tail
        ws = text.split(); fits = lambda i: max(s.width(" ".join(p), size, f) for p in (ws[:i], ws[i:]))
        i = min(range(1, len(ws)), key=fits); lines = [" ".join(ws[:i]), " ".join(ws[i:])]
    return lines


# ------------------------------------------------------------------ hero
def dial(s, cx, cy):
    """A plane flies the outer ring and stops at each mode; the centre shows that mode's tools."""
    R, T, N, C = 138, 124, 90, 58  # flight ring, ticks, mode buttons, centre
    pt = lambda r, d: (cx + r * math.sin(math.radians(d)), cy - r * math.cos(math.radians(d)))
    tail, head = pt(R, -112), pt(R, 0)
    s.defs.append(f'<radialGradient id="halo" gradientUnits="userSpaceOnUse" cx="{cx}" cy="{cy}" r="230"><stop offset=".45" stop-color="#7FA6C9" stop-opacity=".10"/><stop offset="1" stop-color="#7FA6C9" stop-opacity="0"/></radialGradient>'
                  f'<linearGradient id="face" x2="0" y2="1"><stop stop-color="#18212A"/><stop offset="1" stop-color="#0D1218"/></linearGradient>'
                  f'<linearGradient id="rim" x2="0" y2="1"><stop stop-color="#fff" stop-opacity=".26"/><stop offset="1" stop-color="#fff" stop-opacity=".06"/></linearGradient>'
                  f'<linearGradient id="trail" gradientUnits="userSpaceOnUse" x1="{tail[0]:.1f}" y1="{tail[1]:.1f}" x2="{head[0]:.1f}" y2="{head[1]:.1f}"><stop stop-color="{AMBER}" stop-opacity="0"/><stop offset="1" stop-color="{AMBER}"/></linearGradient>')
    s.add(f'<circle cx="{cx}" cy="{cy}" r="230" fill="url(#halo)"/>'
          f'<circle cx="{cx}" cy="{cy}" r="{R}" fill="none" stroke="#fff" stroke-opacity=".1"/>'
          f'<circle cx="{cx}" cy="{cy}" r="{T}" fill="url(#face)" stroke="url(#rim)"/>')
    minor = major = ""
    for i in range(72):
        d = i * 5
        if d % 90 == 0: continue
        big = d % 30 == 0; a, b = pt(T - 7, d), pt(T - (16 if big else 12), d)
        seg = f"M{a[0]:.1f} {a[1]:.1f}L{b[0]:.1f} {b[1]:.1f}"
        if big: major += seg
        else: minor += seg
    s.add(f'<path d="{minor}" stroke="#fff" stroke-opacity=".2"/><path d="{major}" stroke="#fff" stroke-opacity=".6" stroke-width="1.5"/>')
    s.add(f'<circle cx="{cx}" cy="{cy}" r="{C}" fill="{BG}" stroke="#fff" stroke-opacity=".08"/>')
    for m, (_, glyph, _, tools) in enumerate(MODES):
        x, y = pt(N, m * 90)
        lit(s, f"nf{m}", {m}, AMBER, "#1A232C", "fill"); lit(s, f"ni{m}", {m}, "#14100A", SOFT)
        s.add(f'<circle class="nf{m}" cx="{x:.1f}" cy="{y:.1f}" r="19" stroke="#fff" stroke-opacity=".12"/><g class="ni{m}">' + s.icon(x, y, "~" + glyph, 18) + "</g>")
        for i, (_, logo) in enumerate(tools):
            swap(s, f"g{m}{i}", m, i)
            s.add(f'<g class="g{m}{i}" color="{TEXT}">' + s.icon(cx + (-21, 21)[i % 2], cy + (-21, 21)[i // 2], logo, 25) + "</g>")
    step_move(s, "orbit", lambda i: f"rotate({i * 90}deg)", f"transform-origin:{cx}px {cy}px;")
    arc = f"M{tail[0]:.1f} {tail[1]:.1f}A{R} {R} 0 0 1 {head[0]:.1f} {head[1]:.1f}"
    s.add(f'<g class="orbit"><path d="{arc}" fill="none" stroke="url(#trail)" stroke-width="9" stroke-opacity=".16"/>'
          f'<path d="{arc}" fill="none" stroke="url(#trail)" stroke-width="2.5"/>'
          f'<path transform="translate({cx} {cy - R}) rotate(90) scale(1.04)" d="{PLANE}" fill="{TEXT}" stroke="{BG}" stroke-width="3.5" stroke-linejoin="round" paint-order="stroke"/></g>')


def hero(mobile=False):
    w, h = (400, 596) if mobile else (840, 400)
    s = Svg(w, h, NAME, f"{ROLE}. " + ". ".join(m[2] for m in MODES) + ".")
    dial(s, *((200, 420) if mobile else (648, 226)))
    tabs(s, 44 if mobile else 52, 9.5 if mobile else 12.5, 0 if mobile else 16)
    x, ny, ns = (24, 98, 35) if mobile else (44, 156, 46)
    s.add(s.text(x - .5, ny, NAME, ns, "b", TEXT), s.text(x, ny + (27 if mobile else 33), ROLE, 14 if mobile else 16.5, "r", SOFT))
    hs, hy, mw, ts, gap = (18.5, 166, 352, 12.5, 15) if mobile else (22, 246, 380, 13.5, 18)
    for m, (_, _, head, tools) in enumerate(MODES):
        ls = wrap(s, head, hs, mw)
        swap(s, f"h{m}", m); swap(s, f"k{m}", m, 2)
        s.add(f'<g class="h{m}">' + "".join(s.text(x, hy + i * hs * 1.42, l, hs, "r", TEXT) for i, l in enumerate(ls)) + "</g>")
        tx, ty, t = x, hy + 2 * hs * 1.42 + (4 if mobile else 10), ""
        for i, (label, _) in enumerate(tools):
            if i: t += f'<circle cx="{tx - gap / 2:.1f}" cy="{ty - ts * .34:.1f}" r="1.5" fill="{DIM}"/>'
            t += s.text(tx, ty, label, ts, "r", AMBER); tx += s.width(label, ts) + gap
        s.add(f'<g class="k{m}">{t}</g>')
    s.save("hero-mobile.svg" if mobile else "hero.svg")


# ------------------------------------------------------------------ skills
def skills(mobile=False):
    w = 400 if mobile else 840
    s = Svg(w, 0, "Skills", "; ".join(f"{g}: {', '.join(c[0] for c in cs)}" for g, cs in SKILLS))
    sh, pad, cols, left, row, fs = (44, 24, 2, 24, 33, 13) if mobile else (52, 44, 4, 180, 34, 13)
    cw = (w - left - (12 if mobile else 44)) / cols
    tabs(s, sh, 9.5 if mobile else 12.5, 0 if mobile else 16)
    y = sh + (24 if mobile else 20)
    for gi, (group, items) in enumerate(SKILLS):
        if gi: s.add(f'<rect x="{pad}" y="{y}" width="{w - 2 * pad}" height="1" fill="{HAIR}"/>'); y += 20 if mobile else 15
        if mobile: s.add(s.text(pad, y + 9, group, 12, "b", SOFT)); y += 20
        else: s.add(s.text(pad, y + row / 2 + 4.6, group, fs, "b", SOFT))
        for i, (label, icon, modes) in enumerate(items):
            x, cy = left + (i % cols) * cw, y + (i // cols) * row + row / 2
            key = "".join(map(str, sorted(modes)))
            lit(s, f"a{key}", set(modes), AMBER, DIM); lit(s, f"b{key}", set(modes), TEXT, DIM)
            s.add(f'<g class="a{key}">' + s.icon(x + 9, cy, icon, 17) + f'</g><g class="b{key}">' + s.text(x + 28, cy + 4.6, label, fs, "r", "currentColor") + "</g>")
        y += math.ceil(len(items) / cols) * row + (14 if mobile else 15)
    s.h = round(y + (4 if mobile else 6))
    s.save("skills-mobile.svg" if mobile else "skills.svg")


# ------------------------------------------------------------------ route
def route(mobile=False):
    n = len(ROUTE)
    if mobile: w, h = 400, 470; P = [(44, 50 + i * 90) for i in range(n)]
    else: w, h = 840, 292; P = [(50 + i * 158, y) for i, y in enumerate((178, 164, 138, 100, 52))]
    s = Svg(w, h, "Route so far", "; ".join(f"{d}: {a}, {t}" for d, a, t in ROUTE))
    # smooth curve through the stops (Hermite), sampled so plane and line move together exactly
    K = 16
    slope = lambda i: ((P[min(i + 1, n - 1)][0] - P[max(i - 1, 0)][0]) / (min(i + 1, n - 1) - max(i - 1, 0)),
                       (P[min(i + 1, n - 1)][1] - P[max(i - 1, 0)][1]) / (min(i + 1, n - 1) - max(i - 1, 0)))
    def at(i, t):
        a, b, c, d = 2*t**3 - 3*t*t + 1, t**3 - 2*t*t + t, -2*t**3 + 3*t*t, t**3 - t*t
        return tuple(a * P[i][k] + b * slope(i)[k] + c * P[i + 1][k] + d * slope(i + 1)[k] for k in (0, 1))
    pts = [at(i, j / K) for i in range(n - 1) for j in range(K)] + [P[-1]]
    cum = [0]
    for a, b in zip(pts, pts[1:]): cum.append(cum[-1] + math.dist(a, b))
    tot = cum[-1]; line = "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in pts)
    legs = [(0, 22), (25, 47), (50, 72), (75, 91)]
    fly, dash = [], []
    def put(t, idx, op=1):
        a, b = pts[max(idx - 1, 0)], pts[min(idx + 1, len(pts) - 1)]
        ang = math.degrees(math.atan2(b[0] - a[0], a[1] - b[1]))
        fly.append((t, f"transform:translate({pts[idx][0]:.1f}px,{pts[idx][1]:.1f}px) rotate({ang:.1f}deg);opacity:{op}"))
        dash.append((t, f"stroke-dashoffset:{tot - cum[idx]:.1f};opacity:{op}"))
    for i, (t0, t1) in enumerate(legs):
        for j in range(K + 1):  # ease in and out of every stop
            u = j / K; lo, hi = 0, 1
            for _ in range(20):
                mid = (lo + hi) / 2
                if mid * mid * (3 - 2 * mid) < u: lo = mid
                else: hi = mid
            put(t0 + (t1 - t0) * lo, i * K + j)
    put(97, len(pts) - 1); put(100, len(pts) - 1, 0)
    s.css.append(f"@keyframes fly{{{frames(fly)}}}.fly{{{fly[-2][1]};animation:fly {LOOP}s linear infinite}}"
                 f"@keyframes dash{{{frames(dash)}}}.dash{{stroke-dasharray:{tot:.1f};animation:dash {LOOP}s linear infinite}}")
    s.add(f'<path d="{line}" fill="none" stroke="#fff" stroke-opacity=".18" stroke-width="2"/>')
    s.add(f'<path class="dash" d="{line}" fill="none" stroke="{AMBER}" stroke-width="2.5" stroke-linecap="round"/>')
    for i, (date, name, what) in enumerate(ROUTE):
        x, y = P[i]; t = 0 if i == 0 else legs[i - 1][1]
        st = lambda on, off: [(0, on), (97, on), (100, on)] if i == 0 else [(0, off), (t - 1, off), (t, on), (97, on), (100, off)]
        s.css.append(f"@keyframes m{i}{{{frames([(p, 'fill:' + v) for p, v in st(AMBER, BG)])}}}.m{i}{{fill:{AMBER};animation:m{i} {LOOP}s linear infinite}}"
                     f"@keyframes r{i}{{{frames([(p, 'stroke:' + v) for p, v in st(AMBER, DIM)])}}}.r{i}{{stroke:{AMBER};animation:r{i} {LOOP}s linear infinite}}"
                     f"@keyframes d{i}{{{frames([(p, 'color:' + v) for p, v in st(AMBER, DIM)])}}}.d{i}{{color:{AMBER};animation:d{i} {LOOP}s linear infinite}}")
        s.add(f'<circle cx="{x}" cy="{y}" r="10" fill="{BG}"/><g class="r{i}"><circle class="m{i}" cx="{x}" cy="{y}" r="5.5" stroke-width="2"/></g>')
        tx, ty, mw = (x + 34, y - 7, 310) if mobile else (x - 6, y + 36, 142)
        s.add(f'<g class="d{i}">' + s.text(tx, ty, date, 12.5, "r", "currentColor") + "</g>", s.text(tx, ty + 22, name, 16, "b", TEXT))
        for j, l in enumerate(wrap(s, what, 12.5, mw)):
            s.add(s.text(tx, ty + 42 + j * 17.5, l, 12.5, "r", SOFT))
    s.add(f'<g class="fly"><path d="{PLANE}" transform="scale(1.04)" fill="{TEXT}" stroke="{BG}" stroke-width="3.5" stroke-linejoin="round" paint-order="stroke"/></g>')
    s.save("route-mobile.svg" if mobile else "route.svg")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for f in (hero, skills, route):
        f(); f(True)
