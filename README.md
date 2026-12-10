# Clips GTA 6 – pipeline automatique (YouTube Shorts + Instagram Reels)

Une commande :

```bash
python gta6clip.py "<lien Drive | fichier | dossier | URL Creative Commons>" --channel "@MaChaine"
```

Étapes : récupération (contrôle des droits) → détection des moments (volume, mouvement,
PySceneDetect, faster-whisper) → score viral 0–100 + explication → montage 9:16 1080×1920
(accroche à t=0, zooms, coupes des temps morts, sous-titres mot par mot, boucle, watermark)
→ miniature + titres/description/hashtags → `planning.csv`.

Sorties : `clips/*.mp4|.jpg|.json`, `reports/<source>.md`, `planning.csv`.
Musique : dépose des sons libres (YouTube Audio Library) dans `music/` ; `--music none` pour désactiver.
Recherche phase 1 : `docs/phase1_recherche.md`.

## Timelapse « build » style blocs (`timelapse/`)

Vidéo 9:16 d'un manoir cerisier construit étape par étape (terrain → plan → murs → intérieur
→ étage → toits → jardin → résultat final → outro abonnement), rendue en 3D voxel.

```bash
cd timelapse && npm install three@0.170.0     # Playwright/Chromium déjà installés
node render.mjs --channel "@MaChaine" --out ../clips/manoir_timelapse.mp4 [--music son.mp3]
node render.mjs --size 540x960 --preview 1,12,30   # images de contrôle rapides
```

Le build se modifie dans `timelapse/world.js` (étapes, dimensions, arbres), la caméra et les
textes dans `timelapse/scene.js`.
