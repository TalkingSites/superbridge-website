"""Superbridge background system. Run: python3 generate.py

Fifteen backgrounds from one alphabet (the dot, the bubble, the span) and one
mechanic: scatter, then gather. Every motif sits a few percent off the ground
across most of the canvas, then picks up the platform colours as it nears one
edge, where a single accent dot marks the room they all meet in.

Procedural and seeded, so output is byte-stable. Standard library only.
"""
import math
import os
import random

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "backgrounds")
W, H = 1920, 1080

# Palette, matching superbridge-website/index.html.
LIGHT = {"ground": "#FAFAF8", "ink": "#101114", "tone": 0.075}
NIGHT = {"ground": "#111317", "ink": "#FFFFFF", "tone": 0.07}
ACCENT = "#D8481F"
PLATFORMS = ["#26A5E4", "#5865F2", "#3A76F0", "#25D366", "#0DBD8B"]  # tg dc sig wa mx
# Ember: the brand orange and its neighbours, for when the colour should read as Superbridge.
EMBER = ["#D8481F", "#F0763A", "#B23A15", "#F59E5B", "#E25A26"]


def hex_rgb(c):
    c = c.lstrip("#")
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


def mix(a, b, t):
    t = max(0.0, min(1.0, t))
    ra, rb = hex_rgb(a), hex_rgb(b)
    return "#%02X%02X%02X" % tuple(round(x + (y - x) * t) for x, y in zip(ra, rb))


def smooth(v, lo, hi):
    t = max(0.0, min(1.0, (v - lo) / (hi - lo)))
    return t * t * (3 - 2 * t)


def heat_corner(x, y, reach=0.95):
    """1 at the bottom-right corner, fading to 0 about two thirds of the way across."""
    d = math.hypot(1 - x / W, (1 - y / H) * 0.9)
    return smooth(reach - d, 0.3, 0.9)


def heat_login(x, y):
    """For a centred card: warm along the whole bottom, hottest up both lower corners."""
    edge = abs(x / W - 0.5) * 2
    return smooth(y / H + 0.28 * edge, 0.55, 1.12)


def heat_bottom(x, y):
    """1 along the bottom edge, gone by the middle. For layouts with a centred card."""
    return smooth(y / H, 0.55, 1.0)


def tone(pal, weight=1.0):
    """One step off the ground. Big shapes take a lighter weight than dots do."""
    return mix(pal["ground"], pal["ink"], pal["tone"] * weight)


def colour_at(pal, heat, rnd, weight=1.0):
    """Tone-on-tone when cold, a platform colour when hot, blended in between."""
    return mix(tone(pal, weight), rnd.choice(PLATFORMS), smooth(heat, 0.1, 0.85))


def inside(x, y, w, h, margin=60):
    """Whether a shape sits clear of the edges, so the accent never gets cropped."""
    return x > margin and y > margin and x + w < W - margin and y + h < H - margin


def veil(pal, strength=0.7):
    """A wash of the ground over the middle, so a card or headline lands on quiet."""
    return (
        f'<radialGradient id="veil" cx="48%" cy="46%" r="46%">'
        f'<stop offset="0" stop-color="{pal["ground"]}" stop-opacity="{strength}"/>'
        f'<stop offset="0.6" stop-color="{pal["ground"]}" stop-opacity="{strength * 0.55:.2f}"/>'
        f'<stop offset="1" stop-color="{pal["ground"]}" stop-opacity="0"/></radialGradient>',
        f'<rect width="{W}" height="{H}" fill="url(#veil)"/>',
    )


def hub(x, y, pal, r=14):
    """The one accent note. Used once per background, never as a field."""
    halo = mix(pal["ground"], ACCENT, 0.18)
    ring = mix(pal["ground"], ACCENT, 0.35)
    return (
        f'<circle cx="{x}" cy="{y}" r="{r * 3.2:.0f}" fill="{halo}"/>'
        f'<circle cx="{x}" cy="{y}" r="{r * 1.9:.0f}" fill="{ring}"/>'
        f'<circle cx="{x}" cy="{y}" r="{r}" fill="{ACCENT}"/>'
    )


def bubble(x, y, w, h, fill, tail_right=False):
    """A message: a rounded rectangle with a short tail, left or right like a chat."""
    r = min(h / 2, 12)
    if not tail_right:
        return (
            f'<path d="M{x + r:.1f},{y:.1f} H{x + w - r:.1f} Q{x + w:.1f},{y:.1f} {x + w:.1f},{y + r:.1f} '
            f'V{y + h - r:.1f} Q{x + w:.1f},{y + h:.1f} {x + w - r:.1f},{y + h:.1f} H{x + 14:.1f} '
            f'L{x + 2:.1f},{y + h + 7:.1f} L{x + 5:.1f},{y + h - 4:.1f} Q{x:.1f},{y + h - 6:.1f} {x:.1f},{y + h - r:.1f} '
            f'V{y + r:.1f} Q{x:.1f},{y:.1f} {x + r:.1f},{y:.1f} Z" fill="{fill}"/>'
        )
    return (
        f'<path d="M{x + r:.1f},{y:.1f} H{x + w - r:.1f} Q{x + w:.1f},{y:.1f} {x + w:.1f},{y + r:.1f} '
        f'V{y + h - r:.1f} Q{x + w:.1f},{y + h - 6:.1f} {x + w - 5:.1f},{y + h - 4:.1f} L{x + w - 2:.1f},{y + h + 7:.1f} '
        f'L{x + w - 14:.1f},{y + h:.1f} H{x + r:.1f} Q{x:.1f},{y + h:.1f} {x:.1f},{y + h - r:.1f} '
        f'V{y + r:.1f} Q{x:.1f},{y:.1f} {x + r:.1f},{y:.1f} Z" fill="{fill}"/>'
    )


def write(name, pal, body, defs="", anchor="xMaxYMax"):
    doc = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
        f'preserveAspectRatio="{anchor} slice">\n'
        f'<defs>{defs}</defs>\n<rect width="{W}" height="{H}" fill="{pal["ground"]}"/>\n{body}\n</svg>\n'
    )
    with open(os.path.join(OUT, name), "w") as f:
        f.write(doc)


# Gather: a dot grid. Cold dots stay a pinprick of tone; near the corner they
# swell and take a platform colour, and the room sits at the hottest point.
def gather(pal, name, seed=11):
    rnd = random.Random(seed)
    step = 30
    hx, hy = W - 210, H - 170
    defs = (
        f'<pattern id="grid" width="{step}" height="{step}" patternUnits="userSpaceOnUse">'
        f'<circle cx="{step / 2}" cy="{step / 2}" r="1.6" fill="{tone(pal)}"/></pattern>'
    )
    parts = [f'<rect width="{W}" height="{H}" fill="url(#grid)"/>']
    for gy in range(step // 2, H, step):
        for gx in range(step // 2, W, step):
            if math.hypot(gx - hx, gy - hy) < 70:
                continue
            h = heat_corner(gx, gy)
            if h < 0.04 or rnd.random() > 0.12 + 0.7 * h:
                continue
            r = 2.2 + 5.5 * h * rnd.uniform(0.6, 1.0)
            parts.append(f'<circle cx="{gx}" cy="{gy}" r="{r:.1f}" fill="{colour_at(pal, h, rnd)}"/>')
    vdef, vrect = veil(pal)
    parts.append(vrect)
    parts.append(hub(hx, hy, pal))
    write(name, pal, "\n".join(parts), defs + vdef)


# Chatter: a lattice of three-message conversations, like the cells of a wall.
# Barely there across the canvas, in colour down the right-hand corner.
def chatter(pal, name, seed=5):
    rnd = random.Random(seed)
    cw, ch, gap = 168, 116, 36
    parts = []
    hottest = None
    for row, y0 in enumerate(range(-40, H, ch + gap)):
        offset = (row % 2) * (cw + gap) / 2
        for x0 in range(int(-cw + offset), W, cw + gap):
            h = heat_corner(x0 + cw / 2, y0 + ch / 2)
            y = y0
            for i in range(3):
                right = rnd.random() < 0.45
                w = rnd.choice((0.55, 0.7, 0.85, 1.0)) * cw
                x = x0 + (cw - w if right else 0)
                bh = 26
                fill = colour_at(pal, h * rnd.uniform(0.75, 1.0), rnd, weight=0.55)
                parts.append(bubble(x, y, w, bh, fill, tail_right=right))
                if inside(x, y, w, bh, margin=90) and (hottest is None or h > hottest[0]):
                    hottest = (h, len(parts) - 1, x, y, w, bh, right)
                y += bh + 14
    # The single accent: the hottest message in the corner goes orange.
    _, idx, x, y, w, bh, right = hottest
    parts[idx] = bubble(x, y, w, bh, ACCENT, tail_right=right)
    vdef, vrect = veil(pal)
    parts.append(vrect)
    write(name, pal, "\n".join(parts), vdef)


# Spans: courses of small arches laid in running bond, like a viaduct seen
# from far off. Pencil-faint, warming into colour toward the corner.
def spans(pal, name, seed=8):
    rnd = random.Random(seed)
    span, rise, course = 96, 30, 54
    parts = []
    hottest = None
    for row, base in enumerate(range(course, H + course, course)):
        offset = (row % 2) * span / 2
        x = -span + offset
        while x < W + span:
            h = heat_corner(x + span / 2, base - rise / 2)
            colour = colour_at(pal, h * rnd.uniform(0.8, 1.0), rnd)
            sw = 2 + 2.5 * h
            parts.append(
                f'<path d="M{x:.0f},{base} Q{x + span / 2:.0f},{base - 2 * rise} {x + span:.0f},{base}" '
                f'fill="none" stroke="{colour}" stroke-width="{sw:.1f}" stroke-linecap="round"/>'
            )
            if inside(x, base - rise, span, rise, margin=90) and (hottest is None or h > hottest[0]):
                hottest = (h, len(parts) - 1, x, base, sw)
            x += span
    _, idx, x, base, sw = hottest
    parts[idx] = (
        f'<path d="M{x:.0f},{base} Q{x + span / 2:.0f},{base - 2 * rise} {x + span:.0f},{base}" '
        f'fill="none" stroke="{ACCENT}" stroke-width="{sw + 1:.1f}" stroke-linecap="round"/>'
    )
    vdef, vrect = veil(pal)
    parts.append(vrect)
    write(name, pal, "\n".join(parts), vdef)


# Relay: lanes of messages in transit, dashes and dots streaming sideways.
# Built for login: the colour rises from the bottom edge, so a centred card
# sits in the calm and the platforms gather beneath it.
def relay(pal, name, seed=3):
    rnd = random.Random(seed)
    lane = 30
    parts = []
    for y in range(lane // 2, H, lane):
        x = rnd.uniform(-200, 0)
        while x < W:
            h = heat_bottom(x, y)
            seg = rnd.choice((0, 0, 1, 2, 3))
            colour = colour_at(pal, h * rnd.uniform(0.7, 1.0), rnd)
            if seg == 0:
                parts.append(f'<circle cx="{x:.0f}" cy="{y}" r="{2.2 + 2 * h:.1f}" fill="{colour}"/>')
                x += rnd.uniform(26, 60)
            else:
                length = seg * rnd.uniform(28, 48)
                parts.append(
                    f'<line x1="{x:.0f}" y1="{y}" x2="{x + length:.0f}" y2="{y}" stroke="{colour}" '
                    f'stroke-width="{3 + 3 * h:.1f}" stroke-linecap="round"/>'
                )
                x += length + rnd.uniform(26, 70)
    vdef, vrect = veil(pal, strength=0.8)
    parts.append(vrect)
    parts.append(hub(W // 2, H - 110, pal, r=12))
    write(name, pal, "\n".join(parts), vdef, anchor="xMidYMax")


# ---------------------------------------------------------------------------
# Connected: six more, each about how things join rather than how they sit.
# Same rules: tone-on-tone field, calm centre, colour gathering bottom-right,
# one orange note.
# ---------------------------------------------------------------------------

def hottest_inside(points, margin=140):
    best = None
    for p in points:
        x, y = p[0], p[1]
        if inside(x, y, 0, 0, margin=margin):
            h = heat_corner(x, y)
            if best is None or h > best[0]:
                best = (h, p)
    return best[1]


# Constellation: a network. Every node links to its nearest neighbours, and
# near the corner the links take the colour of the platform they leave from.
def constellation(pal, name, seed=21):
    rnd = random.Random(seed)
    step = 96
    pts = []
    for gy in range(-step // 2, H + step, step):
        for gx in range(-step // 2, W + step, step):
            pts.append((gx + rnd.uniform(-34, 34), gy + rnd.uniform(-34, 34), rnd.choice(PLATFORMS)))
    edges = set()
    for i, (x, y, _) in enumerate(pts):
        k = 3 if rnd.random() < 0.3 else 2
        near = sorted(range(len(pts)), key=lambda j: (pts[j][0] - x) ** 2 + (pts[j][1] - y) ** 2)[1:k + 1]
        for j in near:
            edges.add((min(i, j), max(i, j)))
    parts = []
    for i, j in sorted(edges):
        (x1, y1, c1), (x2, y2, _) = pts[i], pts[j]
        h = heat_corner((x1 + x2) / 2, (y1 + y2) / 2)
        colour = mix(tone(pal, 0.9), c1, smooth(h, 0.1, 0.85))
        parts.append(
            f'<line x1="{x1:.0f}" y1="{y1:.0f}" x2="{x2:.0f}" y2="{y2:.0f}" stroke="{colour}" '
            f'stroke-width="{1.2 + 1.8 * h:.1f}" stroke-linecap="round"/>'
        )
    for x, y, c in pts:
        h = heat_corner(x, y)
        parts.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{2.6 + 4.5 * h:.1f}" fill="{mix(tone(pal, 1.3), c, smooth(h, 0.1, 0.85))}"/>')
    hx, hy, _ = hottest_inside(pts)
    near = sorted(pts, key=lambda p: (p[0] - hx) ** 2 + (p[1] - hy) ** 2)[1:7]
    for x, y, c in near:
        parts.append(f'<line x1="{hx:.0f}" y1="{hy:.0f}" x2="{x:.0f}" y2="{y:.0f}" stroke="{c}" stroke-width="3" stroke-linecap="round"/>')
    vdef, vrect = veil(pal)
    parts.append(vrect)
    parts.append(hub(round(hx), round(hy), pal))
    write(name, pal, "\n".join(parts), vdef)


# Threadwork: a dot grid where neighbours are joined by loose arcs, and every
# dot near the corner throws a thread to the room.
def threadwork(pal, name, seed=31):
    rnd = random.Random(seed)
    step = 56
    hx, hy = W - 240, H - 190
    defs = (
        f'<pattern id="grid" width="{step}" height="{step}" patternUnits="userSpaceOnUse">'
        f'<circle cx="{step / 2}" cy="{step / 2}" r="1.6" fill="{tone(pal)}"/></pattern>'
    )
    parts = [f'<rect width="{W}" height="{H}" fill="url(#grid)"/>']
    hops = [(1, 0), (2, 0), (3, 0), (1, 1), (2, 1), (0, 1), (1, 2)]
    for gy in range(step // 2, H, step):
        for gx in range(step // 2, W, step):
            h = heat_corner(gx, gy)
            if rnd.random() < 0.16:
                dx, dy = rnd.choice(hops)
                dx *= rnd.choice((1, -1))
                x2, y2 = gx + dx * step, gy + dy * step
                length = math.hypot(x2 - gx, y2 - gy)
                side = rnd.choice((1, -1))
                cx = (gx + x2) / 2 - (y2 - gy) / length * length * 0.35 * side
                cy = (gy + y2) / 2 + (x2 - gx) / length * length * 0.35 * side
                parts.append(
                    f'<path d="M{gx},{gy} Q{cx:.0f},{cy:.0f} {x2},{y2}" fill="none" '
                    f'stroke="{colour_at(pal, h, rnd)}" stroke-width="1.6" stroke-linecap="round"/>'
                )
            dist = math.hypot(hx - gx, hy - gy)
            if h > 0.08 and dist > 80 and rnd.random() < h * 0.5:
                cx = (gx + hx) / 2 + (hy - gy) * 0.22
                cy = (gy + hy) / 2 - (hx - gx) * 0.22
                colour = colour_at(pal, h, rnd)
                parts.append(
                    f'<path d="M{gx},{gy} Q{cx:.0f},{cy:.0f} {hx},{hy}" fill="none" stroke="{colour}" '
                    f'stroke-width="{1.1 + 1.6 * h:.1f}" stroke-linecap="round"/>'
                )
                parts.append(f'<circle cx="{gx}" cy="{gy}" r="{2 + 3 * h:.1f}" fill="{colour}"/>')
    vdef, vrect = veil(pal)
    parts.append(vrect)
    parts.append(hub(hx, hy, pal))
    write(name, pal, "\n".join(parts), defs + vdef)


# Switchboard: a metro map. Faint lines wander the grid at 45 degree turns;
# near the corner, coloured lines run straight, then diagonal, into one
# interchange.
def switchboard(pal, name, seed=41):
    rnd = random.Random(seed)
    g = 48
    hx, hy = round((W - 264) / g) * g, round((H - 216) / g) * g
    dirs = [(1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1)]
    parts = []
    for _ in range(80):
        x, y = rnd.randrange(0, W // g) * g, rnd.randrange(0, H // g) * g
        d = rnd.randrange(8)
        pts = [(x, y)]
        for _ in range(rnd.randint(3, 6)):
            n = rnd.randint(2, 7)
            x += dirs[d][0] * n * g
            y += dirs[d][1] * n * g
            pts.append((x, y))
            d = (d + rnd.choice((-2, -1, 1, 2))) % 8
        h = max(heat_corner(px, py) for px, py in pts) * 0.6
        colour = colour_at(pal, h, rnd, weight=0.9)
        parts.append(
            f'<polyline points="{" ".join(f"{px},{py}" for px, py in pts)}" fill="none" stroke="{colour}" '
            f'stroke-width="3" stroke-linejoin="round" stroke-linecap="round"/>'
        )
        for px, py in (pts[0], pts[-1]):
            parts.append(f'<circle cx="{px}" cy="{py}" r="5" fill="{pal["ground"]}" stroke="{colour}" stroke-width="2.5"/>')
    vdef, vrect = veil(pal)
    parts.append(vrect)
    for i in range(16):
        while True:
            x = rnd.randrange(int(W * 0.42) // g, W // g + 2) * g
            y = rnd.randrange(int(H * 0.3) // g, H // g + 2) * g
            if math.hypot(x - hx, y - hy) > 220:
                break
        dx, dy = hx - x, hy - y
        if abs(dx) > abs(dy):
            bend = (x + (abs(dx) - abs(dy)) * (1 if dx > 0 else -1), y)
        else:
            bend = (x, y + (abs(dy) - abs(dx)) * (1 if dy > 0 else -1))
        h = heat_corner(x, y)
        colour = mix(tone(pal), PLATFORMS[i % 5], smooth(h + 0.25, 0.1, 0.8))
        parts.append(
            f'<polyline points="{x},{y} {bend[0]},{bend[1]} {hx},{hy}" fill="none" stroke="{colour}" '
            f'stroke-width="5" stroke-linejoin="round" stroke-linecap="round"/>'
        )
        parts.append(f'<circle cx="{bend[0]}" cy="{bend[1]}" r="6.5" fill="{pal["ground"]}" stroke="{colour}" stroke-width="3"/>')
    parts.append(hub(hx, hy, pal, r=16))
    write(name, pal, "\n".join(parts), vdef)


# Weave: warp and weft. Every thread runs the full width or height, and warms
# into its platform colour as it passes through the corner.
def weave(pal, name, seed=51):
    rnd = random.Random(seed)
    sp = 42
    defs, parts = [], []

    def thread(i, horizontal, pos):
        colour = rnd.choice(PLATFORMS)
        phase = rnd.uniform(0, 6.3)
        gid = f"{'h' if horizontal else 'v'}{i}"
        length = W if horizontal else H
        stops = []
        for k in range(13):
            t = k / 12
            hx_, hy_ = (t * W, pos) if horizontal else (pos, t * H)
            stops.append(
                f'<stop offset="{t:.3f}" stop-color="{mix(tone(pal, 1.1), colour, smooth(heat_corner(hx_, hy_), 0.1, 0.85))}"/>'
            )
        if horizontal:
            defs.append(f'<linearGradient id="{gid}" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="{W}" y2="0">{"".join(stops)}</linearGradient>')
            pts = " ".join(f"{x},{pos + 7 * math.sin(x / 150 + phase):.1f}" for x in range(-20, W + 40, 40))
        else:
            defs.append(f'<linearGradient id="{gid}" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="0" y2="{H}">{"".join(stops)}</linearGradient>')
            pts = " ".join(f"{pos + 7 * math.sin(y / 150 + phase):.1f},{y}" for y in range(-20, H + 40, 40))
        parts.append(f'<polyline points="{pts}" fill="none" stroke="url(#{gid})" stroke-width="2.4" stroke-linecap="round"/>')

    for i, x in enumerate(range(sp // 2, W, sp)):
        thread(i, False, x)
    for i, y in enumerate(range(sp // 2, H, sp)):
        thread(i, True, y)
    vdef, vrect = veil(pal)
    parts.append(vrect)
    hx = (W - 280) // sp * sp + sp // 2
    hy = (H - 220) // sp * sp + sp // 2
    parts.append(hub(hx, hy, pal))
    write(name, pal, "\n".join(parts), "".join(defs) + vdef)


# Links: interlocked rings, two to a pair. Out in the field they are pencil;
# near the corner each ring takes a different platform, so every pair is two
# apps joined.
def links(pal, name, seed=61):
    rnd = random.Random(seed)
    cell, r, off = 88, 15, 11
    parts = []
    hottest = None
    for row, cy in enumerate(range(cell // 2, H + cell, cell)):
        for cx in range(cell // 2 + (row % 2) * cell // 2, W + cell, cell):
            a = math.radians(rnd.choice((0, 45, 90, 135)))
            h = heat_corner(cx, cy)
            c1, c2 = rnd.sample(PLATFORMS, 2)
            w = 2.2 + 1.4 * h
            rings = []
            for sign, c in ((-1, c1), (1, c2)):
                x, y = cx + sign * off * math.cos(a), cy + sign * off * math.sin(a)
                rings.append((x, y, mix(tone(pal, 1.1), c, smooth(h, 0.1, 0.85))))
            for x, y, colour in rings:
                parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="none" stroke="{colour}" stroke-width="{w:.1f}"/>')
            if inside(cx - 30, cy - 30, 60, 60, margin=110) and (hottest is None or h > hottest[0]):
                hottest = (h, len(parts) - 2, rings[0], w)
    _, idx, (x, y, _), w = hottest
    parts[idx] = f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="none" stroke="{ACCENT}" stroke-width="{w + 0.6:.1f}"/>'
    vdef, vrect = veil(pal)
    parts.append(vrect)
    write(name, pal, "\n".join(parts), vdef)


# Echo: each platform sends out ripples from just past the corner. Where they
# overlap they interfere, and the room sits where they all cross.
def echo(pal, name, seed=71):
    sources = [
        (W + 140, H - 560, PLATFORMS[0]),
        (W - 640, H + 170, PLATFORMS[1]),
        (W + 70, H + 90, PLATFORMS[2]),
        (W - 1080, H + 300, PLATFORMS[3]),
        (W + 300, H - 160, PLATFORMS[4]),
    ]
    parts = []
    for sx, sy, c in sources:
        for radius in range(40, 2400, 40):
            h = smooth(1 - radius / 1000, 0.0, 1.0)
            colour = mix(tone(pal, 0.8), c, smooth(h, 0.05, 0.8))
            parts.append(
                f'<circle cx="{sx}" cy="{sy}" r="{radius}" fill="none" stroke="{colour}" stroke-width="{1.5 + 1.3 * h:.1f}"/>'
            )
    vdef, vrect = veil(pal)
    parts.append(vrect)
    parts.append(hub(W - 330, H - 250, pal))
    write(name, pal, "\n".join(parts), vdef)


# ---------------------------------------------------------------------------
# Threadwork, considered. Four calmer takes on the same idea. No accent dot:
# the threads simply meet. Each thread fades from tone into its platform
# colour along its own length, and each platform owns a band, so colour is
# placed rather than scattered.
# ---------------------------------------------------------------------------

def thread_gradient(gid, x1, y1, x2, y2, pal, colour, start=0.3):
    return (
        f'<linearGradient id="{gid}" gradientUnits="userSpaceOnUse" x1="{x1:.0f}" y1="{y1:.0f}" x2="{x2:.0f}" y2="{y2:.0f}">'
        f'<stop offset="0" stop-color="{tone(pal, 1.2)}"/>'
        f'<stop offset="{start}" stop-color="{tone(pal, 1.2)}"/>'
        f'<stop offset="1" stop-color="{colour}"/></linearGradient>'
    )


def band(i, n):
    """Which platform owns position i of n: five even bands, never random."""
    return PLATFORMS[min(4, i * 5 // n)]


def bent(x1, y1, x2, y2, bend):
    """A quadratic that bows to one side by `bend` of its length. Same sign = combed."""
    mx, my = (x1 + x2) / 2, (y1 + y2) / 2
    return f"M{x1:.0f},{y1:.0f} Q{mx - (y2 - y1) * bend:.0f},{my + (x2 - x1) * bend:.0f} {x2:.0f},{y2:.0f}"


def edge_point(fx, fy, angle):
    """Where a ray from the meeting point at `angle` leaves the canvas (top or left)."""
    dx, dy = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    ts = []
    if dx < 0:
        ts.append(-fx / dx)
    if dy < 0:
        ts.append(-fy / dy)
    t = min(ts) + 20
    return fx + dx * t, fy + dy * t


# Combed: threads at even angles, three lengths in rotation, all bowing the same way.
def threadwork_combed(pal, name):
    fx, fy = W - 230, H - 190
    defs, parts = [], []
    defs.append(
        f'<pattern id="grid" width="40" height="40" patternUnits="userSpaceOnUse">'
        f'<circle cx="20" cy="20" r="1.4" fill="{tone(pal)}"/></pattern>'
    )
    parts.append(f'<rect width="{W}" height="{H}" fill="url(#grid)"/>')
    n = 45
    for i in range(n):
        a = 160 + 130 * i / (n - 1)
        r = (1500, 1080, 720)[i % 3]
        x1, y1 = fx + r * math.cos(math.radians(a)), fy + r * math.sin(math.radians(a))
        gid = f"t{i}"
        defs.append(thread_gradient(gid, x1, y1, fx, fy, pal, band(i, n)))
        parts.append(f'<path d="{bent(x1, y1, fx, fy, 0.16)}" fill="none" stroke="url(#{gid})" stroke-width="2" stroke-linecap="round"/>')
        parts.append(f'<circle cx="{x1:.0f}" cy="{y1:.0f}" r="3" fill="{tone(pal, 1.6)}"/>')
    vdef, vrect = veil(pal, strength=0.55)
    parts.append(vrect)
    write(name, pal, "\n".join(parts), "".join(defs) + vdef)


# Strands: parallel lines leave the left edge at an even pitch and gather into
# one tight bundle that exits bottom-right, five colour stripes in the bundle.
def threadwork_strands(pal, name):
    defs, parts = [], []
    n = 30
    for i in range(n):
        y0 = 70 + i * (H - 140) / (n - 1)
        yb = H - 300 + i * 7
        gid = f"s{i}"
        defs.append(thread_gradient(gid, 0, 0, W, 0, pal, band(i, n), start=0.42))
        parts.append(
            f'<path d="M-20,{y0:.0f} C{W * 0.48:.0f},{y0:.0f} {W * 0.58:.0f},{yb:.0f} {W + 20},{yb:.0f}" '
            f'fill="none" stroke="url(#{gid})" stroke-width="2" stroke-linecap="round"/>'
        )
    vdef, vrect = veil(pal, strength=0.5)
    parts.append(vrect)
    write(name, pal, "\n".join(parts), "".join(defs) + vdef)


# Stitch: a regular grid where every point gets one short stitch aimed at the
# meeting point, so the whole field reads as a current running into the corner.
def threadwork_stitch(pal, name):
    fx, fy = W - 200, H - 160
    step = 48
    parts = []
    for gy in range(step // 2, H, step):
        for gx in range(step // 2, W, step):
            dx, dy = fx - gx, fy - gy
            d = math.hypot(dx, dy)
            if d < 40:
                continue
            ux, uy = dx / d, dy / d
            h = heat_corner(gx, gy)
            a = math.degrees(math.atan2(-dy, -dx)) % 360
            colour = mix(tone(pal, 1.1), band(int(max(0, min(129, a - 160))), 130), smooth(h, 0.1, 0.85))
            length = 16 + 10 * h
            parts.append(
                f'<line x1="{gx - ux * length / 2:.1f}" y1="{gy - uy * length / 2:.1f}" '
                f'x2="{gx + ux * length / 2:.1f}" y2="{gy + uy * length / 2:.1f}" stroke="{colour}" '
                f'stroke-width="{2 + 1.2 * h:.1f}" stroke-linecap="round"/>'
            )
    vdef, vrect = veil(pal)
    parts.append(vrect)
    write(name, pal, "\n".join(parts), vdef)


# Sparse: twenty-one long threads from the top and left edges, gently bowed,
# meeting in the corner. Nothing else on the page.
def threadwork_sparse(pal, name):
    fx, fy = W - 250, H - 200
    defs, parts = [], []
    n = 21
    for i in range(n):
        a = 165 + 115 * i / (n - 1)
        x1, y1 = edge_point(fx, fy, a)
        gid = f"p{i}"
        defs.append(thread_gradient(gid, x1, y1, fx, fy, pal, band(i, n), start=0.35))
        parts.append(f'<path d="{bent(x1, y1, fx, fy, 0.1)}" fill="none" stroke="url(#{gid})" stroke-width="1.8" stroke-linecap="round"/>')
    vdef, vrect = veil(pal, strength=0.5)
    parts.append(vrect)
    write(name, pal, "\n".join(parts), "".join(defs) + vdef)


# ---------------------------------------------------------------------------
# Rooms: many small networks rather than one. Each cluster is one chat: a room
# (a hollow ring) with two to five apps joined to it. Clusters stand apart,
# with the occasional dotted link between neighbours. No accent dot; colour
# gathers in the corner as usual, and each app keeps its own colour.
# ---------------------------------------------------------------------------

def rooms(pal, name, style, seed=81, open_centre=False):
    rnd = random.Random(seed)
    pitch = 215
    centres = []
    for row, gy in enumerate(range(-pitch // 3, H + pitch, int(pitch * 0.86))):
        for gx in range(-pitch // 3 + (row % 2) * pitch // 2, W + pitch, pitch):
            centres.append((gx + rnd.uniform(-48, 48), gy + rnd.uniform(-40, 40)))
    dirs = [(math.cos(math.radians(a)), math.sin(math.radians(a))) for a in range(0, 360, 45)]
    links_layer, spoke_layer, node_layer = [], [], []

    # The occasional link between two neighbouring chats, never a web.
    for i, (x, y) in enumerate(centres):
        if rnd.random() < 0.14:
            j = min((k for k in range(len(centres)) if k != i),
                    key=lambda k: (centres[k][0] - x) ** 2 + (centres[k][1] - y) ** 2)
            x2, y2 = centres[j]
            h = heat_corner((x + x2) / 2, (y + y2) / 2)
            links_layer.append(
                f'<line x1="{x:.0f}" y1="{y:.0f}" x2="{x2:.0f}" y2="{y2:.0f}" stroke="{mix(tone(pal), tone(pal, 2.4), h)}" '
                f'stroke-width="1.6" stroke-dasharray="1 7" stroke-linecap="round"/>'
            )

    for x, y in centres:
        h = heat_corner(x, y)
        if open_centre:
            # Mostly five, some variety either side, never four.
            n = rnd.choice((3, 5, 5, 5, 6, 6, 7))
            first = rnd.randrange(5)
            apps = [PLATFORMS[(first + k) % 5] for k in range(n)]
            slots = sorted(rnd.sample(range(8), n))
            # Every line in a cluster bends the same way, like a pinwheel, so
            # neighbours run parallel instead of crossing.
            spin = rnd.choice((1, -1))
        else:
            apps = rnd.sample(PLATFORMS, rnd.randint(2, 5))
        if style == "routed" and open_centre:
            pass
        elif style == "routed":
            start = rnd.randrange(8)
            slots = [(start + k * (8 // len(apps) if len(apps) <= 4 else 1) + (k if len(apps) == 5 else 0)) % 8 for k in range(len(apps))]
        else:
            turn = rnd.uniform(0, 360)
        for k, app in enumerate(apps):
            colour = mix(tone(pal, 1.2), app, smooth(h, 0.1, 0.85))
            length = rnd.uniform(52, 92)
            if style == "routed":
                d1 = dirs[slots[k]]
                d2 = dirs[(slots[k] + (spin if open_centre else rnd.choice((1, -1)))) % 8]
                l1 = length * 0.55
                bx, by = x + d1[0] * l1, y + d1[1] * l1
                nx, ny = bx + d2[0] * length * 0.5, by + d2[1] * length * 0.5
                spoke_layer.append(
                    f'<polyline points="{x:.0f},{y:.0f} {bx:.0f},{by:.0f} {nx:.0f},{ny:.0f}" fill="none" stroke="{colour}" '
                    f'stroke-width="{2.4 + 1.2 * h:.1f}" stroke-linejoin="round" stroke-linecap="round"/>'
                )
            else:
                a = math.radians(turn + k * 360 / len(apps) + rnd.uniform(-14, 14))
                nx, ny = x + math.cos(a) * length, y + math.sin(a) * length
                if style == "threaded":
                    d = bent(x, y, nx, ny, 0.22)
                else:
                    d = f"M{x:.0f},{y:.0f} L{nx:.0f},{ny:.0f}"
                spoke_layer.append(
                    f'<path d="{d}" fill="none" stroke="{colour}" stroke-width="{2 + 1.2 * h:.1f}" stroke-linecap="round"/>'
                )
            node_layer.append(f'<circle cx="{nx:.0f}" cy="{ny:.0f}" r="{4 + 2 * h:.1f}" fill="{colour}"/>')
        if open_centre:
            continue
        ring = mix(tone(pal, 1.6), pal["ink"], 0.55 * smooth(h, 0.1, 0.85))
        node_layer.append(
            f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{7 + 2 * h:.1f}" fill="{pal["ground"]}" stroke="{ring}" stroke-width="{2.2 + 0.8 * h:.1f}"/>'
        )

    vdef, vrect = veil(pal)
    body = "\n".join(links_layer + spoke_layer + node_layer + [vrect])
    write(name, pal, body, vdef)


# Metro: rooms on a dot grid, with the grammar of one room in Rooms Routed.
# Every line leaves its room on a diagonal trunk, then turns square (straight
# up, down, left or right) for a longer run to its stop. Some trunks carry two
# lines that share the diagonal and then split, one square each way. Mostly
# five lines a room, never four. Rooms stand apart, with the odd dotted link.
def metro(pal, name, seed=91, colours=PLATFORMS, heat=heat_corner):
    rnd = random.Random(seed)
    g = 24
    diagonals = [(1, 1), (-1, 1), (-1, -1), (1, -1)]
    defs = (
        f'<pattern id="grid" x="{-g / 2}" y="{-g / 2}" width="{g}" height="{g}" patternUnits="userSpaceOnUse">'
        f'<circle cx="{g / 2}" cy="{g / 2}" r="1.5" fill="{tone(pal)}"/></pattern>'
    )
    hubs = []
    for row, gy in enumerate(range(-3, H // g + 8, 10)):
        for gx in range((row % 2) * 6 - 4, W // g + 8, 12):
            hubs.append(((gx + rnd.randint(-1, 1)) * g, (gy + rnd.randint(-1, 1)) * g))

    links_layer, lines_layer, stops_layer = [], [], []
    for i, (x, y) in enumerate(hubs):
        if rnd.random() < 0.16:
            j = min((k for k in range(len(hubs)) if k != i),
                    key=lambda k: (hubs[k][0] - x) ** 2 + (hubs[k][1] - y) ** 2)
            x2, y2 = hubs[j]
            h = heat((x + x2) / 2, (y + y2) / 2)
            links_layer.append(
                f'<line x1="{x}" y1="{y}" x2="{x2}" y2="{y2}" stroke="{mix(tone(pal, 1.6), tone(pal, 3), h)}" '
                f'stroke-width="2" stroke-dasharray="1 7" stroke-linecap="round"/>'
            )

    for x, y in hubs:
        h = heat(x, y)
        n = rnd.choice((3, 5, 5, 5, 5, 6))
        trunks = rnd.sample(diagonals, min(4, n if n < 4 else 4))
        if n == 3:
            trunks = trunks[:2]
        branches = n - len(trunks)          # trunks that split in two
        first = rnd.randrange(5)
        line = 0
        for t, (sx, sy) in enumerate(trunks):
            a = rnd.randint(1, 2)
            bx, by = x + sx * a * g, y + sy * a * g
            square = [(0, sy), (sx, 0)]
            turns = square if t < branches else [rnd.choice(square)]
            for dx, dy in turns:
                b = rnd.randint(2, 3)
                ex, ey = bx + dx * b * g, by + dy * b * g
                colour = mix(tone(pal, 1.5), colours[(first + line) % len(colours)], smooth(h, 0.1, 0.85))
                line += 1
                lines_layer.append(
                    f'<polyline points="{x},{y} {bx},{by} {ex},{ey}" fill="none" stroke="{colour}" '
                    f'stroke-width="{3.4 + 0.6 * h:.1f}" stroke-linejoin="round" stroke-linecap="round"/>'
                )
                stops_layer.append(f'<circle cx="{ex}" cy="{ey}" r="{5.2 + 0.8 * h:.1f}" fill="{colour}"/>')
        ring = mix(tone(pal, 2), pal["ink"], 0.6 * smooth(h, 0.1, 0.85))
        stops_layer.append(
            f'<circle cx="{x}" cy="{y}" r="9" fill="{pal["ground"]}" stroke="{ring}" stroke-width="3"/>'
        )

    vdef, vrect = veil(pal)
    body = "\n".join([f'<rect width="{W}" height="{H}" fill="url(#grid)"/>'] + links_layer + lines_layer + stops_layer + [vrect])
    write(name, pal, body, defs + vdef)

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for old in ("confluence.svg", "orbit.svg", "glow.svg", "threads.svg", "spans.svg", "gather.svg"):
        path = os.path.join(OUT, old)
        if os.path.exists(path):
            os.remove(path)
    gather(LIGHT, "sb-bg-gather.svg")
    gather(NIGHT, "sb-bg-gather-night.svg")
    chatter(LIGHT, "sb-bg-chatter.svg")
    chatter(NIGHT, "sb-bg-chatter-night.svg")
    spans(LIGHT, "sb-bg-spans.svg")
    spans(NIGHT, "sb-bg-spans-night.svg")
    relay(NIGHT, "sb-bg-relay.svg")
    relay(LIGHT, "sb-bg-relay-light.svg")
    constellation(NIGHT, "sb-bg-constellation-night.svg")
    constellation(LIGHT, "sb-bg-constellation.svg")
    threadwork(LIGHT, "sb-bg-threadwork.svg")
    threadwork(NIGHT, "sb-bg-threadwork-night.svg")
    switchboard(LIGHT, "sb-bg-switchboard.svg")
    weave(NIGHT, "sb-bg-weave-night.svg")
    links(LIGHT, "sb-bg-links.svg")
    echo(NIGHT, "sb-bg-echo-night.svg")
    for variant in ("combed", "strands", "stitch", "sparse"):
        make = globals()["threadwork_" + variant]
        make(LIGHT, f"sb-bg-threadwork-{variant}.svg")
        make(NIGHT, f"sb-bg-threadwork-{variant}-night.svg")
    for style, suffix in (("straight", ""), ("routed", "-routed"), ("threaded", "-threaded")):
        rooms(LIGHT, f"sb-bg-rooms{suffix}.svg", style)
        rooms(NIGHT, f"sb-bg-rooms{suffix}-night.svg", style)
    rooms(LIGHT, "sb-bg-rooms-open.svg", "routed", open_centre=True)
    rooms(NIGHT, "sb-bg-rooms-open-night.svg", "routed", open_centre=True)
    metro(LIGHT, "sb-bg-metro.svg")
    metro(NIGHT, "sb-bg-metro-night.svg")
    metro(NIGHT, "sb-bg-metro-ember-night.svg", colours=EMBER)
    metro(NIGHT, "sb-bg-metro-ember-login.svg", colours=EMBER, heat=heat_login)
    metro(LIGHT, "sb-bg-metro-ember-login-light.svg", colours=EMBER, heat=heat_login)
    for f in sorted(os.listdir(OUT)):
        print(f, os.path.getsize(os.path.join(OUT, f)) // 1024, "KB")
