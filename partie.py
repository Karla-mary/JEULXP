"""
PARTIE.PY : le déroulement d'une partie et les sauvegardes.

C'est le chef d'orchestre : il appelle le moteur (règles) puis l'IA (textes).
Le serveur (serveur.py) n'utilise que ce fichier.
"""
import copy
import json
import re
from datetime import datetime

import maitre_du_jeu as mj
import moteur
import prompts
from config import DOSSIER_SAUVEGARDES, LIEUX_3D


def demarrer(modele, joueur, heros, univers, difficulte, stats, avancement=lambda t, p: None):
    sq = moteur.tirer_squelette(univers)
    dossier = mj.ecrire_dossier(modele, sq, avancement)
    etat = moteur.creer_etat(joueur, heros, univers, difficulte, stats, sq, dossier)
    etat["modele"], etat["fichier"] = modele, _nom_fichier(joueur)
    moteur.noter(etat, f"{joueur} arrive sur la scène de crime.", etat["situation"])
    etat["pistes"] = moteur.pistes_possibles(etat)[:3]
    sauvegarder(etat)
    return etat


def _tour(fonction):
    """Travaille sur une COPIE de l'état : si l'IA plante, la partie reste intacte."""
    def enveloppe(etat, *args, **kwargs):
        if etat["fin"]:
            return etat, {}
        etat = copy.deepcopy(etat)
        scene = fonction(etat, *args, **kwargs) or {}
        code = moteur.verifier_fin(etat)
        if code and not etat["fin"]:
            _conclure(etat, code)
        moteur.completer_pistes(etat)
        sauvegarder(etat)
        return etat, scene
    return enveloppe


@_tour
def fouiller(etat, point):
    """Réponse immédiate, sans IA : fouiller doit rester fluide."""
    phrase, trouvaille = moteur.fouiller(etat, int(point))
    if trouvaille or "rien d'utile" in phrase:
        moteur.noter(etat, phrase)
    return {"phrase": phrase, "trouvaille": trouvaille}


def commenter(etat, fait):
    """Demande au narrateur de raconter un fait. Ne modifie pas la partie."""
    return len(etat["journal"]), mj.raconter(etat, fait, moteur.pistes_possibles(etat))


@_tour
def noter_commentaire(etat, commentaire):
    """Range le récit du narrateur. Si le joueur a agi entre-temps, ses pistes sont périmées : on les ignore."""
    longueur, (recit, pistes) = commentaire
    if recit and longueur:
        etat["journal"][longueur - 1]["recit"] = recit
    if len(etat["journal"]) == longueur:
        etat["pistes"] = pistes
    return {"recit": recit}


@_tour
def parler(etat, suspect, message, indice=None):
    s = etat["suspects"][suspect]
    if indice:
        if not etat["indices"][indice]["trouve"]:
            return {"phrase": "Vous n'avez pas cet indice."}
        i = etat["indices"][indice]
        message = f"Regardez cet objet : {i['nom'].lower()}. {i['description']}"
    message = " ".join(message.split())[:240]
    sujet = None if indice else mj.comprendre_question(etat, suspect, message)
    idee, revelation, jet = moteur.interroger(etat, suspect, message, indice, sujet)
    if revelation:
        # Un moment clé doit être clair : le suspect dit exactement le fait noté dans le dossier.
        r = {"replique": revelation["texte"], "attitude": "calme" if revelation["type"] == "alibi" else "triste"}
    else:
        r = mj.faire_parler(etat, suspect, message, *idee, court=bool(jet and jet["resultat"] == "echec"))
    s["attitude"] = r["attitude"]
    s["dialogue"] += [{"qui": "joueur", "texte": message}, {"qui": "suspect", "texte": r["replique"]}]
    s["questions"] = moteur.questions_possibles(etat, suspect)
    if revelation:
        moteur.noter(etat, f"{s['nom']} {'donne son alibi' if revelation['type'] == 'alibi' else 'avoue son secret'} : {revelation['texte']}")
    return {"replique": r["replique"], "attitude": r["attitude"], "questions": s["questions"], "revelation": revelation, "jet": jet, "tension": s["tension"]}


@_tour
def aller(etat, lieu):
    phrase, arrive = moteur.se_deplacer(etat, lieu)
    moteur.noter(etat, phrase)
    if arrive:
        moteur.tirer_agression(etat)
    fait = f"arrivée, {etat['lieux'][lieu]['nom']}. {prompts.qui_est_ici(etat)}" if arrive else phrase
    return {"phrase": phrase, "arrive": arrive, "fait": fait}


@_tour
def convoquer(etat, suspect):
    phrase = moteur.convoquer(etat, suspect)
    moteur.noter(etat, phrase)
    return {"phrase": phrase, "arrive": True}


@_tour
def analyser(etat, indice):
    if not etat["indices"][indice]["trouve"] or etat["indices"][indice]["analyse"]:
        return {"phrase": "Rien à analyser."}
    phrase = moteur.analyser(etat, indice)
    moteur.noter(etat, phrase)
    return {"phrase": phrase}


@_tour
def combat(etat, gagne, pv):
    phrase = moteur.finir_combat(etat, gagne, pv)
    moteur.noter(etat, phrase)
    return {"phrase": phrase}


@_tour
def libre(etat, texte):
    """Action écrite librement : l'arbitre la comprend, Python tranche, le narrateur raconte."""
    texte = " ".join(texte.split())[:240]
    a = mj.comprendre(etat, texte)
    if not a["possible"]:
        return {"refus": a["raison"] or "C'est impossible dans ce monde."}
    ici = etat["lieux"][etat["lieu"]]
    # Ces actions se jouent dans le décor : on guide le joueur au lieu de les faire à sa place.
    if a["type"] == "fouiller" and etat["lieu"] != moteur.COMMISSARIAT:
        reste = [n for n in range(len(LIEUX_3D[ici["decor"]]["points"])) if n not in ici["fouilles"]]
        cite = next((n for n in reste if any(len(m) > 4 and m in texte.lower() for m in re.findall(r"\w+", LIEUX_3D[ici["decor"]]["points"][n]))), None)
        if cite is not None:
            return {"guide": {"type": "fouiller", "cible": cite}}
    if a["type"] in ("interroger", "aller", "analyser", "accuser"):
        return {"guide": {"type": {"interroger": "parler"}.get(a["type"], a["type"]), "cible": None if a["cible"] == "aucune" else a["cible"]}}
    fait, jet = moteur.action_libre(etat, a["caracteristique"])
    resultat = {"reussite": "réussi", "partielle": "à moitié réussi", "echec": "raté"}[jet["resultat"]]
    recit, etat["pistes"] = mj.raconter(etat, f"le joueur écrit « {texte} », {resultat}.", moteur.pistes_possibles(etat))
    moteur.noter(etat, f"Action « {texte} ». {fait}", recit)
    return {"recit": recit or fait, "jet": jet, "geste": a["geste"]}


@_tour
def accuser(etat, suspect):
    """Accusation confirmée. Si c'est le bon coupable, il peut résister avant l'arrestation."""
    code = moteur.juger(etat, suspect)
    if code in ("aveux", "condamnation") and not etat.get("resiste"):
        etat["resiste"] = suspect
        moteur.lancer_combat(etat, suspect)
        return {"resiste": suspect, "phrase": f"{etat['suspects'][suspect]['nom']} refuse de se laisser arrêter !"}
    _conclure(etat, code, suspect)
    return {}


def _conclure(etat, code, accuse=None):
    moteur.terminer(etat, code, accuse)
    etat["fin"].update(mj.ecrire_epilogue(etat))


# ==========================================================================
# CE QUE LE NAVIGATEUR A LE DROIT DE SAVOIR
# ==========================================================================
def vue(etat):
    """L'état sans les secrets : impossible de tricher en lisant les données de la page."""
    fini = bool(etat["fin"])
    return {
        "joueur": etat["joueur"], "heros": etat["heros"], "titre": etat["titre"], "objectif": etat["objectif"], "stats": etat["stats"],
        "victime": etat["victime"], "situation": etat["situation"], "arme": etat["arme"], "quartier": etat["quartier"],
        "heure": moteur.heure(etat), "minutes": etat["minutes"], "minutes_max": etat["minutes_max"], "pv": etat["pv"], "score": etat["score"],
        "lieu": etat["lieu"], "combat": etat["combat"], "pistes": etat["pistes"], "journal": etat["journal"],
        "cle": etat["cle"]["trouvee"], "requis": moteur.DIFFICULTES[etat["difficulte"]]["preuves"],
        "suspects": {c: {"nom": s["nom"], "modele": s["modele"], "age": s["age"], "profession": s["profession"], "lien": s["lien"], "lieu": s["lieu"],
                         "tension": s["tension"], "niveau": s["niveau"], "attitude": s["attitude"], "dialogue": s["dialogue"][-8:], "questions": s.get("questions") or moteur.questions_possibles(etat, c),
                         "alibi": s["alibi"] if s["niveau"] >= 1 or fini else None, "secret": s["secret"] if s["niveau"] == 2 or fini else None}
                     for c, s in etat["suspects"].items()},
        "lieux": {c: {"nom": l["nom"], "decor": l["decor"], "verrouille": l["verrouille"], "visite": l["visite"], "fouilles": l["fouilles"]} for c, l in etat["lieux"].items()},
        "indices": {c: {"nom": i["nom"], "objet": i["objet"], "description": i["description"], "analyse": i["analyse"],
                        "lien": etat["suspects"][i["accuse"]]["nom"] if i["analyse"] else None}
                    for c, i in etat["indices"].items() if i["trouve"]},
        "fin": {**etat["fin"], "coupable": etat["coupable"], "mobile": etat["mobile"]} if fini else None,
    }


# ==========================================================================
# SAUVEGARDES (automatiques, après chaque action)
# ==========================================================================
def _nom_fichier(joueur):
    propre = re.sub(r"[^a-z0-9]+", "-", joueur.lower()).strip("-") or "partie"
    return f"{propre}-{datetime.now():%Y%m%d-%H%M%S}.json"


def sauvegarder(etat):
    DOSSIER_SAUVEGARDES.mkdir(exist_ok=True)
    chemin = DOSSIER_SAUVEGARDES / etat["fichier"]
    provisoire = chemin.with_suffix(".tmp")
    provisoire.write_text(json.dumps(etat, ensure_ascii=False, indent=1), encoding="utf-8")
    provisoire.replace(chemin)


def lister_sauvegardes():
    parties = []
    for chemin in sorted(DOSSIER_SAUVEGARDES.glob("*.json"), key=lambda c: c.stat().st_mtime, reverse=True)[:12]:
        try:
            e = json.loads(chemin.read_text(encoding="utf-8"))
            if e["version"] != 3:       # partie d'une ancienne version du jeu, aux règles différentes
                continue
            parties.append({"fichier": chemin.name, "titre": e["titre"], "joueur": e["joueur"], "statut": e["fin"]["nom"] if e["fin"] else f"{moteur.heure(e)}, {e['lieux'][e['lieu']]['nom']}"})
        except (ValueError, KeyError, TypeError):
            continue
    return parties


def charger(fichier):
    if not re.fullmatch(r"[\w-]+\.json", fichier):
        raise ValueError("nom de fichier invalide")
    return json.loads((DOSSIER_SAUVEGARDES / fichier).read_text(encoding="utf-8"))
