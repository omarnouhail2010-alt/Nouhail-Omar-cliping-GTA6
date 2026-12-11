# Vidéo « Claude par Anthropic » (format vertical 9:16)

Même style que la vidéo de référence : écran de portable filmé sous lumière bleue,
étiquette « video » en haut, animations sur l'écran, léger tremblé de caméra.
Voix off française (synthèse locale Piper, voix `fr-siwis-medium`) + musique synthétisée.

| Temps | Écran | Voix off |
|---|---|---|
| 0–9 s | trait lumineux → onde → branches vers messages, recherches, code, idées | « Voici Claude… » / « Tes messages, tes recherches… » |
| 9–12,6 s | anneau corail, « Claude » tapé, « par Anthropic » | « Claude lit, comprend, et réfléchit avec toi. » |
| 12,6–18 s | barre de saisie « Qu'est-ce qu'on construit ? », « En quelques secondes. » | « Dis-lui simplement… » |
| 18–22,6 s | éditeur Claude Code, tests validés ✓ | « Avec Claude Code… » |
| 22,6–27,6 s | arbre d'idées | « Il organise tes idées… » |
| 27,6–37 s | « Un seul endroit pour imaginer / construire / découvrir », signature, claude.ai | « Un seul endroit… » / « Claude. Par Anthropic. » |

## Refaire la vidéo

```bash
python render.py muet.mp4                       # image (Pillow + numpy → ffmpeg)
# voix : une ligne de voix.txt = « début|texte », synthétisée en <dossier>/<i>.wav avec Piper
python audio.py <dossier_segments> mix.wav      # musique + voix off + ducking
ffmpeg -i muet.mp4 -i mix.wav -c:v copy -c:a aac -b:a 192k -shortest claude_anthropic.mp4
```

Modifier le texte : éditer `voix.txt` (voix) et les textes dans `render.py` (écran).
