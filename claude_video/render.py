"""Vidéo verticale 1080x1920 « Claude par Anthropic » dans le style
« écran de portable filmé sous lumière bleue ».

Usage : python render.py <sortie_video_muette.mp4>
Les images sont générées avec Pillow/numpy et envoyées à ffmpeg.
"""
import math
import random
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS, DUR = 1080, 1920, 30, 37.3
SW, SH = 1080, 760            # zone écran visible
SY = 330                      # haut de l'écran dans l'image
SS = 2                        # sur-échantillonnage pour l'anticrénelage

CORAL = (217, 119, 87)
CREAM = (240, 238, 230)
INK = (20, 20, 19)

F = "/usr/share/fonts/"
INTER = F + "opentype/inter/Inter-%s.otf"
SERIF = F + "truetype/crosextra/Caladea-Regular.ttf"
MONO = F + "truetype/jetbrains-mono/JetBrainsMono-Regular.ttf"
_fc = {}


def font(path, size):
    k = (path, size)
    if k not in _fc:
        _fc[k] = ImageFont.truetype(path, size)
    return _fc[k]


def inter(w, s):
    return font(INTER % w, s)


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def ease(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def ease_out(x):
    x = clamp(x)
    return 1 - (1 - x) ** 3


def lerp(a, b, t):
    return a + (b - a) * t


def mix(c1, c2, t):
    return tuple(int(lerp(a, b, t)) for a, b in zip(c1, c2))


def text_c(d, xy, s, f, fill, anchor="mm"):
    d.text(xy, s, font=f, fill=fill, anchor=anchor)


# --------------------------------------------------------------- fonds
def grad(w, h, top, bottom):
    t = np.linspace(0, 1, h)[:, None, None]
    a = np.array(top, float)[None, None, :]
    b = np.array(bottom, float)[None, None, :]
    return np.repeat(a + (b - a) * t, w, axis=1)


def make_landscape():
    """Ciel + mer + plage (scène prompt)."""
    img = grad(SW, SH, (236, 226, 210), (196, 220, 232))
    y = np.arange(SH)[:, None]
    x = np.arange(SW)[None, :]
    horizon = 420 + 20 * np.sin(x / 140.0)
    sea = (y > horizon)
    seacol = np.array([70, 150, 175], float)
    img[sea[..., None].repeat(3, 2)] = 0
    img += sea[..., None] * (seacol + (y - 420)[..., None] * np.array([0.2, 0.05, -0.05]))
    beach = y > (600 - 60 * np.sin(x / 300.0 + 1) - 0.08 * x)
    img = np.where(beach[..., None], np.array([226, 196, 150], float), img)
    a = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
    return a.filter(ImageFilter.GaussianBlur(6))


def make_forest():
    rnd = random.Random(3)
    img = Image.fromarray(grad(SW, SH, (226, 232, 224), (120, 150, 120)).astype(np.uint8))
    for layer, (col, base, n) in enumerate([((150, 175, 150), 420, 26),
                                            ((90, 125, 95), 520, 20),
                                            ((45, 80, 55), 640, 16)]):
        d = ImageDraw.Draw(img)
        for _ in range(n):
            x = rnd.randint(-40, SW + 40)
            h = rnd.randint(220, 420) + layer * 60
            wdt = h * 0.32
            for k in range(6):
                yy = base - h + k * h / 6
                d.polygon([(x, yy), (x - wdt * (k + 1) / 6, yy + h / 3), (x + wdt * (k + 1) / 6, yy + h / 3)], fill=col)
            d.rectangle([x - 6, base - 10, x + 6, SH], fill=col)
        img = img.filter(ImageFilter.GaussianBlur(2.5 - layer))
    return img


def make_field():
    """Ciel bleu + champ de fleurs (scène « Un seul endroit »)."""
    rnd = random.Random(7)
    img = Image.fromarray(grad(SW, SH, (70, 120, 200), (190, 210, 235)).astype(np.uint8))
    d = ImageDraw.Draw(img, "RGBA")
    for _ in range(14):  # nuages
        x, y = rnd.randint(0, SW), rnd.randint(40, 330)
        for _ in range(6):
            r = rnd.randint(30, 70)
            ox, oy = rnd.randint(-80, 80), rnd.randint(-20, 20)
            d.ellipse([x + ox - r * 1.8, y + oy - r * 0.6, x + ox + r * 1.8, y + oy + r * 0.6], fill=(255, 255, 255, 40))
    img = img.filter(ImageFilter.GaussianBlur(10))
    d = ImageDraw.Draw(img, "RGBA")
    d.rectangle([0, 520, SW, SH], fill=(120, 110, 40, 255))
    for _ in range(900):
        x, y = rnd.randint(0, SW), rnd.randint(470, SH)
        r = rnd.randint(4, 11) * (0.6 + (y - 470) / 400)
        c = rnd.choice([(250, 240, 230), (240, 200, 170), (200, 170, 60), (170, 140, 50), (255, 225, 205)])
        d.line([(x, y), (x + rnd.randint(-6, 6), y + 40)], fill=(80, 90, 40, 200), width=2)
        d.ellipse([x - r, y - r, x + r, y + r], fill=c + (230,))
    return img


# ------------------------------------------------------------- portable
def make_room():
    """Mur bleu + clavier, image fixe un peu plus grande (pour le tremblé)."""
    PW, PH = W + 60, H + 60
    room = np.zeros((PH, PW, 3), float)
    y = np.arange(PH)[:, None]
    x = np.arange(PW)[None, :]
    glow = np.exp(-((x - PW / 2) ** 2) / (2 * 520 ** 2)) * np.exp(-((y - 120) ** 2) / (2 * 260 ** 2))
    base = np.clip(1 - y / 420, 0, 1)
    room[..., 0] = 10 + 30 * glow
    room[..., 1] = 20 + 120 * glow + 40 * base
    room[..., 2] = 120 + 135 * np.clip(glow + base * 0.7, 0, 1)
    img = Image.fromarray(np.clip(room, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(img)
    ox, oy = 30, 30
    # coque + charnière
    d.rectangle([0, oy + SY - 44, PW, oy + SY + SH + 70], fill=(14, 14, 18))
    d.rectangle([0, oy + SY + SH + 70, PW, oy + SY + SH + 100], fill=(40, 40, 48))
    # repose-mains / clavier
    top = oy + SY + SH + 100
    d.rectangle([0, top, PW, PH], fill=(28, 30, 44))
    rows = ["`1234567890-=", "QWERTYUIOP[]", "ASDFGHJKL;'", "ZXCVBNM,./", "    "]
    kf = font(INTER % "Medium", 20)
    kw, gap = 74, 8
    for r, row in enumerate(rows):
        ky = top + 40 + r * (kw + gap)
        n = len(row) if r < 4 else 1
        start = ox + 20 + r * 22
        for i in range(n):
            kx = start + i * (kw + gap)
            wkey = kw if r < 4 else kw * 6
            if r == 4:
                kx = PW / 2 - wkey / 2
            d.rounded_rectangle([kx, ky, kx + wkey, ky + kw], radius=8, fill=(12, 12, 16))
            if r < 4:
                d.text((kx + wkey / 2, ky + kw / 2), row[i], font=kf, fill=(150, 150, 170), anchor="mm")
    # étiquette « video » en haut
    lf = inter("SemiBold", 64)
    d.rounded_rectangle([PW / 2 - 130, oy + 40, PW / 2 + 130, oy + 160], radius=26, fill=(255, 255, 255))
    d.text((PW / 2, oy + 98), "video", font=lf, fill=(0, 0, 0), anchor="mm")
    return img


DOCK_COLS = [(255, 95, 87), (255, 189, 46), (40, 200, 64), (10, 132, 255), (191, 90, 242), (255, 55, 95),
             (100, 210, 255), (255, 159, 10), (48, 209, 88), (94, 92, 230), (255, 214, 10), (172, 142, 104),
             (255, 69, 58), (50, 173, 230), (142, 142, 147)]


def decorate_screen(img):
    """Barre de menus + dock macOS par-dessus le contenu."""
    d = ImageDraw.Draw(img, "RGBA")
    d.rectangle([0, 0, SW, 26], fill=(20, 20, 22, 170))
    sf = inter("Medium", 15)
    for i, s in enumerate(["Lecteur", "Fichier", "Présentation", "Fenêtre", "Aide"]):
        d.text((60 + i * 110, 13), s, font=sf, fill=(235, 235, 235, 230), anchor="lm")
    d.text((SW - 40, 13), "jeu. 11 déc.  15:20", font=sf, fill=(235, 235, 235, 230), anchor="rm")
    n, s = len(DOCK_COLS), 50
    dw = n * (s + 10) + 20
    x0 = SW / 2 - dw / 2
    d.rounded_rectangle([x0, SH - 74, x0 + dw, SH - 6], radius=20, fill=(230, 220, 215, 150))
    for i, c in enumerate(DOCK_COLS):
        x = x0 + 20 + i * (s + 10)
        d.rounded_rectangle([x, SH - 66, x + s, SH - 16], radius=12, fill=c + (255,))
    return img


# ---------------------------------------------------------------- scènes
class Canvas:
    def __init__(self, bg):
        self.img = Image.new("RGB", (SW * SS, SH * SS), bg)
        self.d = ImageDraw.Draw(self.img, "RGBA")

    def done(self):
        return self.img.resize((SW, SH), Image.LANCZOS)


def branch_paths():
    rnd = random.Random(11)
    paths = []
    for i in range(11):
        ang = lerp(-0.55, 0.55, i / 10) + rnd.uniform(-0.05, 0.05)
        paths.append((ang, rnd.uniform(0.6, 1.0), rnd.uniform(0, 6.28)))
    return paths


PATHS = branch_paths()
NODES = [(1, "12 nouveaux messages", "boîte de réception", "✉"),
         (3, "recherche_finale_v4.pdf", "28 pages", "▤"),
         (6, "app.py", "312 lignes", "</>"),
         (8, "idées_vidéo.txt", "brouillon", "✎"),
         (10, "données_ventes.csv", "4 812 lignes", "▦")]


def curve_point(p, u, spread):
    ang, amp, ph = p
    cx, cy = 200, SH * 0.45
    x = cx + u * 780
    y = cy + math.sin(ang) * u * 560 * spread + amp * 30 * math.sin(u * 7 + ph) * u
    return x, y


def scene_lines(t):
    """0 – 9 s : trait lumineux, onde, éventail de branches, fichiers."""
    c = Canvas((24, 26, 34))
    d = c.d
    k = SS
    cy = SH * 0.45
    # trait horizontal
    if t < 2.4:
        a = 1 - ease((t - 2.0) / 0.4)
        d.line([(0, cy * k), (SW * k, cy * k)], fill=(200, 205, 220, int(120 * a)), width=2 * k)
        d.line([(0, (cy + 10) * k), (SW * k, (cy + 10) * k)], fill=(200, 205, 220, int(60 * a)), width=1 * k)
        sx = lerp(-50, 600, ease(t / 2.2))
        d.line([(sx * k, (cy + 12) * k), ((sx + 14) * k, (cy - 10) * k)], fill=(255, 255, 255, int(255 * a)), width=4 * k)
    if t >= 2.0:
        g = ease((t - 2.0) / 1.6)            # apparition des branches
        spread = ease((t - 2.4) / 2.2)
        # onde d'entrée
        pts = []
        for i in range(60):
            x = lerp(0, 200, i / 59)
            env = math.sin(math.pi * i / 59)
            pts.append((x * k, (cy + 40 * env * math.sin(i / 59 * 12 - t * 6) * g) * k))
        d.line(pts, fill=(235, 235, 245, int(230 * g)), width=3 * k)
        for p in PATHS:
            n = 50
            pts = [tuple(v * k for v in curve_point(p, u * g, spread)) for u in np.linspace(0, 1, n)]
            d.line(pts, fill=(235, 235, 245, int(200 * g)), width=2 * k)
        # lueur corail au point de départ
        for r, a in [(60, 40), (30, 90), (12, 255)]:
            d.ellipse([(200 - r) * k, (cy - r) * k, (200 + r) * k, (cy + r) * k], fill=CORAL + (int(a * g),))
        # fichiers en bout de branche
        if t > 4.4:
            for j, (pi, title, sub, ic) in enumerate(NODES):
                a = ease((t - 4.4 - j * 0.45) / 0.5)
                if a <= 0:
                    continue
                x, y = curve_point(PATHS[pi], 0.5, spread)
                d.ellipse([(x - 6) * k, (y - 6) * k, (x + 6) * k, (y + 6) * k], fill=(255, 255, 255, int(255 * a)))
                bx, by = x - 20, y - 70
                d.rounded_rectangle([bx * k, by * k, (bx + 46) * k, (by + 40) * k], radius=8 * k,
                                    outline=(255, 255, 255, int(255 * a)), width=2 * k)
                d.text(((bx + 23) * k, (by + 20) * k), ic, font=font(F + "truetype/dejavu/DejaVuSans.ttf", 22 * k),
                       fill=(255, 255, 255, int(255 * a)), anchor="mm")
                d.text(((bx + 56) * k, (by + 12) * k), title, font=inter("SemiBold", 20 * k), fill=(255, 255, 255, int(255 * a)), anchor="lm")
                d.text(((bx + 56) * k, (by + 32) * k), sub, font=inter("Regular", 15 * k), fill=(170, 175, 190, int(255 * a)), anchor="lm")
    img = c.done()
    # tout converge vers le centre et fondu au blanc à la fin
    if t > 8.6:
        f = ease((t - 8.6) / 0.5)
        img = Image.blend(img, Image.new("RGB", (SW, SH), (255, 250, 245)), f)
    return img


def scene_ring(t):
    """9 – 10.4 s : anneau corail qui s'ouvre."""
    t0 = t - 9.0
    c = Canvas(CREAM)
    d, k = c.d, SS
    r = lerp(30, 520, ease(t0 / 1.4))
    th = lerp(24, 110, ease(t0 / 1.4))
    cx, cy = SW / 2, SH / 2
    for i in range(14):
        rr = r - i * th / 14
        col = mix((40, 30, 30), CORAL, i / 13)
        d.ellipse([(cx - rr) * k, (cy - rr) * k, (cx + rr) * k, (cy + rr) * k], outline=col + (255,), width=int(th / 14 * k) + 1)
    if t0 < 0.8:
        text_c(d, (cx * k, cy * k), "connexion", inter("Medium", 22 * k), (90, 80, 75, int(255 * (1 - t0 / 0.8))))
    img = c.done().filter(ImageFilter.GaussianBlur(lerp(1.5, 0, t0)))
    if t0 > 1.15:
        img = Image.blend(img, Image.new("RGB", (SW, SH), CREAM), ease((t0 - 1.15) / 0.25))
    return img


def scene_title(t):
    """10.4 – 12.6 s : « Claude » tapé avec repères de mise en page."""
    t0 = t - 10.4
    c = Canvas(CREAM)
    d, k = c.d, SS
    word = "Claude"
    n = int(clamp(t0 / 0.9) * len(word) + 0.999)
    f = font(SERIF, 150 * k)
    full_w = d.textlength(word, font=f)
    s = word[:n]
    x0 = SW / 2 * k - full_w / 2
    d.text((x0, SH * 0.46 * k), s, font=f, fill=INK, anchor="ls")
    wpart = d.textlength(s, font=f)
    # repères de design
    gc = (60, 60, 60, 150)
    y1, y2 = (SH * 0.46 - 120) * k, (SH * 0.46 + 30) * k
    d.line([(x0 - 30 * k, y1), (x0 + wpart + 30 * k, y1)], fill=gc, width=k)
    d.line([(x0 - 30 * k, y2), (x0 + wpart + 30 * k, y2)], fill=gc, width=k)
    d.line([(x0, y1 - 30 * k), (x0, y2 + 30 * k)], fill=gc, width=k)
    if t0 < 1.2:
        d.line([(x0 + wpart + 8 * k, y1 + 10 * k), (x0 + wpart + 8 * k, y2 - 10 * k)], fill=CORAL + (255,), width=4 * k)
    a = ease((t0 - 1.1) / 0.6)
    text_c(d, (SW / 2 * k, (SH * 0.46 + 95) * k), "par Anthropic", inter("Medium", 40 * k), (90, 85, 80, int(255 * a)))
    return c.done()


LAND = None
PROMPT = "Crée une app pour réviser mes cours"


def scene_prompt(t):
    """12.6 – 15.6 s : « Qu'est-ce qu'on construit ? » + barre de saisie."""
    t0 = t - 12.6
    img = LAND.copy()
    z = lerp(1.08, 1.0, ease(t0 / 3))
    img = img.resize((int(SW * z), int(SH * z)), Image.BILINEAR).crop((0, 0, SW, SH))
    img = Image.blend(Image.new("RGB", (SW, SH), CREAM), img, ease(t0 / 0.6))
    big = img.resize((SW * SS, SH * SS), Image.BILINEAR)
    d, k = ImageDraw.Draw(big, "RGBA"), SS
    a = ease(t0 / 0.5)
    text_c(d, (SW / 2 * k, 250 * k), "Qu'est-ce qu'on construit ?", font(SERIF, 62 * k), (40, 38, 36, int(255 * a)))
    bx0, bx1, by0, by1 = 110, SW - 110, 310, 400
    d.rounded_rectangle([bx0 * k, by0 * k, bx1 * k, by1 * k], radius=26 * k, fill=(255, 255, 255, int(235 * a)),
                        outline=(220, 215, 205, int(255 * a)), width=2 * k)
    n = int(clamp((t0 - 0.5) / 1.6) * len(PROMPT))
    d.text(((bx0 + 60) * k, (by0 + 45) * k), "+", font=inter("Regular", 34 * k), fill=(120, 120, 120, int(255 * a)), anchor="mm")
    txt = PROMPT[:n] if n else "Écris ton idée…"
    col = (30, 30, 30, int(255 * a)) if n else (150, 150, 150, int(255 * a))
    d.text(((bx0 + 95) * k, (by0 + 45) * k), txt, font=inter("Regular", 28 * k), fill=col, anchor="lm")
    d.text(((bx1 - 140) * k, (by0 + 45) * k), "Claude ⌄", font=inter("Medium", 20 * k), fill=(120, 110, 100, int(255 * a)), anchor="mm")
    press = 1 - 0.15 * math.exp(-((t0 - 2.5) ** 2) / 0.01)
    r = 26 * press
    cx, cy = bx1 - 50, by0 + 45
    d.ellipse([(cx - r) * k, (cy - r) * k, (cx + r) * k, (cy + r) * k], fill=CORAL + (int(255 * a),))
    d.text((cx * k, cy * k), "↑", font=font(F + "truetype/dejavu/DejaVuSans-Bold.ttf", 28 * k), fill=(255, 255, 255, int(255 * a)), anchor="mm")
    img = big.resize((SW, SH), Image.LANCZOS)
    if t0 > 2.6:   # éclatement de couleurs avant « quelques secondes »
        f = ease((t0 - 2.6) / 0.4)
        img = Image.blend(img, burst(t0 - 2.6), f)
    return img


def burst(u):
    c = Canvas((245, 240, 232))
    d, k = c.d, SS
    cx, cy = SW / 2, SH / 2
    cols = [CORAL, (60, 90, 200), (240, 180, 60), (40, 40, 40), (200, 60, 70), (120, 170, 220)]
    for i in range(24):
        a0 = i * 15 + u * 60
        r = 600
        d.pieslice([(cx - r) * k, (cy - r) * k, (cx + r) * k, (cy + r) * k], a0, a0 + 15, fill=cols[i % 6] + (255,))
    for i in range(12):
        a = math.radians(i * 30 + u * 90)
        d.line([(cx * k, cy * k), ((cx + 70 * math.cos(a)) * k, (cy + 70 * math.sin(a)) * k)], fill=(255, 255, 255, 255), width=16 * k)
    return c.done().filter(ImageFilter.GaussianBlur(2))


def scene_seconds(t):
    """15.6 – 18 s : « En quelques secondes. »"""
    t0 = t - 15.6
    base = LAND.filter(ImageFilter.GaussianBlur(30))
    img = Image.blend(burst(0.4 + t0), base, ease(t0 / 0.4))
    big = img.resize((SW * SS, SH * SS), Image.BILINEAR)
    d, k = ImageDraw.Draw(big, "RGBA"), SS
    words = ["En", "quelques", "secondes."]
    x = SW / 2 * k - d.textlength("En quelques secondes.", font=font(SERIF, 80 * k)) / 2
    for i, w in enumerate(words):
        a = ease((t0 - 0.3 - i * 0.25) / 0.35)
        d.text((x, SH / 2 * k), w, font=font(SERIF, 80 * k), fill=(30, 30, 30, int(255 * a)), anchor="lm")
        x += d.textlength(w + " ", font=font(SERIF, 80 * k))
    return big.resize((SW, SH), Image.LANCZOS)


FOREST = None
CODE = [
    ("def", " reviser(cours):"),
    ("    ", "fiches = claude.resumer(cours)"),
    ("    ", "quiz = claude.questions(fiches)"),
    ("", ""),
    ("    ", "objectif = \"20/20\""),
    ("", ""),
    ("    for", " q in quiz:"),
    ("        ", "rep = demander(q)"),
    ("        ", "note = corriger(rep)"),
    ("        if", " note.est_bonne():"),
    ("            ", "valider(q)"),
    ("", ""),
    ("    return", " bilan(fiches, quiz)"),
]


def scene_code(t):
    """18 – 22.6 s : éditeur de code, Claude Code écrit, teste, valide."""
    t0 = t - 18.0
    img = FOREST.copy()
    big = img.resize((SW * SS, SH * SS), Image.BILINEAR)
    d, k = ImageDraw.Draw(big, "RGBA"), SS
    slide = ease_out(t0 / 0.6)
    ox = 90
    oy = lerp(SH, 80, slide) if t0 < 2.4 else lerp(80, 110, ease((t0 - 2.4) / 0.6))
    ww, wh = SW - 180, 520
    d.rounded_rectangle([(ox + 8) * k, (oy + 14) * k, (ox + ww + 8) * k, (oy + wh + 14) * k], radius=18 * k, fill=(0, 0, 0, 90))
    d.rounded_rectangle([ox * k, oy * k, (ox + ww) * k, (oy + wh) * k], radius=18 * k, fill=(28, 28, 32, 245))
    for i, c in enumerate([(255, 95, 87), (255, 189, 46), (40, 200, 64)]):
        d.ellipse([(ox + 22 + i * 26 - 8) * k, (oy + 22 - 8) * k, (ox + 22 + i * 26 + 8) * k, (oy + 22 + 8) * k], fill=c)
    d.text(((ox + ww / 2) * k, (oy + 22) * k), "reviser.py — Claude Code", font=inter("Medium", 17 * k), fill=(170, 170, 180), anchor="mm")
    mf = font(MONO, 22 * k)
    shown = clamp((t0 - 0.4) / 1.8) * len(CODE)
    for i, (kw, rest) in enumerate(CODE):
        if i >= shown:
            break
        y = oy + 60 + i * 31
        d.text(((ox + 24) * k, y * k), str(i + 1), font=mf, fill=(90, 90, 100), anchor="lm")
        x = (ox + 70) * k
        d.text((x, y * k), kw, font=mf, fill=(232, 140, 110), anchor="lm")
        x += d.textlength(kw, font=mf)
        d.text((x, y * k), rest, font=mf, fill=(215, 220, 230), anchor="lm")
        ck = (t0 - 2.5 - i * 0.12) / 0.15
        if rest and ck > 0:
            gx = x + d.textlength(rest, font=mf) + 14 * k
            d.rectangle([(ox + 60) * k, (y - 15) * k, (ox + 66) * k, (y + 15) * k], fill=(48, 209, 88, int(255 * clamp(ck))))
            d.text((gx, y * k), "✓", font=font(F + "truetype/dejavu/DejaVuSans-Bold.ttf", 22 * k), fill=(48, 209, 88, int(255 * clamp(ck))), anchor="lm")
    # pastille de statut
    st = "Claude écrit le code…" if t0 < 2.4 else ("Tests en cours…" if t0 < 3.8 else "13/13 tests réussis ✓")
    col = CORAL if t0 < 3.8 else (48, 209, 88)
    d.rounded_rectangle([(ox + 20) * k, (oy + wh - 46) * k, (ox + 320) * k, (oy + wh - 12) * k], radius=17 * k, fill=col + (60,))
    d.text(((ox + 170) * k, (oy + wh - 29) * k), st, font=font(F + "truetype/dejavu/DejaVuSans.ttf", 17 * k), fill=(240, 240, 240), anchor="mm")
    img = big.resize((SW, SH), Image.LANCZOS)
    if t0 > 4.2:
        img = Image.blend(img, Image.new("RGB", (SW, SH), (250, 236, 215)), ease((t0 - 4.2) / 0.4))
    return img


def tree_branches():
    rnd = random.Random(5)
    out = []

    def grow(x, y, ang, length, width, depth, t0):
        x2 = x + math.cos(ang) * length
        y2 = y + math.sin(ang) * length
        out.append((x, y, x2, y2, width, t0, depth))
        if depth < 4:
            for da in (-0.45, 0.4) if depth < 3 else (-0.5, 0.05, 0.5):
                grow(x2, y2, ang + da + rnd.uniform(-0.15, 0.15), length * rnd.uniform(0.62, 0.75), width * 0.62, depth + 1, t0 + 0.45)
    grow(30, SH - 110, -0.42, 250, 30, 0, 0.0)
    return out


TREE = tree_branches()
def _labelled():
    leaves = [(x2, y2) for (x1, y1, x2, y2, w, tb, dp) in TREE if dp == 4]
    keep = []
    for i, (x, y) in enumerate(leaves):
        if 20 < y < SH - 100 and x < SW - 150 and all(abs(y - leaves[j][1]) > 34 or abs(x - leaves[j][0]) > 170 for j in keep):
            keep.append(i)
    return keep


LEAF_WORDS = ["Idées", "Recherche", "Code", "Emails", "Résumés", "Données", "Plans", "Traduction", "Analyse",
              "Écriture", "Cours", "Projets", "Rapports", "Tableaux", "Images", "Notes", "Agenda", "Quiz",
              "Budget", "Scripts", "Histoires", "Questions", "Stratégie", "Révisions"]
LABELLED = _labelled()


def scene_tree(t):
    """22.6 – 27.6 s : arbre d'idées qui pousse."""
    t0 = t - 22.6
    c = Canvas((250, 240, 222))
    d, k = c.d, SS
    leaves = []
    for (x1, y1, x2, y2, w, tb, depth) in TREE:
        g = ease((t0 - tb) / 0.6)
        if g <= 0:
            continue
        xe, ye = lerp(x1, x2, g), lerp(y1, y2, g)
        d.line([(x1 * k, y1 * k), (xe * k, ye * k)], fill=(110, 60, 45, 255), width=max(2, int(w * k)))
        if depth == 4 and g >= 1:
            leaves.append((x2, y2, tb))
    for i, (x, y, tb) in enumerate(leaves):
        a = ease((t0 - tb - 0.6 - (i % 5) * 0.08) / 0.4)
        if a <= 0:
            continue
        d.ellipse([(x - 9) * k, (y - 9) * k, (x + 9) * k, (y + 9) * k], fill=(240, 170, 40, int(255 * a)))
        if i in LABELLED:
            d.text(((x + 14) * k, y * k), LEAF_WORDS[LABELLED.index(i) % len(LEAF_WORDS)], font=inter("SemiBold", 18 * k),
                   fill=(70, 50, 40, int(255 * a)), anchor="lm")
    # feuilles qui tombent
    rnd = random.Random(1)
    for i in range(18):
        x = rnd.uniform(0, SW) + 40 * math.sin(t0 * 1.5 + i)
        y = (rnd.uniform(-200, SH) + t0 * 90) % (SH + 50) - 25
        d.ellipse([(x - 7) * k, (y - 4) * k, (x + 7) * k, (y + 4) * k], fill=(230, 190, 60, 200))
    z = lerp(1.0, 1.08, t0 / 5)
    img = c.done()
    img = img.resize((int(SW * z), int(SH * z)), Image.BILINEAR).crop((0, int(SH * (z - 1)), SW, int(SH * (z - 1)) + SH))
    if t0 > 4.6:
        img = Image.blend(img, FIELD, ease((t0 - 4.6) / 0.4))
    return img


FIELD = None


def scene_place(t):
    """27.6 – 32.2 s : « Un seul endroit pour … »."""
    t0 = t - 27.6
    z = lerp(1.0, 1.06, t0 / 4.6)
    img = FIELD.resize((int(SW * z), int(SH * z)), Image.BILINEAR).crop((0, 0, SW, SH))
    big = img.resize((SW * SS, SH * SS), Image.BILINEAR)
    d, k = ImageDraw.Draw(big, "RGBA"), SS
    words = [(0.0, "imaginer"), (1.3, "construire"), (2.6, "découvrir")]
    cur = [w for (s, w) in words if t0 >= s][-1]
    ws = [s for (s, w) in words if w == cur][0]
    f1, f2 = inter("Medium", 50 * k), inter("SemiBold", 50 * k)
    pre = "Un seul endroit pour "
    a = ease(t0 / 0.4)
    if t0 > 4.0:
        a *= 1 - ease((t0 - 4.0) / 0.5)
    n = int(clamp((t0 - ws) / 0.35) * len(cur) + 0.999)
    tot = d.textlength(pre + cur, font=f1)
    x = SW / 2 * k - tot / 2
    y = 300 * k
    d.text((x + 2 * k, y + 3 * k), pre, font=f1, fill=(0, 0, 0, int(60 * a)), anchor="lm")
    d.text((x, y), pre, font=f1, fill=(255, 255, 255, int(255 * a)), anchor="lm")
    x += d.textlength(pre, font=f1)
    d.text((x, y), cur[:n], font=f2, fill=CORAL + (int(255 * a),), anchor="lm")
    return big.resize((SW, SH), Image.LANCZOS)


def spark(d, cx, cy, r, k, col, rot=0.0):
    """Astérisque à 8 branches (pictogramme générique)."""
    for i in range(8):
        a = math.radians(i * 22.5 * 2 + rot)
        d.line([((cx) * k, (cy) * k), ((cx + r * math.cos(a)) * k, (cy + r * math.sin(a)) * k)], fill=col, width=int(r * 0.26 * k))
        ex, ey = cx + r * math.cos(a), cy + r * math.sin(a)
        rr = r * 0.13
        d.ellipse([(ex - rr) * k, (ey - rr) * k, (ex + rr) * k, (ey + rr) * k], fill=col)


def scene_logo(t):
    """32.2 – 34.8 s : signature Claude / Anthropic sur le champ."""
    t0 = t - 32.2
    img = FIELD.resize((int(SW * 1.06), int(SH * 1.06)), Image.BILINEAR).crop((0, 0, SW, SH))
    big = img.resize((SW * SS, SH * SS), Image.BILINEAR)
    d, k = ImageDraw.Draw(big, "RGBA"), SS
    a = ease(t0 / 0.5)
    spark(d, SW / 2, 230, 48 * lerp(0.6, 1, ease_out(t0 / 0.6)), k, (255, 255, 255, int(255 * a)), rot=t0 * 25)
    text_c(d, (SW / 2 * k, 350 * k), "Claude", font(SERIF, 96 * k), (255, 255, 255, int(255 * a)))
    text_c(d, (SW / 2 * k, 430 * k), "par Anthropic", inter("Medium", 30 * k), (255, 255, 255, int(230 * ease((t0 - 0.5) / 0.5))))
    img = big.resize((SW, SH), Image.LANCZOS)
    if t0 > 2.2:
        img = Image.blend(img, Image.new("RGB", (SW, SH), (12, 12, 14)), ease((t0 - 2.2) / 0.4))
    return img


def scene_end(t):
    """34.8 s → fin : carton final sombre."""
    t0 = t - 34.8
    c = Canvas((12, 12, 14))
    d, k = c.d, SS
    a = ease(t0 / 0.5)
    spark(d, SW / 2, SH / 2 - 60, 46, k, CORAL + (int(255 * a),), rot=t0 * 30)
    text_c(d, (SW / 2 * k, (SH / 2 + 50) * k), "claude.ai", inter("SemiBold", 34 * k), (240, 240, 240, int(255 * a)))
    return c.done()


SCENES = [(0, scene_lines), (9.0, scene_ring), (10.4, scene_title), (12.6, scene_prompt), (15.6, scene_seconds),
          (18.0, scene_code), (22.6, scene_tree), (27.6, scene_place), (32.2, scene_logo), (34.8, scene_end)]


def screen_at(t):
    fn = [f for s, f in SCENES if t >= s][-1]
    return fn(t)


# ------------------------------------------------------------- caméra
def main(out):
    global LAND, FOREST, FIELD
    LAND, FOREST, FIELD = make_landscape(), make_forest(), make_field()
    room = np.asarray(make_room()).astype(np.float32)
    PW, PH = room.shape[1], room.shape[0]
    yy, xx = np.mgrid[0:H, 0:W]
    vign = (1 - 0.55 * (((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H * 0.45) / (H * 0.7)) ** 2)).clip(0.25, 1)[..., None].astype(np.float32)
    # masque de reflet de l'écran sur le clavier
    kb_top = 30 + SY + SH + 100
    refl = np.zeros((PH, PW, 1), np.float32)
    ry = np.arange(PH)
    refl[kb_top:, :, 0] = np.exp(-(ry[kb_top:] - kb_top) / 260.0)[:, None] * 0.55
    rng = np.random.default_rng(0)
    proc = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                             "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium",
                             "-crf", "18", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    nframes = int(DUR * FPS)
    for fi in range(nframes):
        t = fi / FPS
        scr = decorate_screen(screen_at(t))
        s = np.asarray(scr).astype(np.float32)
        frame = room.copy()
        frame[30 + SY:30 + SY + SH, 30:30 + SW] = s * 0.92
        mean = s.reshape(-1, 3).mean(0)
        frame += refl * mean[None, None, :] * 0.6
        # léger tremblé de caméra tenue à la main
        dx = int(30 + 9 * math.sin(t * 1.3) + 4 * math.sin(t * 3.1 + 1))
        dy = int(30 + 7 * math.sin(t * 1.7 + 2) + 3 * math.sin(t * 2.9))
        fr = frame[dy:dy + H, dx:dx + W] * vign
        fr += rng.normal(0, 3.0, (H, W, 1)).astype(np.float32)
        if t > DUR - 0.6:
            fr *= 1 - ease((t - (DUR - 0.6)) / 0.6)
        if t < 0.3:
            fr *= ease(t / 0.3)
        proc.stdin.write(np.clip(fr, 0, 255).astype(np.uint8).tobytes())
        if fi % 60 == 0:
            print(f"{fi}/{nframes}", flush=True)
    proc.stdin.close()
    proc.wait()


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--still":
        # aperçu : python render.py --still t1,t2,... dossier
        LAND, FOREST, FIELD = make_landscape(), make_forest(), make_field()
        for tt in sys.argv[2].split(","):
            decorate_screen(screen_at(float(tt))).save(f"{sys.argv[3]}/s_{tt}.png")
    else:
        main(sys.argv[1])
