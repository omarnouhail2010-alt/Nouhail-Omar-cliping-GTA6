"""Musique d'ambiance synthétisée + mixage de la voix off (voix.txt).

Usage : python audio.py <dossier_segments_wav> <sortie.wav>
Chaque ligne de voix.txt = « début_en_secondes|texte » ; le segment i est <dossier>/<i>.wav.
"""
import sys
import wave

import numpy as np

SR, DUR = 44100, 37.3
N = int(SR * DUR)
t = np.arange(N) / SR


def note(f):
    return 440.0 * 2 ** ((f - 69) / 12)


def pad(midis, start, length):
    out = np.zeros(N)
    i0, i1 = int(start * SR), min(N, int((start + length) * SR))
    tt = t[i0:i1] - start
    env = np.minimum(1, tt / 0.8) * np.minimum(1, (length - tt) / 0.8)
    for m in midis:
        for det in (-0.12, 0.0, 0.12):
            f = note(m + det)
            out[i0:i1] += (np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(4 * np.pi * f * tt)) * env
    return out / (len(midis) * 3)


music = np.zeros(N)
# accords : la m – fa – do – sol, 2,4 s chacun
chords = [[57, 60, 64], [53, 57, 60], [48, 55, 64], [55, 59, 62]]
for i in range(16):
    s = 2.0 + i * 2.4
    if s > DUR:
        break
    music += pad(chords[i % 4], s, 2.7)
# basse + pulsation douce à partir de 9 s (révélation de Claude)
bass_notes = [45, 41, 36, 43]
beat = 60 / 96
k = 0
while True:
    s = 9.0 + k * beat
    if s > 34.6:
        break
    ch = int((s - 2.0) // 2.4) % 4
    i0 = int(s * SR)
    L = int(0.45 * SR)
    tt = np.arange(min(L, N - i0)) / SR
    f = note(bass_notes[ch])
    music[i0:i0 + len(tt)] += 0.35 * np.sin(2 * np.pi * f * tt) * np.exp(-tt * 5)
    # kick discret
    kick = np.sin(2 * np.pi * (50 + 90 * np.exp(-tt * 30)) * tt) * np.exp(-tt * 12)
    music[i0:i0 + len(tt)] += 0.25 * kick
    k += 1
# souffles (whoosh) aux transitions
rng = np.random.default_rng(1)
for s in [2.0, 9.0, 12.6, 15.4, 18.0, 22.6, 27.6, 32.2]:
    L = int(0.7 * SR)
    i0 = max(0, int((s - 0.5) * SR))
    nz = rng.normal(0, 1, L)
    nz = np.convolve(nz, np.ones(12) / 12, mode="same")
    env = np.sin(np.linspace(0, np.pi, L)) ** 2
    music[i0:i0 + L] += 0.12 * nz[:N - i0] * env[:N - i0]
# clochette au logo
for s, m in [(10.4, 76), (32.2, 81), (34.8, 76)]:
    i0 = int(s * SR)
    tt = np.arange(int(2 * SR)) / SR
    tt = tt[:N - i0]
    music[i0:i0 + len(tt)] += 0.18 * np.sin(2 * np.pi * note(m) * tt) * np.exp(-tt * 2.5)

music /= np.abs(music).max()
fade = np.minimum(1, t / 1.0) * np.minimum(1, (DUR - t) / 1.5)
music *= fade


def read_wav(p):
    with wave.open(p) as w:
        sr = w.getframerate()
        x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(float) / 32768
    if sr != SR:
        idx = np.arange(0, len(x), sr / SR)
        x = np.interp(idx, np.arange(len(x)), x)
    return x


seg_dir, out = sys.argv[1], sys.argv[2]
voice = np.zeros(N)
for i, line in enumerate(open("voix.txt", encoding="utf-8")):
    start = float(line.split("|")[0])
    v = read_wav(f"{seg_dir}/{i}.wav")
    i0 = int(start * SR)
    voice[i0:i0 + len(v)] += v[:N - i0]
voice /= np.abs(voice).max()
# ducking : la musique baisse quand la voix parle
envv = np.convolve(np.abs(voice), np.ones(4410) / 4410, mode="same")
duck = 1 - 0.55 * np.clip(envv / 0.05, 0, 1)
mixd = 0.85 * voice + 0.32 * music * duck
mixd /= max(1.0, np.abs(mixd).max() / 0.95)
st = np.stack([mixd, mixd], 1)
with wave.open(out, "w") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes((st * 32767).astype(np.int16).tobytes())
