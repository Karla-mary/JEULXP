# Brigade Hudson

Un jeu d'enquête en 3D, à la troisième personne, où une IA locale joue le maître du jeu. Un meurtre, trois suspects, un menteur, et une affaire différente à chaque partie. Neuf histoires au choix : la star tuée avant son concert, le ticket de loto disparu, la nuit d'Halloween...

Projet d'école en Python (Flask, Ollama) et JavaScript (Three.js). L'IA tourne sur le PC, gratuitement et sans connexion. Seules les voix ElevenLabs, facultatives, demandent internet.

## Installer et jouer (Windows)

1. Installez **Python** depuis https://www.python.org/downloads/ en cochant **Add python.exe to PATH**.
2. Installez **Ollama** depuis https://ollama.com/download et ouvrez-le.
3. Double-cliquez sur **JOUER.bat**. La première fois, il installe le nécessaire et télécharge le modèle d'IA (environ 3 Go). Ensuite, il lance directement le jeu.

Le jeu s'ouvre dans le navigateur. Chrome ou Edge sont conseillés. Gardez la fenêtre noire ouverte.

## À la main (Windows, Mac ou Linux)

```
python -m venv .venv
.venv\Scripts\activate          (Mac et Linux : source .venv/bin/activate)
pip install -r requirements.txt
ollama pull ministral-3:3b
python serveur.py
```

Puis ouvrez http://localhost:8600

## Les voix (facultatif)

Sans réglage, le jeu utilise la voix du navigateur. Pour de vraies voix d'acteurs :

1. Créez un compte gratuit sur https://elevenlabs.io
2. Dans les réglages développeurs du compte, créez une **clé API** avec l'accès « Text to Speech ».
3. Collez-la dans l'écran d'accueil du jeu, sous **Voix des personnages**, puis cliquez sur **Activer**.

La clé est rangée dans votre dossier utilisateur (`.brigade-hudson`), jamais dans le projet : vous pouvez donc rendre le dossier sans la donner. Chaque phrase déjà dite est gardée dans `voix/`. Si le crédit du mois est épuisé, le jeu repasse tout seul à la voix du navigateur.

## Commandes

| Touche | Action |
|---|---|
| Z Q S D | Se déplacer (Maj pour courir) |
| Souris | Tourner la caméra, après un clic dans l'image |
| E | Fouiller, parler, sortir |
| F | Instinct : montre ce qui reste à voir |
| T | Écrire n'importe quelle action |
| Tab | Ouvrir le dossier |
| 1, 2, 3 | Suivre une piste proposée, ou poser une question proposée |
| Clic ou J, Espace | Frapper, esquiver |
| Échap | Pause et réglages |

Une manette fonctionne aussi.

## Le but

Trouver le coupable et réunir assez de preuves avant la fin du temps. Une preuve est un indice qui mène au coupable, ou son secret avoué. Chaque action fait avancer l'horloge. L'arrestation est définitive.

## Comment ça marche

**Python décide, l'IA raconte.**

| Étape | Qui s'en charge |
|---|---|
| Tirer le coupable, le mobile, les alibis, les secrets, la place des indices | Python |
| Écrire la présentation de l'affaire, les liens avec la victime, les indices | IA, rôle de scénariste |
| Comprendre de quoi parle la question du joueur | IA, rôle de lecteur |
| Donner l'idée de chaque réponse, pour qu'un suspect reste cohérent | Python |
| Trouver les mots et l'attitude du suspect | IA, rôle de suspect |
| Décider quand un suspect craque | Python (jauge de tension et dé) |
| Comprendre une action écrite librement | IA, rôle d'arbitre |
| Raconter et proposer trois pistes | IA, rôle de narrateur |
| Temps, santé, combats, preuves, fin de partie | Python |
| Afficher et animer | JavaScript, dans le navigateur |

L'attitude choisie par l'IA (nerveux, en colère, moqueur...) change la posture et le visage du personnage 3D.

## Les fichiers

| Fichier | Rôle |
|---|---|
| `serveur.py` | Reçoit les actions du navigateur et renvoie l'état du jeu |
| `partie.py` | Le déroulement d'une partie et les sauvegardes |
| `moteur.py` | Les règles |
| `maitre_du_jeu.py` | Les appels à Ollama, la vérification et les textes de secours |
| `prompts.py` | Les textes envoyés à l'IA et les schémas JSON |
| `config.py` | Les réglages |
| `voix.py` | Les voix ElevenLabs |
| `web/js/principal.js` | Le chef d'orchestre du jeu 3D |
| `web/js/personnage.js`, `joueur.js`, `monde.js` | Animation, caméra, lieux |
| `web/js/interface.js`, `accueil.js`, `objets.js`, `sons.js` | Écrans, indices en 3D, sons |
| `mesurer.py` | Mesure les résultats de l'IA |
| `tests/` | 24 tests automatiques, sans IA |
| `outils/` | Les scripts Blender qui ont créé la 3D |

## Fonctionnalités

- Demandées : nom, univers (neuf histoires), difficulté et caractéristiques ; scénario généré ; actions proposées ou libres ; mémoire ; objectif ; victoire ou défaite ; bouton pour recommencer.
- Bonus : inventaire d'indices, santé, combats, événements, suspects avec leur personnalité, sauvegarde et reprise, six fins, score, réponses JSON structurées.

## Mesurer et tester

Double-cliquez sur **MESURER.bat** : les résultats arrivent dans `journaux/mesures.md`. Pour les tests du code : `pip install pytest`, puis `pytest`.

## En cas de problème

| Symptôme | Solution |
|---|---|
| « Ollama ne répond pas » | Ouvrez Ollama, puis rechargez la page. |
| L'image saccade | Branchez le PC sur secteur. Dans Windows : Paramètres > Système > Écran > Graphiques, choisissez « Hautes performances » pour Chrome. |
| La souris ne tourne pas la caméra | Cliquez une fois dans l'image. |
| Les réponses sont lentes | Fermez les jeux et les logiciels qui utilisent la carte graphique. |

## Crédits

- Voix des personnages, si elles sont activées : générées par ElevenLabs (elevenlabs.io).
- Corps humains : MakeHuman, licence CC0. Vêtements, visages, coiffures, animations et décors créés pour ce projet.
- Moteur 3D : Three.js, licence MIT (`web/lib/LICENCE-THREE.txt`).
- Polices : Public Sans, Barlow Condensed, Courier Prime, licence SIL OFL (`web/polices/LICENCES-POLICES.txt`).
- Le code et la 3D ont été réalisés avec l'aide d'un assistant IA.
