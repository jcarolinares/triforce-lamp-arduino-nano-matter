"""Drawings for the Triforce Lamp booklet. Everything here is original SVG."""
import math
import random

INK = "#1E1611"
GOLD = (255, 170, 0)


def svg(w, h, body, vb=None, style=""):
    vb = vb or f"0 0 {w} {h}"
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}pt" height="{h}pt" viewBox="{vb}" style="display:block;{style}">{body}</svg>'


# --- What the LEDs show: 3 triangles (top, left, right) x 8 LEDs, LED 0 on the left -------------

RING, REVERSED = (0, 2, 1), (False, True, True)
CAROUSEL = [(255, 170, 0), (255, 90, 0), (220, 0, 0), (150, 0, 255), (255, 40, 120),
            (180, 255, 0), (0, 220, 80)]
FIRE = [(20, 0, 0), (140, 0, 0), (230, 30, 0), (255, 90, 0), (255, 160, 0), (255, 220, 60)]
FOREST = [(0, 40, 5), (0, 120, 15), (0, 255, 0), (90, 255, 40), (190, 255, 120)]
SUNRISE = [(40, 0, 0), (150, 5, 0), (230, 40, 0), (255, 110, 0), (255, 170, 0)]


def seen(c, level):
    """Colour as the eye sees it at a given LED level (0..1)."""
    k = max(.11, max(0, min(1, level)) ** 0.5)      # unlit triangles stay just visible
    return tuple(int(v * k) for v in c)


def pal(p, f):
    pos = max(0, min(1, f)) * (len(p) - 1)
    k = min(int(pos), len(p) - 2)
    return tuple(a + (b - a) * (pos - k) for a, b in zip(p[k], p[k + 1]))


def solid(c, level=1.0):
    return [[seen(c, level)] * 8 for _ in range(3)]


def path_frame(fn, c=GOLD):
    out = [[None] * 8 for _ in range(3)]
    for n in range(3):
        t = RING[n]
        for i in range(8):
            out[t][7 - i if REVERSED[t] else i] = seen(c, fn(n * 8 + i))
    return out


def comets(head, count):
    space = 24 / count
    return path_frame(lambda p: max(0, 1 - ((head - p) % space) / 6.5) ** 1.3)


def fill(pos):
    return path_frame(lambda p: max(0, min(1, pos - p)))


def spin(pos):
    out = []
    lv = {}
    for n in range(3):
        d = abs(pos - n)
        d = min(d, 3 - d)
        lv[RING[n]] = max(0, 1 - d)
    for t in range(3):
        out.append([seen(GOLD, lv[t])] * 8)
    return out


def sparkles(seed):
    r = random.Random(seed)
    return [[seen(GOLD, 1.0 if r.random() < .2 else .16) for _ in range(8)] for _ in range(3)]


def lightning(hit):
    c = GOLD
    return [[seen(c, .03 if hit is None else (1 if t == hit else .12))] * 8 for t in range(3)]


def fire(seed, tall):
    r = random.Random(seed)
    out = []
    for t in range(3):
        row = []
        for _ in range(8):
            h = r.uniform(.45, 1) if t else r.uniform(.25, .75) * (1.1 if tall else .55)
            row.append(seen(pal(FIRE, h), .25 + .75 * h))
        out.append(row)
    return out


def forest(seed):
    r = random.Random(seed)
    return [[seen(pal(FOREST, .95 if r.random() < .12 else r.uniform(.15, .6)), .75) for _ in range(8)] for _ in range(3)]


def sunrise(p):
    return solid(tuple(pal(SUNRISE, p)), min(1, p * 2.5))


FRAMES = {
    "Breathing": (solid(GOLD, .07), solid(GOLD, 1)),
    "Carousel": (solid(CAROUSEL[4]), solid(CAROUSEL[6])),
    "Chase": (comets(6.5, 1), comets(13.5, 1)),
    "Comets": (comets(6.5, 2), comets(10.5, 2)),
    "Spin": (spin(0), spin(1.5)),
    "Sparkles": (sparkles(4), sparkles(9)),
    "Fill": (fill(12), fill(21)),
    "Lightning": (lightning(None), lightning(1)),
    "Fire": (fire(3, False), fire(8, True)),
    "Lost Woods": (forest(2), forest(6)),
    "Sunrise": (sunrise(.22), sunrise(1)),
}


def rgb(c):
    return "#%02x%02x%02x" % tuple(int(v) for v in c)


def tile(frame, size=28):
    """The lamp as a little 8-bit sprite on a black tile."""
    n = 11                                    # rows per triangle
    W = 4 * n - 1
    H = 2 * n
    out = [f'<rect width="{W + 8}" height="{W + 8}" fill="#0a0808"/>']
    ox, oy = 4, (W + 8 - H * 1.7) / 2
    for t, (cx, top) in enumerate(((2 * n - .5, 0), (n - .5, n), (3 * n - .5, n))):
        for y in range(n):
            x0, x1 = cx - y, cx + y
            runs = []
            x = x0
            while x <= x1 + .01:
                led = max(0, min(7, int((x - (cx - n)) / (2 * n) * 8)))
                col = rgb(frame[t][led])
                if runs and runs[-1][2] == col:
                    runs[-1][1] += 1
                else:
                    runs.append([x, 1, col])
                x += 1
            for sx, w, col in runs:
                out.append(f'<rect x="{ox + sx - .5:.1f}" y="{oy + (top + y) * 1.7:.2f}" width="{w + .04}" height="1.74" fill="{col}"/>')
    return svg(size, size, "".join(out), f"0 0 {W + 8} {W + 8}")


def lamp(w, colours=("#FFC52E", "#FFC52E", "#FFC52E"), rays=True, face=False):
    """The lamp drawn with a thick cartoon outline."""
    b = []
    if rays:
        for k in range(18):
            if k in (0, 1, 8, 9, 10, 16, 17):         # keep the labels clear
                continue
            a = k * math.pi / 9 + .08
            r0, r1 = 66, 74 if k % 2 else 80
            b.append(f'<line x1="{60 + r0 * math.cos(a):.1f}" y1="{62 + r0 * math.sin(a) * .92:.1f}" x2="{60 + r1 * math.cos(a):.1f}" y2="{62 + r1 * math.sin(a) * .92:.1f}" stroke="#F3B62B" stroke-width="2.4" stroke-linecap="round"/>')
    tri = [((60, 10), (35, 53), (85, 53)), ((35, 53), (10, 96), (60, 96)), ((85, 53), (60, 96), (110, 96))]
    for (a, l, r), c in zip(tri, colours):
        cx, cy = (a[0] + l[0] + r[0]) / 3, (a[1] + l[1] + r[1]) / 3
        P = lambda k: " ".join(f"{cx + (x - cx) * k:.1f},{cy + (y - cy) * k:.1f}" for x, y in (a, l, r))
        b.append(f'<polygon points="{P(1)}" fill="{c}" stroke="{INK}" stroke-width="3" stroke-linejoin="round"/>')
        b.append(f'<polygon points="{P(.62)}" fill="#fff" opacity=".45"/>')
    return svg(w, w * .92, "".join(b), "-22 -14 164 151")


# --- Cartoon drawings -----------------------------------------------------------------------------

def O(d, fill, sw=2.2, extra=""):
    return f'<path d="{d}" fill="{fill}" stroke="{INK}" stroke-width="{sw}" stroke-linejoin="round" stroke-linecap="round" {extra}/>'


def star(cx, cy, r, fill="#FFE14A", n=4, inner=.36, sw=1.4):
    pts = []
    for k in range(n * 2):
        a = -math.pi / 2 + k * math.pi / n
        q = r if k % 2 == 0 else r * inner
        pts.append(f"{cx + q * math.cos(a):.1f},{cy + q * math.sin(a):.1f}")
    return f'<polygon points="{" ".join(pts)}" fill="{fill}" stroke="{INK}" stroke-width="{sw}" stroke-linejoin="round"/>'


def fairy(w, pose="wave", flip=False):
    """Glim, the little light who lives in the lamp."""
    b = []
    wing = 'fill="#CDE9F7" stroke="%s" stroke-width="2"' % INK
    b.append(f'<ellipse cx="18" cy="26" rx="8" ry="17" transform="rotate(-38 18 26)" {wing}/>')
    b.append(f'<ellipse cx="62" cy="26" rx="8" ry="17" transform="rotate(38 62 26)" {wing}/>')
    b.append(f'<ellipse cx="19" cy="48" rx="6" ry="11" transform="rotate(50 19 48)" {wing}/>')
    b.append(f'<ellipse cx="61" cy="48" rx="6" ry="11" transform="rotate(-50 61 48)" {wing}/>')
    b.append(O("M33 58 q-2 9 -6 11 M47 58 q2 9 6 11", "none", 3.4))
    b.append(f'<circle cx="40" cy="40" r="20" fill="#FFC52E" stroke="{INK}" stroke-width="2.6"/>')
    b.append('<path d="M26 34 a16 16 0 0 1 14 -11" fill="none" stroke="#FFF3B8" stroke-width="4" stroke-linecap="round"/>')
    # hat: a small golden triangle
    b.append(f'<polygon points="40,6 30,23 50,23" fill="#E8A317" stroke="{INK}" stroke-width="2.2" stroke-linejoin="round"/>')
    if pose == "sleep":
        b.append(O("M29 40 q4 4 8 0 M43 40 q4 4 8 0", "none", 2))
        b.append(f'<ellipse cx="40" cy="49" rx="2.6" ry="2" fill="{INK}"/>')
        b.append(f'<text x="60" y="16" font-family="Impact" font-size="13" fill="#3C6FB0">z</text><text x="69" y="7" font-family="Impact" font-size="17" fill="#3C6FB0">Z</text>')
    else:
        for x in (33, 47):
            b.append(f'<ellipse cx="{x}" cy="39" rx="2.7" ry="4.4" fill="{INK}"/><circle cx="{x + .8}" cy="37.3" r="1.1" fill="#fff"/>')
        if pose == "oops":
            b.append(f'<ellipse cx="40" cy="50" rx="3" ry="3.6" fill="#8E1B12" stroke="{INK}" stroke-width="1.4"/>')
        else:
            b.append(O("M33 47 q7 7 14 0", "#C8321F", 1.8))
    b.append('<circle cx="28" cy="46" r="2.8" fill="#F58A4B" opacity=".8"/><circle cx="52" cy="46" r="2.8" fill="#F58A4B" opacity=".8"/>')
    if pose == "wand":
        b.append(O("M57 47 L74 34", "none", 3))
        b.append(star(77, 30, 9, n=5, inner=.45))
        b.append(O("M23 48 q-7 4 -9 9", "none", 3.2))
    elif pose in ("wave", "oops"):
        b.append(O("M58 45 q8 -3 11 -11 M22 47 q-7 3 -10 9", "none", 3.2))
    elif pose == "press":
        b.append(O("M22 48 q-9 5 -15 14", "none", 3.4))
        b.append(O("M58 45 q8 -3 11 -11", "none", 3.2))
    g = "".join(b)
    if flip:
        g = f'<g transform="translate(84 0) scale(-1 1)">{g}</g>'
    return svg(w, w * .9, g, "-2 -4 90 81")


def gem(w, main, light, dark):
    b = [O("M20 2 L37 16 L37 50 L20 64 L3 50 L3 16 Z", main, 2.8)]
    b.append(f'<path d="M20 2 L37 16 L28 20 L20 13 L12 20 L3 16 Z" fill="{light}"/>')
    b.append(f'<path d="M3 16 L12 20 L12 46 L3 50 Z" fill="{light}" opacity=".7"/>')
    b.append(f'<path d="M37 16 L28 20 L28 46 L37 50 Z M3 50 L12 46 L20 53 L28 46 L37 50 L20 64 Z" fill="{dark}"/>')
    b.append(f'<path d="M20 2 L37 16 L37 50 L20 64 L3 50 L3 16 Z M12 20 L20 13 L28 20 L28 46 L20 53 L12 46 Z" fill="none" stroke="{INK}" stroke-width="2.4" stroke-linejoin="round"/>')
    b.append('<path d="M16 22 L16 38" stroke="#fff" stroke-width="2.6" stroke-linecap="round" opacity=".85"/>')
    return svg(w, w * 66 / 40, "".join(b), "0 0 40 66")


def candle(h, flame):
    b = []
    b.append(O("M4 74 q22 9 44 0 l-3 7 q-19 7 -38 0 Z", "#B9C2CC"))
    b.append(O("M47 74 q12 -9 6 -14 q-6 -3 -9 5", "none", 3))
    b.append(O("M16 74 V44 q10 -7 20 0 V74 q-10 5 -20 0 Z", "#FBF3E2"))
    b.append(O("M16 47 q3 10 5 3 q3 -4 5 2 q2 7 5 0 q2 -4 5 -2", "none", 1.8))
    b.append(O("M26 42 V35", "none", 2.2))
    s = flame
    b.append(f'<g transform="translate(26 37) scale({s})">' + O("M0 0 C-12 -6 -9 -18 0 -32 C9 -18 12 -6 0 0 Z", "#F26A1B", 2.2 / s) + '<path d="M0 -2 C-6 -6 -4 -12 0 -19 C4 -12 6 -6 0 -2 Z" fill="#FFE14A"/></g>')
    return svg(h * 62 / 86, h, "".join(b), "0 0 62 86")


def doodle(name, w=42):
    b = []
    if name == "Breathing":
        b.append(O("M12 42 q-9 -1 -8 -10 q1 -8 9 -8 q2 -11 13 -11 q10 0 13 9 q10 -1 10 9 q0 10 -10 11 Z", "#BFE0F2"))
        b.append(O("M17 29 q3 -3 6 0 M30 29 q3 -3 6 0", "none", 1.9))
        b.append(f'<ellipse cx="26" cy="36" rx="3" ry="2.4" fill="{INK}"/>')
        b.append(O("M22 48 q8 6 16 0 M27 55 q6 3 11 -1", "none", 1.9))
    elif name == "Carousel":
        for r, c in ((25, "#E3262B"), (20.5, "#F58A1F"), (16, "#FFD530"), (11.5, "#35A34A"), (7, "#8A3FC0")):
            b.append(f'<path d="M{30 - r} 44 a{r} {r} 0 0 1 {2 * r} 0" fill="none" stroke="{c}" stroke-width="4.8"/>')
        b.append(O("M2.6 44 a27.4 27.4 0 0 1 54.8 0 M25.4 44 a4.6 4.6 0 0 1 9.2 0", "none", 2))
        b.append(O("M1 48 q-1 -7 6 -7 q3 -5 8 -1 q6 0 5 8 Z M40 48 q-1 -7 6 -7 q3 -5 8 -1 q6 0 5 8 Z", "#fff", 2))
    elif name in ("Chase", "Comets"):
        def comet(x, y, s, r):
            return (f'<g transform="translate({x} {y}) rotate({r}) scale({s})">' + O("M0 -9 Q-22 -10 -42 -2 Q-30 -1 -38 6 Q-24 4 -30 12 Q-12 10 0 9 Z", "#F58A1F", 2.2 / s)
                    + f'<circle r="10" fill="#FFD530" stroke="{INK}" stroke-width="{2.4 / s}"/><circle cx="-3" cy="-3" r="3" fill="#FFF6C4"/></g>')
        b.append(comet(46, 20, 1, -24) if name == "Chase" else comet(50, 13, .66, -20) + comet(10, 45, .66, 160))
    elif name == "Spin":
        for k, c in enumerate(("#FFC52E", "#E3262B", "#2E6FBF")):
            b.append(f'<g transform="rotate({k * 120} 30 28)">' + O("M30 28 L30 3 Q48 6 46 22 Z", c) + "</g>")
        b.append(f'<circle cx="30" cy="28" r="4" fill="#fff" stroke="{INK}" stroke-width="2"/>')
    elif name == "Sparkles":
        b += [star(24, 30, 21), star(47, 13, 11, "#FF9FC9"), star(49, 44, 9, "#8FD3F5")]
    elif name == "Fill":
        b.append(O("M23 6 h14 v12 q16 7 16 21 q0 15 -23 15 q-23 0 -23 -15 q0 -14 16 -21 Z", "#EAF5FB"))
        b.append('<path d="M10.5 34 q10 -5 20 0 t19 0 q1.6 3 1.6 6 q0 12 -21 12 q-21 0 -21 -12 q0 -3 1.4 -6 Z" fill="#FFC52E"/>')
        b.append(O("M22 2 h16 v7 h-16 Z", "#A8652E"))
        b.append('<circle cx="22" cy="43" r="2.4" fill="#fff"/><circle cx="34" cy="40" r="1.8" fill="#fff"/><circle cx="39" cy="46" r="2.4" fill="#fff"/>')
    elif name == "Lightning":
        b.append(O("M31 26 L20 42 H29 L23 57 L43 37 H33 L40 26 Z", "#FFE14A"))
        b.append(O("M13 31 q-10 -1 -9 -10 q1 -8 10 -8 q3 -11 15 -11 q11 0 14 9 q12 -1 12 10 q0 9 -10 10 Z", "#8C93A8"))
    elif name == "Fire":
        b.append(O("M30 56 C8 56 6 38 16 26 C17 33 21 33 21 28 C20 16 28 10 32 2 C34 12 44 16 45 27 C46 32 49 30 49 26 C57 42 50 56 30 56 Z", "#E8391D"))
        b.append('<path d="M30 53 C17 53 16 42 23 34 C25 39 28 37 28 31 C35 35 34 39 38 40 C44 47 41 53 30 53 Z" fill="#FFC52E"/>')
        b.append('<path d="M30 52 C24 52 24 46 29 42 C31 45 36 47 34 50 Q33 52 30 52 Z" fill="#FFF6C4"/>')
    elif name == "Lost Woods":
        b.append(O("M25 38 h10 q0 10 5 17 h-20 q5 -7 5 -17 Z", "#8A5226"))
        b.append(O("M14 40 q-12 -2 -9 -13 q-1 -9 9 -11 q4 -13 17 -12 q12 0 15 11 q11 2 9 13 q2 12 -11 12 q-6 6 -13 1 q-9 5 -17 -1 Z", "#2F9A3E"))
        b.append('<path d="M14 24 q3 -6 9 -6 M31 14 q7 -1 9 5 M35 32 q6 1 9 -4" fill="none" stroke="#9BE37A" stroke-width="3" stroke-linecap="round"/>')
    elif name == "Sunrise":
        for k in range(7):
            a = math.pi + k * math.pi / 6
            b.append(O(f"M{30 + 20 * math.cos(a):.1f} {40 + 20 * math.sin(a):.1f} L{30 + 28 * math.cos(a):.1f} {40 + 28 * math.sin(a):.1f}", "none", 3))
        b.append(O("M14 42 a16 16 0 0 1 32 0 Z", "#FFB21E"))
        b.append(O("M2 42 q14 -7 28 0 t28 0 V54 H2 Z", "#3FA34D"))
    return svg(w, w * .97, "".join(b), "0 0 60 58")


def seal(w):
    pts = []
    for k in range(56):
        r = 48 if k % 2 == 0 else 43.5
        a = k * math.pi / 28
        pts.append(f"{50 + r * math.cos(a):.2f},{50 + r * math.sin(a):.2f}")
    b = f'<polygon points="{" ".join(pts)}" fill="#A9946C"/><circle cx="50" cy="50" r="39" fill="#fff"/><circle cx="50" cy="50" r="36.5" fill="none" stroke="#A9946C" stroke-width="1"/>'
    b += '<g fill="#A9946C"><polygon points="50,21 43,33 57,33"/><polygon points="43,33 36,45 50,45"/><polygon points="57,33 50,45 64,45"/></g>'
    t = 'text-anchor="middle" fill="#7D6B47" font-family="Nimbus Sans" font-weight="bold"'
    b += f'<text x="50" y="57" font-size="8.6" {t}>Handmade</text><text x="50" y="67" font-size="6.8" {t}>Triforce Lamp</text><text x="50" y="76" font-size="6.8" {t}>Seal of Light</text>'
    return svg(w, w, b, "0 0 100 100")


def board(w):
    """Line drawing of the Nano Matter, USB-C on the left. The user button is the middle one."""
    L = f'fill="#fff" stroke="{INK}"'
    b = [f'<rect x="6" y="4" width="178" height="72" rx="4" {L} stroke-width="2.6"/>']
    for k in range(15):
        x = 21 + k * 10.6
        for y in (4, 76):
            b.append(f'<circle cx="{x:.1f}" cy="{y + (5 if y < 40 else -5)}" r="2.5" {L} stroke-width="1.1"/>')
    b.append(f'<rect x="0" y="23" width="28" height="34" rx="4" {L} stroke-width="2.2"/><rect x="0" y="31" width="7" height="18" rx="3" fill="{INK}"/>')
    b.append(f'<rect x="43" y="28" width="16" height="24" rx="2" {L} stroke-width="1.7"/><circle cx="51" cy="40" r="5" {L} stroke-width="1.7"/>')
    b.append(f'<text x="51" y="25.5" font-size="6.4" font-family="Nimbus Sans" font-weight="bold" text-anchor="middle" fill="{INK}">RST</text>')
    b.append(f'<rect x="85" y="26" width="19" height="28" rx="2.4" {L} stroke-width="2.2"/><circle cx="94.5" cy="40" r="6.8" fill="{INK}"/>')
    b.append(f'<rect x="122" y="25" width="30" height="30" rx="1.5" {L} stroke-width="1.8"/>')
    b.append(f'<text x="164" y="40" transform="rotate(-90 164 40)" font-size="5" font-family="Nimbus Sans" font-weight="bold" text-anchor="middle" fill="{INK}"><tspan x="164.0" dy="-2.6">ARDUINO</tspan><tspan x="164.0" dy="5.6">NANO MATTER</tspan></text>')
    b.append(f'<rect x="172" y="31" width="7" height="18" rx="1" {L} stroke-width="1.3"/>')
    return svg(w, w * 80 / 186, "".join(b), "-1 0 187 80")


def castle():
    """A medieval castle on its hill, about 230 wide and 130 high, standing on y = 0."""
    r = random.Random(21)
    line = 'stroke="#2A2233" stroke-width=".8" stroke-linejoin="round"'
    b = []

    def stones(x, y, w, h, n):
        for _ in range(n):
            sx, sy = r.uniform(x + 1, x + w - 5), r.uniform(y + 3, y + h - 3)
            b.append(f'<path d="M{sx:.1f} {sy:.1f} h{r.uniform(2, 4.5):.1f}" stroke="#4E4658" stroke-width=".7" opacity=".7"/>')

    def wall(x, y, w, h, fill="#A79BA6", tooth=5):
        d = f"M{x} {y + h} V{y}"
        cx, up = x, True
        while cx < x + w - .01:
            nx = min(cx + tooth, x + w)
            d += (f" V{y - 4}" if up else f" V{y}") + f" H{nx:.1f}"
            cx, up = nx, not up
        b.append(f'<path d="{d} V{y + h} Z" fill="{fill}" {line}/>')
        stones(x, y, w, h, int(w * h / 90))

    def window(x, y, s=1.0):
        b.append(f'<path d="M{x - 1.7 * s:.1f} {y + 4 * s:.1f} v{-4 * s:.1f} a{1.7 * s:.1f} {1.9 * s:.1f} 0 0 1 {3.4 * s:.1f} 0 v{4 * s:.1f} Z" fill="#FFD766" {line}/>')

    def tower(x, top, w, base=0, roof=26, flag=None, fill="url(#stone)", roofc="url(#roof)"):
        h = base - top
        b.append(f'<rect x="{x}" y="{top}" width="{w}" height="{h}" fill="{fill}" {line}/>')
        stones(x, top + 8, w, h - 8, int(w * h / 80))
        o = 2.6                                              # overhanging battlement
        n = max(3, int((w + 2 * o) / 4.4))
        step = (w + 2 * o) / n
        b.append(f'<rect x="{x - o}" y="{top - 1}" width="{w + 2 * o}" height="6.5" fill="{fill}" {line}/>')
        for k in range(n):
            if k % 2 == 0:
                b.append(f'<rect x="{x - o + k * step:.1f}" y="{top - 4.6}" width="{step:.1f}" height="4" fill="{fill}" {line}/>')
        for k in range(n):
            b.append(f'<path d="M{x - o + (k + .5) * step:.1f} {top + 5.5} v2.4" stroke="#2A2233" stroke-width="1"/>')
        if roof:
            cx, y0 = x + w / 2, top - 1.5
            b.append(f'<path d="M{x + .5} {y0} Q{cx - w * .16:.1f} {y0 - roof * .45:.1f} {cx} {y0 - roof} Q{cx + w * .16:.1f} {y0 - roof * .45:.1f} {x + w - .5} {y0} Q{cx} {y0 + 3} {x + .5} {y0} Z" fill="{roofc}" {line}/>')
            for f in (.3, .55, .78):
                q = w * .5 * (1 - f) * .82
                b.append(f'<path d="M{cx - q:.1f} {y0 - roof * f:.1f} q{q:.1f} 1.8 {2 * q:.1f} 0" fill="none" stroke="#5C1D22" stroke-width=".6"/>')
            if flag:
                fy = y0 - roof
                b.append(f'<path d="M{cx} {fy} v-11" stroke="#2A2233" stroke-width="1"/><path d="M{cx} {fy - 11} q5 -2.4 8 0 t6 .4 l-2.4 3 l2.2 3 q-3 1 -6 -.4 t-7.8 .4 Z" fill="{flag}" {line}/>')

    # hill with a road winding up to the gate
    b.append('<path d="M-150 34 Q-118 8 -96 2 Q-60 -6 0 -5 Q66 -6 98 3 Q124 10 160 34 Z" fill="url(#hill)"/>')
    for x, y, w in ((-100, 12, 14), (-74, 20, 20), (62, 16, 18), (92, 22, 22), (-40, 26, 16), (38, 27, 14)):
        b.append(f'<path d="M{x} {y} l{w * .3:.0f} -6 l{w * .4:.0f} 2 l{w * .3:.0f} 6 Z" fill="#574B57" opacity=".75"/>')
    # the keep and the towers behind the wall
    tower(-52, -76, 17, -20, 24, "#E3262B", "url(#stoneB)")
    tower(36, -70, 16, -20, 22, "#2F8F46", "url(#stoneB)")
    tower(-24, -84, 48, -14, 0, None, "url(#stoneB)")
    b.append(f'<path d="M-20 -88 L0 -106 L20 -88 Z" fill="url(#roof)" {line}/>')
    tower(-7, -104, 14, -86, 25, "#FFC52E")
    for x, y in ((-14, -70), (0, -70), (14, -70), (-14, -52), (0, -52), (14, -52)):
        window(x, y, 1.15)
    for x, y in ((-43.5, -62), (-43.5, -46), (44, -56), (44, -40), (0, -96)):
        window(x, y)
    # curtain wall, corner towers and gatehouse
    wall(-92, -31, 184, 33)
    tower(-106, -52, 22, 5, 27, "#E3262B")
    tower(84, -52, 22, 5, 27, "#E3262B")
    for x in (-95, 95):
        window(x, -37, 1.1)
        window(x, -20, 1.1)
    for x in (-74, -58, -42, 42, 58, 74):
        b.append(f'<path d="M{x} -20 v7 M{x - 2} -17 h4" stroke="#2A2233" stroke-width="1.2"/>')
    tower(-28, -45, 15, 4, 20)
    tower(13, -45, 15, 4, 20)
    wall(-13, -36, 26, 40, "#B9ADB4", 4.4)
    b.append(f'<path d="M-9 4 V-11 a9 10 0 0 1 18 0 V4 Z" fill="#FFCF5A" {line}/>')
    b.append('<path d="M-6 4 V-17 M-2 4 V-20 M2 4 V-20 M6 4 V-17 M-9 -10 H9 M-9 -4 H9" stroke="#3A2A20" stroke-width="1.1"/>')
    b.append('<g fill="#FFC52E" stroke="#5C3A10" stroke-width=".5"><polygon points="0,-34.5 -2.7,-30 2.7,-30"/><polygon points="-2.7,-30 -5.4,-25.5 0,-25.5"/><polygon points="2.7,-30 0,-25.5 5.4,-25.5"/></g>')
    for x in (-20.5, 20.5):
        window(x, -31, .95)
        window(x, -17, .95)
    b.append('<path d="M-9 4 Q-16 12 -4 18 Q14 25 -2 36 L26 36 Q30 24 12 16 Q4 11 9 4 Z" fill="#CDAE86" opacity=".95"/><path d="M-6 9 Q-6 13 4 18 M8 26 Q8 30 4 34" stroke="#9C7C5C" stroke-width=".8" fill="none"/>')
    for x in (-13, 13):                                        # torches at the gate
        b.append(f'<circle cx="{x}" cy="-12" r="7" fill="url(#glow)"/><path d="M{x} -6 v-5" stroke="#3A2A20" stroke-width="1.3"/><path d="M{x} -11 q-2.6 -2.4 0 -6 q2.6 3.6 0 6 Z" fill="#F58A1F"/>')
    return "".join(b)


def landscape():
    """Two-page night-to-dawn scene for the story (760 x 290)."""
    r = random.Random(11)
    b = ['<defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1D3A78"/><stop offset=".3" stop-color="#4672B4"/><stop offset=".55" stop-color="#9DB4D8"/><stop offset=".75" stop-color="#F0C3A6"/><stop offset="1" stop-color="#E7A98B"/></linearGradient>'
         '<linearGradient id="far" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#8E8DB8"/><stop offset="1" stop-color="#C5A9BC"/></linearGradient>'
         '<linearGradient id="rock" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#B98B7C"/><stop offset="1" stop-color="#8B6A72"/></linearGradient>'
         '<linearGradient id="hill" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#7C7A66"/><stop offset="1" stop-color="#4C5E4C"/></linearGradient>'
         '<linearGradient id="stone" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#8B8093"/><stop offset=".65" stop-color="#C9BCC0"/><stop offset="1" stop-color="#E2D2C6"/></linearGradient>'
         '<linearGradient id="stoneB" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#756C82"/><stop offset="1" stop-color="#B5A8B2"/></linearGradient>'
         '<linearGradient id="roof" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#7A2A33"/><stop offset="1" stop-color="#C9524A"/></linearGradient>'
         '<linearGradient id="field" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#7E9563"/><stop offset="1" stop-color="#4B6B4B"/></linearGradient>'
         '<linearGradient id="water" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#F1C9A8"/><stop offset="1" stop-color="#5E86BE"/></linearGradient>'
         '<radialGradient id="glow"><stop offset="0" stop-color="#FFE9A0" stop-opacity=".95"/><stop offset="1" stop-color="#FFE9A0" stop-opacity="0"/></radialGradient></defs>',
         '<rect width="760" height="290" fill="url(#sky)"/>']
    for _ in range(110):
        y = r.uniform(2, 96)
        b.append(f'<circle cx="{r.uniform(0, 760):.0f}" cy="{y:.0f}" r="{r.uniform(.3, 1.1):.1f}" fill="#fff" opacity="{max(.15, .95 - y / 110):.2f}"/>')
    # moon
    b.append('<circle cx="300" cy="21" r="38" fill="url(#glow)" opacity=".55"/><path d="M300 5 a15 15 0 1 0 14 21 a12.5 12.5 0 0 1 -14 -21 Z" fill="#FFF3C4"/>')

    def cloud(x, y, k, op):
        return (f'<g transform="translate({x} {y}) scale({k})" fill="#F6E3DC" opacity="{op}"><ellipse cx="0" cy="0" rx="34" ry="4.5"/>'
                '<ellipse cx="-10" cy="-4" rx="13" ry="6"/><ellipse cx="7" cy="-6" rx="15" ry="8"/><ellipse cx="22" cy="-2" rx="11" ry="5"/></g>')
    for x, y, k, op in ((60, 84, 1.1, .5), (376, 40, .8, .35), (352, 92, 1.2, .5), (470, 70, 1, .4), (548, 26, .8, .3), (724, 58, 1, .45)):
        b.append(cloud(x, y, k, op))

    def mountains(base, lo, hi, step, fill, shade, snow, seed):
        q = random.Random(seed)
        out, x = [], -30
        while x < 780:
            w, h = q.uniform(step * .8, step * 1.5), q.uniform(lo, hi)
            cx, top = x + w / 2 + q.uniform(-6, 6), base - h
            out.append(f'<polygon points="{x - 14:.0f},290 {x - 14:.0f},{base} {x + w * .22:.0f},{base - h * .5:.0f} {cx:.0f},{top:.0f} {x + w * .74:.0f},{base - h * .55:.0f} {x + w + 14:.0f},{base} {x + w + 14:.0f},290" fill="{fill}"/>')
            out.append(f'<polygon points="{cx:.0f},{top:.0f} {cx - w * .05:.0f},{top + h * .4:.0f} {cx + w * .04:.0f},{top + h * .62:.0f} {cx - w * .08:.0f},{base} {x + w + 14:.0f},{base} {x + w * .74:.0f},{base - h * .55:.0f}" fill="{shade}" opacity=".45"/>')
            if snow:
                out.append(f'<polygon points="{cx:.0f},{top:.0f} {cx - w * .1:.0f},{top + h * .2:.0f} {cx - w * .04:.0f},{top + h * .17:.0f} {cx:.0f},{top + h * .27:.0f} {cx + w * .04:.0f},{top + h * .18:.0f} {cx + w * .1:.0f},{top + h * .22:.0f}" fill="#FBF1EE" opacity=".9"/>')
            x += w * .72
        return "".join(out)
    b.append(mountains(176, 46, 84, 92, "url(#far)", "#6E6C9E", True, 5))
    b.append('<rect x="0" y="150" width="760" height="34" fill="#F3D6C6" opacity=".28"/>')
    b.append(mountains(206, 30, 58, 70, "url(#rock)", "#5E4456", False, 9))
    b.append('<rect x="0" y="190" width="760" height="26" fill="#F3D6C6" opacity=".22"/>')

    def pines(y, n, lo, hi, fill, seed, x0=-5, x1=765):
        q = random.Random(seed)
        out = []
        for _ in range(n):
            x, h = q.uniform(x0, x1), q.uniform(lo, hi)
            yy = y + q.uniform(-3, 3)
            w = h * .3
            out.append(f'<path d="M{x:.1f} {yy - h:.1f} l{w * .55:.1f} {h * .36:.1f} h{-w * .2:.1f} l{w * .45:.1f} {h * .3:.1f} h{-w * .2:.1f} l{w * .4:.1f} {h * .34:.1f} h{-w * 2:.1f} l{w * .4:.1f} {-h * .34:.1f} h{-w * .2:.1f} l{w * .45:.1f} {-h * .3:.1f} h{-w * .2:.1f} Z" fill="{fill}"/>')
        return f'<g>{"".join(out)}</g>'
    b.append('<path d="M0 222 Q90 206 190 214 T400 212 T600 216 T760 208 V290 H0 Z" fill="#6F8468"/>')
    b.append(pines(222, 120, 9, 17, "#4A6656", 4))
    # the lamp shining over the valley
    b.append('<circle cx="640" cy="92" r="80" fill="url(#glow)"/>')
    for k in range(12):
        a = k * math.pi / 6
        b.append(f'<path d="M{640 + 40 * math.cos(a):.0f} {90 + 40 * math.sin(a):.0f} L{640 + 54 * math.cos(a):.0f} {90 + 54 * math.sin(a):.0f}" stroke="#FFE9A0" stroke-width="1.6" stroke-linecap="round" opacity=".8"/>')
    b.append('<g fill="#FFD04A" stroke="#7A4B12" stroke-width="1.4" stroke-linejoin="round"><polygon points="640,58 625,84 655,84"/><polygon points="625,84 610,110 640,110"/><polygon points="655,84 640,110 670,110"/></g>')
    # fields, river and castle
    b.append('<path d="M0 246 Q120 226 260 238 T520 234 T760 240 V290 H0 Z" fill="url(#field)"/>')
    b.append('<path d="M760 236 Q690 238 640 246 Q560 256 500 252 Q430 248 392 262 Q350 276 330 290 H424 Q452 270 520 268 Q610 270 680 258 Q720 252 760 252 Z" fill="url(#water)"/>')
    for x, y in ((420, 268), (446, 262), (508, 260), (560, 262), (612, 257), (668, 250), (720, 245), (398, 278)):
        b.append(f'<path d="M{x} {y} h9 m4 2 h6" stroke="#fff" stroke-width=".8" opacity=".6"/>')
    b.append(f'<g transform="translate(190 264) scale(.84)">{castle()}</g>')
    b.append(pines(262, 26, 16, 28, "#2F5140", 6, -5, 62))
    b.append(pines(262, 14, 14, 24, "#2F5140", 12, 318, 372))
    # village by the river
    for x, y, k in ((452, 246, .85), (478, 242, .95), (505, 246, .8), (580, 246, .9), (606, 241, 1), (706, 236, .85), (733, 233, .95)):
        b.append(f'<g transform="translate({x} {y}) scale({k})" stroke="#2A2233" stroke-width=".7" stroke-linejoin="round"><rect x="-10" y="-9" width="20" height="14" fill="#E2C9A2"/><path d="M-10 -9 L0 5 M10 -9 L0 5 M-10 -2 H10" stroke="#7A4B2A"/>'
                 '<path d="M5 -14 v-8 h4 v11 Z" fill="#8B8093"/><polygon points="-13,-8 0,-20 13,-8" fill="#A8483C"/><rect x="-7" y="-6" width="4" height="4" fill="#FFDF7A"/><rect x="3" y="-6" width="4" height="4" fill="#FFDF7A"/></g>')
        b.append(f'<path d="M{x + 6 * k:.0f} {y - 23 * k:.0f} q4 -5 0 -9 q-4 -5 1 -10" fill="none" stroke="#F6E3DC" stroke-width="1.6" opacity=".5" stroke-linecap="round"/>')
    # dark foreground
    b.append(pines(284, 16, 26, 44, "#1F3A30", 15, -5, 48))
    b.append(pines(286, 12, 22, 36, "#1F3A30", 17, 716, 765))
    b.append('<path d="M0 278 Q60 268 130 277 T330 281 T540 280 T760 274 V290 H0 Z" fill="#27433A"/>')
    for _ in range(150):
        x = r.uniform(0, 760)
        b.append(f'<path d="M{x:.0f} {r.uniform(277, 283):.0f} q{r.uniform(-2, 2):.1f} -4 {r.uniform(-3, 3):.1f} -7" stroke="#1B332B" stroke-width="1" fill="none"/>')
    for x, y, k in ((306, 178, 1), (318, 172, .8), (328, 180, .7), (545, 118, .9), (556, 112, .7)):       # birds
        b.append(f'<path d="M{x} {y} q{3 * k} -3.4 {5 * k} 0 q{2 * k} -3.4 {5 * k} 0" fill="none" stroke="#2A2233" stroke-width="1" stroke-linecap="round"/>')
    return b


def landscape_page(right):
    return svg(380, 290, "".join(landscape()), f"{380 if right else 0} 0 380 290")


# --- The map (spans two pages, 760 x 290) ---------------------------------------------------------

T = 11
X0, Y0, COLS, ROWS = 214, 18, 48, 23
NODES = [("Plain colour", 3, 19), ("Breathing", 3, 11), ("Carousel", 3, 3), ("Chase", 11, 3), ("Comets", 11, 11),
         ("Spin", 11, 19), ("Sparkles", 20, 19), ("Fill", 20, 11), ("Lightning", 20, 3), ("Fire", 31, 3),
         ("Lost Woods", 31, 11), ("Sunrise", 42, 11)]


def world_map(right):
    r = random.Random(7)
    road = set()
    stops = [(c, w) for _, c, w in NODES] + [(42, 19)]
    for (c0, r0), (c1, r1) in zip(stops, stops[1:]):
        for c in range(min(c0, c1), max(c0, c1) + 1):
            for q in range(min(r0, r1), max(r0, r1) + 1):
                for dc in (-1, 0, 1):
                    for dr in (-1, 0, 1):
                        road.add((c + dc, q + dr))

    def kind(c, q):
        if (c, q) in road:
            return "sand"
        if c >= 37 and q < 8 or c >= 45:
            return "sea"
        if 14 <= c <= 17 and 6 <= q <= 15 or (23 <= c <= 27 and 8 <= q <= 15):
            return "sea"
        if 16 <= c <= 36 and q < 7:
            return "rock"
        if 27 < c < 38 and 8 <= q <= 16:
            return "wood"
        return "tree" if (c + q) % 2 == 0 or r.random() < .35 else "sand"
    b = ['<defs><g id="tr"><circle cx="5.5" cy="5" r="4.6" fill="#2E8B3A"/><circle cx="4" cy="4" r="1.4" fill="#8FD46A"/><rect x="4.6" y="8.6" width="1.8" height="2.4" fill="#7A4B1E"/></g>'
         '<g id="wd"><rect width="11.1" height="11.1" fill="#1F6E2E"/><circle cx="5.5" cy="5" r="4.6" fill="#2E8B3A"/><circle cx="4" cy="4" r="1.3" fill="#6FBF55"/></g>'
         '<g id="rk"><rect width="11.1" height="11.1" fill="#B2482A"/><path d="M0 11 L4 3 L7 7 L9 4 L11 11 Z" fill="#D7704A"/><path d="M4 3 L5.5 5 L4 7 Z" fill="#F0A37C"/></g>'
         '<g id="se"><rect width="11.1" height="11.1" fill="#3E7FD0"/><path d="M2 4 q1.7 -1.6 3.4 0 M5.6 8.4 q1.7 -1.6 3.4 0" stroke="#A9CDF3" stroke-width=".9" fill="none"/></g></defs>',
         f'<rect x="{X0 - 3}" y="{Y0 - 3}" width="{COLS * T + 6}" height="{ROWS * T + 6}" fill="{INK}"/>',
         f'<rect x="{X0}" y="{Y0}" width="{COLS * T}" height="{ROWS * T}" fill="#F3DDA6"/>']
    use = {"tree": "tr", "wood": "wd", "rock": "rk", "sea": "se"}
    for q in range(ROWS):
        for c in range(COLS):
            k = kind(c, q)
            if k != "sand":
                b.append(f'<use href="#{use[k]}" x="{X0 + c * T}" y="{Y0 + q * T}"/>')
    pos = [(X0 + (c + .5) * T, Y0 + (q + .5) * T) for c, q in stops]
    for (x0, y0), (x1, y1) in zip(pos, pos[1:]):
        b.append(f'<line x1="{x0}" y1="{y0}" x2="{x1}" y2="{y1}" stroke="#C8321F" stroke-width="2.4" stroke-dasharray="1 5" stroke-linecap="round"/>')
    for n, ((name, _, _), (x, y)) in enumerate(zip(NODES, pos)):
        fr = solid(GOLD) if n == 0 else sunrise(.6) if name == "Sunrise" else FRAMES[name][1]
        t = tile(fr, 26).replace("<svg ", f'<svg x="{x - 13}" y="{y - 17}" ', 1).replace('width="26pt" height="26pt"', 'width="26" height="26"')
        b.append(f'<rect x="{x - 14.4}" y="{y - 18.4}" width="28.8" height="28.8" fill="#fff"/>{t}')
        lab = name if n == 0 else f"{n}. {name}"
        w = len(lab) * 3.75 + 8
        b.append(f'<rect x="{x - w / 2:.1f}" y="{y + 12}" width="{w:.1f}" height="9.6" rx="2" fill="#fff" stroke="{INK}" stroke-width=".8"/>')
        b.append(f'<text x="{x}" y="{y + 19.2}" font-family="Noto Sans" font-weight="bold" font-size="6.4" text-anchor="middle" fill="{INK}">{lab}</text>')
    ex, ey = pos[-1]
    b.append(f'<rect x="{ex - 32}" y="{ey - 8}" width="64" height="19" rx="2" fill="#FFF3C4" stroke="{INK}" stroke-width=".9"/>')
    for i, s in enumerate(("Back to the", "plain colour")):
        b.append(f'<text x="{ex}" y="{ey - .5 + i * 7.8}" font-family="Noto Sans" font-weight="bold" font-size="6.4" text-anchor="middle" fill="{INK}">{s}</text>')
    return svg(380, 290, "".join(b), f"{380 if right else 0} 0 380 290")
