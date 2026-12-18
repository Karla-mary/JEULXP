"""
SERVEUR.PY : le lien entre le jeu 3D (navigateur) et Python.

Pour lancer le jeu :  python serveur.py
Le navigateur envoie une action (par exemple « fouiller le point 2 »), Python
répond avec le nouvel état de la partie.
"""
import random
import threading
import webbrowser

from flask import Flask, jsonify, request, send_file, send_from_directory

import maitre_du_jeu as mj
import partie
import voix
from config import (
    CARACTERISTIQUES, DIFFICULTES, DOSSIER_PROJET, LIEUX_3D, MODELE_PAR_DEFAUT, POINTS_A_REPARTIR, PORT, PV_MAX, UNIVERS,
)

app = Flask(__name__, static_folder=None)
app.json.sort_keys = False                   # garde l'ordre des menus
JEU = {"etat": None}                         # la partie en cours
AVANCEMENT = {"texte": "", "part": 0}        # pour la barre de chargement
VERROU = threading.Lock()                    # une seule action à la fois


@app.get("/")
def accueil():
    return send_from_directory(DOSSIER_PROJET / "web", "index.html")


@app.get("/<path:chemin>")
def fichiers(chemin):
    reponse = send_from_directory(DOSSIER_PROJET / "web", chemin)
    if chemin.endswith(".js"):
        reponse.headers["Content-Type"] = "text/javascript; charset=utf-8"
    reponse.headers["Cache-Control"] = "no-cache"          # une modification du code est visible tout de suite
    return reponse


@app.get("/api/accueil")
def infos_accueil():
    try:
        modeles, erreur = mj.modeles_installes(), None
        if not modeles:
            erreur = f"Aucun modèle d'IA installé. Dans un terminal : ollama pull {MODELE_PAR_DEFAUT}"
    except mj.ErreurIA as e:
        modeles, erreur = [], str(e)
    return jsonify(modeles=modeles, modele=MODELE_PAR_DEFAUT, erreur=erreur, univers={c: {"nom": u["nom"], "accroche": u["accroche"]} for c, u in UNIVERS.items()}, sauvegardes=partie.lister_sauvegardes(),
                   difficultes={c: {"nom": d["nom"], "heures": d["heures"], "preuves": d["preuves"]} for c, d in DIFFICULTES.items()},
                   caracteristiques=CARACTERISTIQUES, points=POINTS_A_REPARTIR, voix=bool(voix.lire_cle()), pv_max=PV_MAX, lieux3d=LIEUX_3D)


@app.get("/api/avancement")
def avancement():
    return jsonify(AVANCEMENT)


def _repondre(scene=None):
    return jsonify(etat=partie.vue(JEU["etat"]), scene=scene or {})


@app.post("/api/nouvelle")
def nouvelle():
    d = request.get_json()
    stats = {c: int(d["stats"][c]) for c in CARACTERISTIQUES}
    if sum(stats.values()) != POINTS_A_REPARTIR or not all(1 <= v <= 5 for v in stats.values()):
        return jsonify(erreur="Répartition des points invalide."), 400
    if d["univers"] == "surprise":
        d["univers"] = random.choice(list(UNIVERS))
    if d["univers"] not in UNIVERS or d["difficulte"] not in DIFFICULTES or d["heros"] not in ("inspecteur", "inspectrice"):
        return jsonify(erreur="Réglage inconnu."), 400

    def suivre(texte, part):
        AVANCEMENT.update(texte=texte, part=part)

    with VERROU:
        suivre("Connexion à l'IA", 0.02)
        JEU["etat"] = partie.demarrer(d["modele"], (d["nom"].strip() or "Morgan Reyes")[:30], d["heros"], d["univers"], d["difficulte"], stats, suivre)
    return _repondre()


@app.post("/api/charger")
def charger():
    JEU["etat"] = partie.charger(request.get_json()["fichier"])
    return _repondre()


# Les actions autorisées, et les informations que chacune attend
ACTIONS = {
    "fouiller": (partie.fouiller, ["point"]), "parler": (partie.parler, ["suspect", "message", "indice"]),
    "aller": (partie.aller, ["lieu"]), "convoquer": (partie.convoquer, ["suspect"]), "analyser": (partie.analyser, ["indice"]),
    "combat": (partie.combat, ["gagne", "pv"]), "libre": (partie.libre, ["texte"]), "accuser": (partie.accuser, ["suspect"]),
}


@app.post("/api/action/<nom>")
def action(nom):
    if nom not in ACTIONS:
        return jsonify(erreur="Action inconnue."), 404
    if not JEU["etat"]:
        return jsonify(erreur="Aucune partie en cours. Rechargez la page."), 409
    fonction, champs = ACTIONS[nom]
    d = request.get_json()
    with VERROU:
        JEU["etat"], scene = fonction(JEU["etat"], *[d.get(c) for c in champs])
    return _repondre(scene)


@app.post("/api/raconter")
def raconter():
    """Le narrateur travaille en arrière-plan : le joueur continue à jouer pendant ce temps."""
    etat = JEU["etat"]
    if not etat or etat["fin"]:
        return jsonify(scene={})
    commentaire = partie.commenter(etat, str(request.get_json()["fait"])[:400])
    with VERROU:
        if JEU["etat"]["fichier"] != etat["fichier"]:
            return jsonify(scene={})
        JEU["etat"], scene = partie.noter_commentaire(JEU["etat"], commentaire)
    return _repondre(scene)


@app.post("/api/cle-voix")
def cle_voix():
    """Enregistre ou oublie la clé ElevenLabs. Elle n'est jamais renvoyée au navigateur."""
    cle = request.get_json().get("cle") or ""
    if cle:
        voix.enregistrer_cle(cle)
    else:
        voix.oublier_cle()
    return jsonify(voix=bool(voix.lire_cle()))


@app.post("/api/voix")
def dire():
    d = request.get_json()
    return send_file(voix.dire(str(d["texte"]), d["qui"]), mimetype="audio/mpeg")


@app.errorhandler(voix.ErreurVoix)
def erreur_voix(erreur):
    return jsonify(erreur=str(erreur)), 502


@app.errorhandler(mj.ErreurIA)
def erreur_ia(erreur):
    return jsonify(erreur=str(erreur)), 503


if __name__ == "__main__":
    adresse = f"http://localhost:{PORT}"
    print(f"\n  Brigade Hudson est prêt : {adresse}\n  Gardez cette fenêtre ouverte pendant la partie.\n")
    threading.Timer(1.2, webbrowser.open, [adresse]).start()
    app.run(host="127.0.0.1", port=PORT, threaded=True)
