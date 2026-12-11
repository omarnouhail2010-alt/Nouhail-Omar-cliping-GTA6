"""Vidéo verticale 1080x1920 « <MARQUE> LOGO ANIMATION ».

Partie 1 (0–7,5 s) : écran d'ordinateur filmé (logiciel de montage + titre sur l'écran du haut).
Partie 2 (7,5–18 s) : l'animation en plein écran.

Usage : python render_video.py instagram|tiktok|spotify|claude sortie.mp4
"""
import math
import subprocess
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from logos import BRANDS, anim, clamp, ease, font, grad_col, lerp

W, H, FPS = 1080, 1920, 30
T_A, DUR = 7.5, 18.0
VIEW = (40, 860, 1040, 1330)        # zone d'aperçu du logiciel (écran du portable)


def wallpaper(brand):
    cfg = BRANDS[brand]
    y, x = np.mgrid[0:720, 0:W].astype(np.float32)
    t = np.clip((x * 0.8 + (720 - y) * 0.5) / (W * 0.8 + 360), 0, 1)
    stops = cfg["banner"]
    img = np.zeros((720, W, 3), np.float32)
    for c in range(3):
        img[..., c] = np.interp(t, np.linspace(0, 1, len(stops)), [s[c] for s in stops])
    wave = 0.5 + 0.5 * np.sin((x + 80 * np.sin(y / 120)) / 7.0)
    img *= (0.85 + 0.15 * wave)[..., None]
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im, "RGBA")
    f = font("Inter-ExtraBold.otf", 92)
    l1, l2 = cfg["title"], "LOGO ANIMATION"
    tw = max(d.textlength(l1, font=f), d.textlength(l2, font=f))
    cx, cy = W / 2, 380
    d.rounded_rectangle([cx - tw / 2 - 70, cy - 125, cx + tw / 2 + 70, cy + 125], radius=125,
                        fill=(30, 10, 40, 170), outline=(255, 255, 255, 200), width=3)
    d.text((cx, cy - 52), l1, font=f, fill="white", anchor="mm")
    d.text((cx, cy + 52), l2, font=f, fill="white", anchor="mm")
    return im


def desk(brand):
    """Image fixe de la partie 1 (sans l'aperçu animé), un peu plus grande pour le tremblé."""
    P = 40
    img = Image.new("RGB", (W + 2 * P, H + 2 * P), (6, 6, 8))
    img.paste(wallpaper(brand).resize((W + 2 * P, 720 + P)), (0, 0))
    d = ImageDraw.Draw(img, "RGBA")
    d.rectangle([0, 720 + P, W + 2 * P, 790 + P], fill=(4, 4, 6))   # bas du moniteur / bord du portable
    # --- logiciel de montage
    o = P
    top = 790 + o
    accent = BRANDS[brand]["banner"][-1]
    d.rectangle([0, top, W + 2 * P, top + 690], fill=(28, 28, 30))
    d.rectangle([0, top, W + 2 * P, top + 14], fill=accent + (255,))
    sf = font("Inter-Medium.otf", 14)
    for i, s in enumerate(["Fichier", "Édition", "Composition", "Calque", "Effet", "Animation", "Affichage", "Fenêtre"]):
        d.text((o + 20 + i * 95, top + 30), s, font=sf, fill=(200, 200, 205), anchor="lm")
    for i in range(14):
        d.rounded_rectangle([o + 20 + i * 30, top + 46, o + 40 + i * 30, top + 62], radius=3, fill=(70, 70, 75))
    d.text((o + 20, top + 80), "Composition  logo_animation", font=sf, fill=(110, 170, 255), anchor="lm")
    x0, y0, x1, y1 = VIEW
    d.rectangle([x0 + o - 6, y0 + o - 6, x1 + o + 6, y1 + o + 6], fill=(45, 45, 48))
    # timeline
    ty = y1 + o + 20
    d.rectangle([0, ty, W + 2 * P, top + 690], fill=(24, 24, 26))
    cols = BRANDS[brand]["colors"]
    for i in range(6):
        yy = ty + 30 + i * 24
        d.text((o + 30, yy), f"{i + 1}. {['Icône', 'Cercle', 'Point', 'Barre G', 'Barre D', 'Texte'][i]}", font=sf, fill=(190, 190, 195), anchor="lm")
        c = grad_col(cols, i / 5)
        d.rounded_rectangle([o + 330 + i * 30, yy - 8, o + 980 - (5 - i) * 20, yy + 8], radius=4, fill=c + (230,))
    # clavier
    kb = top + 690 + 20
    d.rectangle([0, kb - 20, W + 2 * P, H + 2 * P], fill=(14, 14, 18))
    kf = font("Inter-Medium.otf", 18)
    for r, row in enumerate(["1234567890", "QWERTYUIOP", "ASDFGHJKL", "ZXCVBNM"]):
        for i, ch in enumerate(row):
            kx = o + 30 + r * 30 + i * 100
            ky = kb + 30 + r * 92
            d.rounded_rectangle([kx, ky, kx + 88, ky + 80], radius=10, fill=(22, 22, 28))
            d.text((kx + 44, ky + 40), ch, font=kf, fill=(120, 120, 135), anchor="mm")
    return img, P, kb


def bg_full(brand):
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((x - W / 2) / W) ** 2 + ((y - H * 0.47) / H) ** 2)
    c = np.array(BRANDS[brand]["colors"][0], np.float32)
    img = 10 + (c[None, None, :] * 0.10) * np.exp(-r * 4)[..., None]
    return img.astype(np.float32)


def main(brand, out):
    still, P, kb = desk(brand)
    still = np.asarray(still, np.float32)
    bgf = bg_full(brand)
    yy, xx = np.mgrid[0:H, 0:W]
    vign = (1 - 0.5 * (((xx - W / 2) / (W * 0.8)) ** 2 + ((yy - H * 0.5) / (H * 0.75)) ** 2)).clip(0.3, 1)[..., None].astype(np.float32)
    refl = np.zeros((H + 2 * P, W + 2 * P, 1), np.float32)
    ky = np.arange(H + 2 * P)
    refl[kb - 20:, :, 0] = np.exp(-(ky[kb - 20:] - kb) / 300.0)[:, None] * 0.5
    rng = np.random.default_rng(0)
    proc = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                             "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-b:v", "7M",
                             "-pix_fmt", "yuv420p", out + ".video.mp4"], stdin=subprocess.PIPE)
    x0, y0, x1, y1 = VIEW
    vw, vh = x1 - x0, y1 - y0
    for fi in range(int(DUR * FPS)):
        t = fi / FPS
        if t < T_A:
            frame = still.copy()
            a = np.asarray(anim(brand, t, vh), np.float32)
            vx = P + x0 + (vw - vh) // 2
            frame[P + y0:P + y0 + vh, vx:vx + vh] = np.maximum(frame[P + y0:P + y0 + vh, vx:vx + vh] * 0 + 6, a)
            # tête de lecture de la timeline
            px = int(P + 330 + 650 * t / T_A)
            frame[P + y1 + 30:P + y1 + 190, px:px + 3] = [80, 150, 255]
            frame += refl * a.reshape(-1, 3).mean(0)[None, None, :] * 2.5
            dx = int(P + 10 * math.sin(t * 1.2) + 4 * math.sin(t * 3.3 + 1))
            dy = int(P + 8 * math.sin(t * 1.6 + 2) + 3 * math.sin(t * 2.7))
            fr = frame[dy:dy + H, dx:dx + W] * vign
            fr += rng.normal(0, 3.5, (H, W, 1)).astype(np.float32)
        else:
            u = t - T_A
            fr = bgf.copy()
            a = np.asarray(anim(brand, u, W), np.float32)
            top = int(H * 0.47 - W / 2)
            fr[top:top + W] = np.maximum(fr[top:top + W], a)
            if u < 0.15:
                fr += 120 * (1 - u / 0.15)
        if t > DUR - 0.5:
            fr *= 1 - ease((t - (DUR - 0.5)) / 0.5)
        proc.stdin.write(np.clip(fr, 0, 255).astype(np.uint8).tobytes())
    proc.stdin.close()
    proc.wait()
    wav = out + ".wav"
    sound(brand, wav)
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", out + ".video.mp4", "-i", wav, "-c:v", "copy", "-c:a", "aac",
                    "-b:a", "192k", "-shortest", "-movflags", "+faststart", out], check=True)


# ------------------------------------------------------------------ son
SR = 44100


def sound(brand, path):
    N = int(DUR * SR)
    t = np.arange(N) / SR
    out = np.zeros(N)
    rng = np.random.default_rng(2)

    def add(sig, start, gain=1.0):
        i0 = int(start * SR)
        if i0 >= N:
            return
        n = min(len(sig), N - i0)
        out[i0:i0 + n] += gain * sig[:n]

    def tone(f, d, decay=3.0):
        tt = np.arange(int(d * SR)) / SR
        return np.sin(2 * np.pi * f * tt) * np.exp(-tt * decay)

    def whoosh(d, up=True):
        n = int(d * SR)
        nz = np.convolve(rng.normal(0, 1, n), np.ones(20) / 20, "same")
        env = np.linspace(0, 1, n) ** 2 if up else np.sin(np.linspace(0, np.pi, n))
        return nz * env

    def hit():
        tt = np.arange(int(1.2 * SR)) / SR
        k = np.sin(2 * np.pi * (45 + 120 * np.exp(-tt * 25)) * tt) * np.exp(-tt * 5)
        return k + 0.3 * rng.normal(0, 1, len(tt)) * np.exp(-tt * 30)

    base = {"instagram": 64, "tiktok": 62, "spotify": 67, "claude": 60}[brand]
    f = lambda m: 440 * 2 ** ((m - 69) / 12)
    for off, scale in [(0.0, 0.6), (T_A, 1.0)]:
        add(whoosh(1.8), off + 0.2, 0.25 * scale)            # montée pendant le tracé
        add(hit(), off + 2.0, 0.9 * scale)                   # impact : icône terminée
        for i, m in enumerate([0, 7, 12]):
            add(tone(f(base + m), 2.5, 2.0), off + 2.0 + i * 0.08, 0.18 * scale)
        if brand != "claude":
            add(whoosh(0.6, False), off + 4.0, 0.3 * scale)  # barres
            add(whoosh(1.4), off + 4.9, 0.2 * scale)         # trait lumineux
            add(hit(), off + 7.6, 0.7 * scale)               # signature
            add(tone(f(base + 12), 2.5, 1.5), off + 7.6, 0.2 * scale)
        else:
            add(whoosh(0.8), off + 4.0, 0.3 * scale)         # implosion
            add(hit(), off + 4.8, 1.0 * scale)               # explosion
            add(tone(f(base + 19), 3.0, 1.2), off + 4.8, 0.2 * scale)
    # nappe + pulsation légère
    pad = sum(np.sin(2 * np.pi * f(base - 12 + m) * t) for m in (0, 7, 12, 16)) / 4
    out += 0.08 * pad * np.minimum(1, t / 1.5)
    beat = 60 / 110
    for k in range(int(DUR / beat)):
        add(tone(f(base - 24), 0.3, 12) * 0.8, k * beat, 0.25)
    out *= np.minimum(1, (DUR - t) / 0.6)
    out /= np.abs(out).max() / 0.9
    st = (np.stack([out, out], 1) * 32767).astype(np.int16)
    with wave.open(path, "w") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(st.tobytes())


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
