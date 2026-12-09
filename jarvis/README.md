# Programme JARVIS

Une page web (iPad / Safari, ordinateur) qui affiche le programme du jour et le fait générer par
JARVIS, un assistant IA gratuit (Google Gemini par défaut, Ollama en option).

**Ouvrir :** https://omarnouhail2010-alt.github.io/Nouhail-Omar-cliping-GTA6/jarvis/

Sur iPad : bouton Partager → **Sur l'écran d'accueil**. JARVIS s'ouvre alors comme une appli, et les
notifications deviennent possibles (iPadOS 16.4 ou plus récent).

## Obtenir une clé Gemini gratuite (2 minutes)

1. Allez sur https://aistudio.google.com/apikey et connectez-vous avec un compte Google.
2. Touchez **Create API key** (Créer une clé API), puis copiez la clé (elle commence par `AIza…`).
3. Dans JARVIS, ouvrez ⚙️ **Réglages**, collez la clé, puis touchez **Tester la connexion**, puis **Enregistrer**.

La clé est stockée uniquement dans le navigateur de l'appareil (localStorage). Elle n'est jamais dans le code
ni dans Git. Elle part seulement chez Google, à chaque demande. Le palier gratuit suffit largement, mais il a
une limite de demandes par minute et par jour. Si elle est atteinte, JARVIS l'indique et garde le programme
actuel. Le modèle par défaut est `gemini-flash-latest`. S'il n'existe plus, JARVIS choisit tout seul le modèle
« flash » le plus récent disponible.

## Option : Ollama (ordinateur uniquement)

Ollama fait tourner une IA sur votre ordinateur. Il ne marche pas sur iPad.

1. Installez Ollama depuis https://ollama.com/download (Windows, macOS, Linux).
2. Dans un terminal : `ollama pull llama3.1` (ou un autre modèle).
3. Autorisez la page à parler à Ollama, puis redémarrez Ollama :
   - macOS : `launchctl setenv OLLAMA_ORIGINS "https://omarnouhail2010-alt.github.io"`
   - Windows : variable d'environnement `OLLAMA_ORIGINS` = `https://omarnouhail2010-alt.github.io`
4. Dans JARVIS, ouvrez ⚙️ Réglages → Fournisseur « Ollama ». L'adresse par défaut est `http://localhost:11434`.
   Indiquez le nom du modèle.

## Utilisation

- **✨ Demander à JARVIS** : génère le programme du jour. C'est automatique au premier lancement de la
  journée, si une clé est enregistrée. JARVIS reçoit la date, les examens avec le nombre de jours restants,
  les leçons à réviser, vos règles (coucher, repas, jeux après le travail, créneau de jeu, cours) et ce que
  vous avez coché hier. Plus un examen est proche, plus il prévoit de blocs de révision.
- **🎙️ Micro** (Dictée Safari, français) ou champ texte : « ajoute une pause à 15h », « j'ai un contrôle de
  maths vendredi ». JARVIS répond à voix haute et modifie le programme ou les examens.
- Les blocs de jeu restent 🔒 tant que tous les blocs de travail ne sont pas cochés.
- **⏱️ J'ai du retard +15 min** décale la suite de la journée. Le coucher ne bouge pas.
- **🔔 Alertes** : annonce vocale ou notification au début de chaque bloc, et 15 min avant le coucher.
  La page doit rester ouverte, car il n'y a pas de serveur pour envoyer des notifications.
- **Programme de secours** (dans Réglages) : un programme calculé sans IA, si vous n'avez pas encore de clé.

Les données (programme, examens, réglages) restent sur l'appareil. Elles ne se synchronisent pas entre
l'iPad et un ordinateur.

## Version artefact claude.ai (`artefact/index.html`)

La même appli, à ouvrir dans claude.ai, sans hébergement et sans clé :
https://claude.ai/artifact/4F4dsukjeJVu2rbCJ8cCtQ

- Le cerveau de JARVIS est Claude : un artefact ne peut pas appeler Gemini.
- Les données sont enregistrées dans votre espace privé claude.ai.
- La voix passe par claude.ai, ou à défaut par le navigateur.
- Le micro de la page n'existe que dans Chrome et l'appli Claude pour ordinateur. Sur iPad, utilisez la
  touche 🎤 du clavier dans le champ de texte.
- Pas de notifications : les alertes sont vocales et à l'écran, tant que la page est ouverte.
