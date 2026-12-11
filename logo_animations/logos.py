"""Animations de logos néon (Instagram, TikTok, Spotify, Claude).

anim(brand, u, S) -> image RGB S×S (fond noir, à composer en mode « addition »)
u = temps local en secondes (0 → ~10 s).
Les logos sont redessinés à la main (formes simplifiées), à but de démonstration motion design.
"""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

FONT_DIR = "/usr/share/fonts/opentype/inter/"
_fc = {}


def font(name, size):
    k = (name, size)
    if k not in _fc:
        _fc[k] = ImageFont.truetype(FONT_DIR + name, size)
    return _fc[k]


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def ease(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def ease_out(x):
    x = clamp(x)
    return 1 - (1 - x) ** 3


def back_out(x):
    x = clamp(x)
    c = 1.9
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2


def lerp(a, b, t):
    return a + (b - a) * t


def mixc(c1, c2, t):
    return tuple(int(lerp(a, b, t)) for a, b in zip(c1, c2))


def grad_col(stops, t):
    t = clamp(t)
    n = len(stops) - 1
    i = min(int(t * n), n - 1)
    return mixc(stops[i], stops[i + 1], t * n - i)


IG = [(254, 218, 117), (250, 126, 30), (214, 41, 118), (150, 47, 191), (79, 91, 213)]
TT_C, TT_R = (37, 244, 238), (254, 44, 85)
SP = (30, 215, 96)
CL = (217, 119, 87)

BRANDS = {
    "instagram": dict(title="INSTAGRAM", word="Instagram", colors=IG,
                      banner=[(60, 40, 230), (190, 40, 220), (255, 40, 170)]),
    "tiktok": dict(title="TIKTOK", word="TikTok", colors=[TT_C, (255, 255, 255), TT_R],
                   banner=[(10, 200, 210), (20, 20, 30), (250, 40, 90)]),
    "spotify": dict(title="SPOTIFY", word="Spotify", colors=[(30, 200, 90), (20, 110, 50), (40, 170, 70)],
                    banner=[(10, 60, 30), (30, 215, 96), (10, 30, 20)]),
    "claude": dict(title="CLAUDE", word=None, colors=[(240, 160, 120), CL, (190, 80, 50)],
                   banner=[(60, 30, 20), (217, 119, 87), (250, 220, 190)]),
}


# ------------------------------------------------------------ chemins
def rrect_path(cx, cy, half, r, n=240):
    """Contour de carré arrondi, départ en haut à gauche, sens horaire."""
    pts = []
    L = 2 * (half - r)
    per = 4 * L + 2 * math.pi * r
    for i in range(n + 1):
        s = per * i / n
        # côtés : haut, coin HD, droite, coin BD, bas, coin BG, gauche, coin HG
        segs = [("l", (cx - half + r, cy - half), (1, 0)),
                ("a", (cx + half - r, cy - half + r), -90),
                ("l", (cx + half, cy - half + r), (0, 1)),
                ("a", (cx + half - r, cy + half - r), 0),
                ("l", (cx + half - r, cy + half), (-1, 0)),
                ("a", (cx - half + r, cy + half - r), 90),
                ("l", (cx - half, cy + half - r), (0, -1)),
                ("a", (cx - half + r, cy - half + r), 180)]
        for kind, p, v in segs:
            seglen = L if kind == "l" else math.pi * r / 2
            if s <= seglen + 1e-9:
                if kind == "l":
                    pts.append((p[0] + v[0] * s, p[1] + v[1] * s))
                else:
                    a = math.radians(v + 90 * s / seglen)
                    pts.append((p[0] + r * math.cos(a), p[1] + r * math.sin(a)))
                break
            s -= seglen
    return pts


def circle_path(cx, cy, r, a0=-90, n=160, cw=True):
    sg = 1 if cw else -1
    return [(cx + r * math.cos(math.radians(a0 + sg * 360 * i / n)),
             cy + r * math.sin(math.radians(a0 + sg * 360 * i / n))) for i in range(n + 1)]


def arc_path(cx, cy, r, a0, a1, n=80):
    return [(cx + r * math.cos(math.radians(lerp(a0, a1, i / n))),
             cy + r * math.sin(math.radians(lerp(a0, a1, i / n)))) for i in range(n + 1)]


def draw_path(d, pts, frac, width, colfn, alpha=255):
    """Trace une portion (0..1) du chemin, couleur par point, extrémités arrondies."""
    if frac <= 0:
        return
    n = max(1, int(round(frac * (len(pts) - 1))))
    w = max(1, int(width))
    for i in range(n):
        c = colfn(i / (len(pts) - 1), pts[i]) + (alpha,)
        d.line([pts[i], pts[i + 1]], fill=c, width=w)
        x, y = pts[i + 1]
        d.ellipse([x - w / 2, y - w / 2, x + w / 2, y + w / 2], fill=c)
    x, y = pts[0]
    c = colfn(0, pts[0]) + (alpha,)
    d.ellipse([x - w / 2, y - w / 2, x + w / 2, y + w / 2], fill=c)


def glow(layer, S, strength=1.0):
    """Lueur néon : flou large + flou serré, additionnés."""
    small = layer.resize((S // 4, S // 4), Image.BILINEAR)
    g1 = np.asarray(small.filter(ImageFilter.GaussianBlur(S * 0.03)).resize((S, S), Image.BILINEAR), np.float32)
    g2 = np.asarray(layer.filter(ImageFilter.GaussianBlur(S * 0.006)), np.float32)
    base = np.asarray(layer, np.float32)
    out = base + strength * (2.2 * g1 + 1.0 * g2)
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


BLOBS = []


def light_blob(d, cx, cy, r, col, a):
    """Lumière d'ambiance : stockée puis ajoutée très floue après la lueur."""
    BLOBS.append((cx, cy, r, col, a))


def add_blobs(img, S):
    if not BLOBS:
        return img
    q = 8
    sm = Image.new("RGB", (S // q, S // q))
    d = ImageDraw.Draw(sm, "RGBA")
    for cx, cy, r, col, a in BLOBS:
        d.ellipse([(cx - r) / q, (cy - r) / q, (cx + r) / q, (cy + r) / q], fill=col + (int(a),))
    BLOBS.clear()
    sm = sm.filter(ImageFilter.GaussianBlur(S / q * 0.09)).resize((S, S), Image.BICUBIC)
    out = np.asarray(img, np.float32) + 0.9 * np.asarray(sm, np.float32)
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


# ------------------------------------------------------------ icônes
def ig_icon(d, cx, cy, size, p_sq, p_ci, p_dot, white=0.0, width=None, filled=False):
    half = size / 2
    w = width or size * 0.085
    if filled:
        # fond dégradé
        g = Image.new("RGB", (int(size), int(size)))
        gd = ImageDraw.Draw(g)
        for i in range(int(size) * 2):
            gd.line([(i, 0), (i - size, size)], fill=grad_col(IG[::-1], 1 - i / (2 * size)), width=2)
        m = Image.new("L", g.size, 0)
        ImageDraw.Draw(m).rounded_rectangle([0, 0, size - 1, size - 1], radius=size * 0.28, fill=255)
        d._image.paste(g, (int(cx - half), int(cy - half)), m)
        half *= 0.72
        w *= 0.8

    def col(t, p):
        g = clamp(((p[0] - (cx - half)) - (p[1] - (cy + half))) / (4 * half) * -1 + 1)
        return mixc(grad_col(IG, g), (255, 255, 255), white)
    draw_path(d, rrect_path(cx, cy, half, half * 0.42), p_sq, w, col)
    draw_path(d, circle_path(cx, cy, half * 0.42, a0=200), p_ci, w, col)
    if p_dot > 0:
        r = half * 0.1 * back_out(p_dot)
        x, y = cx + half * 0.55, cy - half * 0.55
        d.ellipse([x - r, y - r, x + r, y + r], fill=col(0, (x, y)) + (255,))


def tt_paths(cx, cy, s):
    stem = [(cx + 0.12 * s, cy - 0.40 * s), (cx + 0.12 * s, cy + 0.18 * s)]
    stem = [(lerp(stem[0][0], stem[1][0], i / 40), lerp(stem[0][1], stem[1][1], i / 40)) for i in range(41)]
    bowl = arc_path(cx - 0.08 * s, cy + 0.18 * s, 0.20 * s, 0, 330)
    flag = [(cx + 0.12 * s + 0.30 * s * (i / 40), cy - 0.40 * s + 0.22 * s * (i / 40) ** 1.6 - 0.05 * s * math.sin(math.pi * i / 40))
            for i in range(41)]
    return stem, bowl, flag


def tt_icon(d, cx, cy, size, p, split=1.0, jit=(0, 0), filled=False):
    if filled:
        d.rounded_rectangle([cx - size / 2, cy - size / 2, cx + size / 2, cy + size / 2], radius=size * 0.25, fill=(10, 10, 12, 255))
        size *= 0.75
    w = size * 0.11
    stem, bowl, flag = tt_paths(cx, cy, size)
    off = size * 0.045 * split
    for (dx, dy), c in [((-off + jit[0], -off), TT_C), ((off + jit[1], off), TT_R), ((0, 0), (255, 255, 255))]:
        f = lambda t, pt, c=c: c
        sh = lambda pts: [(x + dx, y + dy) for x, y in pts]
        draw_path(d, sh(stem), clamp(p / 0.35), w, f)
        draw_path(d, sh(bowl), clamp((p - 0.3) / 0.4), w, f)
        draw_path(d, sh(flag), clamp((p - 0.65) / 0.35), w, f)


def sp_icon(d, cx, cy, size, p_circle, p_arcs, bounce=(0, 0, 0), ring=True, filled=True):
    r = size / 2 * back_out(p_circle)
    if r > 1:
        if filled:
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=SP + (255,))
        else:
            draw_path(d, circle_path(cx, cy, r), 1, size * 0.06, lambda t, p: SP)
    arcs = [(0.60, 0.32, -0.10), (0.47, 0.25, 0.07), (0.35, 0.19, 0.22)]
    for i, (wd, h, yo) in enumerate(arcs):
        pa = clamp((p_arcs - i * 0.25) / 0.5)
        if pa <= 0:
            continue
        rr = size * wd
        ccy = cy + size * (yo + 0.62 * wd) + bounce[i]
        a0, a1 = 238, 302
        pts = arc_path(cx, ccy, rr, a0, a1)
        col = (12, 12, 12) if filled else SP
        draw_path(d, pts, pa, size * (0.085 - i * 0.012), lambda t, p, col=col: col)


def cl_icon(d, cx, cy, size, p, rot=0.0, spread=1.0, col=CL, n=12):
    """Étoile à branches effilées (pictogramme générique)."""
    for i in range(n):
        pr = clamp((p - i / n * 0.6) / 0.4)
        if pr <= 0:
            continue
        a = math.radians(i * 360 / n + rot)
        ln = size / 2 * (0.78 + 0.22 * ((i * 7) % 3) / 2) * ease_out(pr) * spread
        w = size * 0.11
        x1, y1 = cx + ln * math.cos(a), cy + ln * math.sin(a)
        nx, ny = -math.sin(a), math.cos(a)
        r0 = size * 0.05
        d.polygon([(cx + nx * w / 2, cy + ny * w / 2), (x1 + nx * w * 0.22, y1 + ny * w * 0.22),
                   (x1 - nx * w * 0.22, y1 - ny * w * 0.22), (cx - nx * w / 2, cy - ny * w / 2)], fill=col + (255,))
        d.ellipse([x1 - w * 0.22, y1 - w * 0.22, x1 + w * 0.22, y1 + w * 0.22], fill=col + (255,))
        d.ellipse([cx - r0, cy - r0, cx + r0, cy + r0], fill=col + (255,))


# ------------------------------------------------------------ séquences
def bars_and_word(d, layer, S, u, brand, t0):
    """Barres → trait lumineux qui révèle le nom (commun à IG / TikTok / Spotify)."""
    cfg = BRANDS[brand]
    cx, cy = S / 2, S / 2
    v = u - t0
    cols = cfg["colors"]
    fw = font("Inter-Bold.otf", int(S * 0.15))
    word = cfg["word"]
    tw = d.textlength(word, font=fw)
    # 0–0.4 : deux barres verticales ; 0.4–0.9 : rotation à l'horizontale et écartement
    if v < 1.3:
        ang = 90 * (1 - ease((v - 0.4) / 0.5))
        sep = lerp(S * 0.18, tw / 2, ease((v - 0.4) / 0.6))
        ln = S * 0.09
        a = 1 - ease((v - 1.0) / 0.3)
        for sgn in (-1, 1):
            bx = cx + sgn * sep
            dx, dy = ln / 2 * math.cos(math.radians(ang)), ln / 2 * math.sin(math.radians(ang))
            d.line([(bx - dx, cy - dy), (bx + dx, cy + dy)], fill=(255, 255, 255, int(255 * a)), width=int(S * 0.022))
    # 0.9–2.4 : trait lumineux de gauche à droite qui révèle le texte
    if v > 0.9:
        prog = ease((v - 0.9) / 1.4)
        x0 = cx - tw / 2
        sx = lerp(x0 - S * 0.05, x0 + tw + S * 0.05, prog)
        txt = Image.new("L", (S, S), 0)
        ImageDraw.Draw(txt).text((cx, cy), word, font=fw, anchor="mm", fill=255)
        mask = Image.new("L", (S, S), 0)
        ImageDraw.Draw(mask).rectangle([0, 0, sx, S], fill=255)
        wc = mixc(cols[len(cols) // 2], (255, 255, 255), ease((v - 2.0) / 1.2))
        layer.paste(Image.new("RGB", (S, S), wc), (0, 0), Image.fromarray(np.minimum(np.asarray(txt), np.asarray(mask))))
        if prog < 1:
            for i in range(14):
                tx = sx - i * S * 0.012
                a = int(255 * (1 - i / 14))
                c = grad_col(cols, i / 14)
                d.ellipse([tx - S * 0.012, cy - S * 0.05, tx + S * 0.012, cy + S * 0.05], fill=c + (a,))
    return tw


def anim(brand, u, S):
    layer = Image.new("RGB", (S, S), (0, 0, 0))
    d = ImageDraw.Draw(layer, "RGBA")
    d._image = layer
    cx, cy = S / 2, S / 2
    size = S * 0.36
    cfg = BRANDS[brand]
    cols = cfg["colors"]
    strength = 1.0

    if brand == "claude":
        # 0–2.4 branches qui poussent ; 2.4–4 rotation + pulsation ; 4–4.8 implosion ;
        # 4.8–5.6 explosion ; 5.6–10 logo final qui respire (sans nom écrit)
        rot = 40 * ease_out(u / 4) + 15 * ease((u - 5.0) / 3)
        if u < 4.0:
            p, spread = clamp(u / 2.4), 1.0 + 0.05 * math.sin(u * 4) * ease((u - 2.4) / 0.5)
        elif u < 4.8:
            p, spread = 1, lerp(1, 0.08, ease((u - 4.0) / 0.8))
        else:
            p, spread = 1, back_out((u - 4.8) / 0.8) * (1 + 0.03 * math.sin(u * 3))
        # halos de lumière derrière
        for i, c in enumerate(cols):
            a = math.radians(u * 50 + i * 120)
            light_blob(d, cx + S * 0.12 * math.cos(a), cy + S * 0.12 * math.sin(a), S * 0.2, c, 150 * ease(u / 1.5))
        if 4.6 < u < 6.0:  # particules de l'explosion
            q = ease_out((u - 4.8) / 1.2)
            for i in range(28):
                a = math.radians(i * 360 / 28 + i * 7)
                r = S * (0.1 + 0.4 * q) * (0.7 + 0.3 * ((i * 13) % 5) / 4)
                pr = S * 0.008 * (1 - q)
                x, y = cx + r * math.cos(a), cy + r * math.sin(a)
                d.ellipse([x - pr, y - pr, x + pr, y + pr], fill=(255, 210, 180, 255))
        white = 0.35 * ease((u - 6) / 1.5)
        cl_icon(d, cx, cy, size * 1.15, p, rot, spread, mixc(CL, (255, 235, 220), white))
        strength = 1.0 + 0.6 * math.exp(-((u - 4.9) ** 2) / 0.05)
        return add_blobs(glow(layer, S, strength), S)

    # --- 0–4 s : construction de l'icône
    t_word = 4.0
    if u < t_word + 0.4:
        a_fade = 1 - ease((u - t_word) / 0.4)
        sc = lerp(1, 0.55, ease((u - t_word) / 0.4))
        sz = size * sc
        # halos colorés qui tournent derrière
        for i, c in enumerate(cols[:3]):
            a = math.radians(u * 70 + i * 120)
            light_blob(d, cx + S * 0.13 * math.cos(a), cy + S * 0.13 * math.sin(a), S * 0.2, c, 150 * ease(u / 1.2) * a_fade)
        if brand == "instagram":
            ig_icon(d, cx, cy, sz, ease(u / 1.6), ease((u - 1.0) / 1.0), clamp((u - 1.9) / 0.35),
                    white=0.45 * ease((u - 2.2) / 1.2))
        elif brand == "tiktok":
            jit = (0, 0)
            if 2.2 < u < 4 and int(u * 10) % 7 == 0:
                jit = (S * 0.02, -S * 0.02)
            split = back_out((u - 1.6) / 0.6) if u > 1.6 else 0
            tt_icon(d, cx, cy, sz * 1.1, ease(u / 1.6), split, jit)
        elif brand == "spotify":
            beat = 60 / 120
            b = [S * 0.01 * math.sin((u - 2.2) / beat * math.pi * 2 + i) * ease((u - 2.2) / 0.3) for i in range(3)]
            sp_icon(d, cx, cy, sz * 1.1, clamp(u / 0.8), clamp((u - 0.8) / 1.4), b)
        if a_fade < 1:  # fondu vers le noir pour les barres
            arr = np.asarray(layer, np.float32) * a_fade
            layer = Image.fromarray(arr.astype(np.uint8))
            d = ImageDraw.Draw(layer, "RGBA")
            d._image = layer
        strength = 1.0 + 0.5 * math.exp(-((u - 2.0) ** 2) / 0.08)
    # --- 4–7.5 s : barres puis nom
    if t_word <= u < 7.6:
        bars_and_word(d, layer, S, u, brand, t_word)
    # --- 7.5–10 s : signature finale (petite icône + nom)
    if u >= 7.6:
        v = u - 7.6
        q = ease(v / 0.6)
        fw = font("Inter-Bold.otf", int(S * lerp(0.15, 0.11, q)))
        ty = lerp(cy, cy + S * 0.12, q)
        d.text((cx, ty), cfg["word"], font=fw, anchor="mm", fill=(255, 255, 255))
        isz = S * 0.2 * back_out((v - 0.2) / 0.5)
        iy = cy - S * 0.1
        if isz > 2:
            if brand == "instagram":
                ig_icon(d, cx, iy, isz, 1, 1, 1, white=1.0, filled=True)
            elif brand == "tiktok":
                tt_icon(d, cx, iy, isz, 1, 1, filled=True)
            elif brand == "spotify":
                sp_icon(d, cx, iy, isz, 1, 1)
        strength = 0.6
    if brand == "spotify":
        strength *= 0.25
    elif brand == "tiktok":
        strength *= 0.6
    return add_blobs(glow(layer, S, strength), S)
