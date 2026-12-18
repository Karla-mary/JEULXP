"""
MOTEUR.PY : les règles du jeu, en Python pur.

Idée centrale du projet : PYTHON DÉCIDE, L'IA RACONTE.
Le coupable, l'emplacement des indices, le temps, les points de vie et la fin
sont calculés ici. L'IA ne modifie jamais ces valeurs.

L'état d'une partie est un dictionnaire appelé `etat`, facile à sauvegarder.
"""
import random
import re

from config import (
    ALIBIS, ARMES, CARACTERES, CARACTERISTIQUES, DIFFICULTES, DUREES, LIEUX_3D, MODELES_SUSPECTS, NOMS, OBJETS, PRENOMS_VICTIME,
    PV_MAX, QUARTIERS, RAISONS, REMARQUES, SECRETS_COUPABLE, SECRETS_INNOCENTS, UNIVERS,
)

COMMISSARIAT = "commissariat"
SUSPECTS = ["suspect_1", "suspect_2", "suspect_3"]
SEUIL_ALIBI, SEUIL_SECRET = 30, 75      # tension à atteindre pendant un interrogatoire
ATTITUDES = ["calme", "nerveux", "en_colere", "triste", "moqueur"]


# ==========================================================================
# 1. CRÉER L'AFFAIRE
# ==========================================================================
def _accord(texte, genre):
    """« masculin|féminin » : garde la bonne version."""
    versions = texte.split("|") if isinstance(texte, str) else texte
    return versions[-1] if genre == "femme" else versions[0]


def elision(texte):
    """« de Arthur » devient « d'Arthur »."""
    return re.sub(r"\b([DdQq]u?)e (?=[AEIOUÉ][a-zé])", r"\1'", texte)


def tirer_squelette(univers):
    """Tire au hasard l'ossature de l'affaire AVANT d'appeler l'IA.

    Python choisit le coupable et la place des indices : chaque enquête a donc
    toujours une solution. L'IA habille ensuite ce plan.
    """
    modeles = random.sample(list(MODELES_SUSPECTS), 3)
    noms = random.sample(NOMS, 4)
    genre_victime = random.choice(["homme", "femme"])
    coupable = random.choice(SUSPECTS)
    innocents = [s for s in SUSPECTS if s != coupable]
    random.shuffle(innocents)
    decors = random.sample(list(LIEUX_3D), 4)
    objets = random.sample(list(OBJETS), 6)
    lieux = [f"lieu_{i + 1}" for i in range(4)]

    # (lieu, suspect désigné) : 4 indices sur 6 désignent le coupable, 2 sont des fausses pistes.
    plan = [("lieu_1", coupable), ("lieu_1", innocents[0]), ("lieu_2", coupable),
            ("lieu_3", innocents[1]), ("lieu_3", coupable), ("lieu_4", coupable)]
    points_libres = {l: random.sample(range(6), 6) for l in lieux}

    theme = UNIVERS[univers]
    victime = {"nom": f"{random.choice(PRENOMS_VICTIME[genre_victime])} {noms[3]}", "genre": genre_victime, "profession": _accord(theme["victime"], genre_victime)}
    suspects = {s: {"modele": m, "nom": f"{random.choice(MODELES_SUSPECTS[m]['prenoms'])} {n}", "genre": MODELES_SUSPECTS[m]["genre"], "age": MODELES_SUSPECTS[m]["age"]}
                for s, m, n in zip(SUSPECTS, modeles, noms)}

    return {
        "univers": univers, "milieu": theme["nom"], "quartier": random.choice(QUARTIERS), "arme": random.choice(ARMES), "coupable": coupable,
        "fiches": _tirer_fiches(theme, suspects, victime, coupable), "noms_lieux": {l: theme["lieux"][d] for l, d in zip(lieux, decors)}, "victime": victime,
        "suspects": suspects,
        "decors": dict(zip(lieux, decors)),
        # Où se trouve chaque suspect au début de l'enquête
        "places": dict(zip(SUSPECTS, random.sample(["lieu_1", "lieu_2", "lieu_3"], 3))),
        "indices": {f"indice_{i + 1}": {"objet": o, "lieu": l, "accuse": a, "point": points_libres[l].pop()}
                    for i, (o, (l, a)) in enumerate(zip(objets, plan))},
        "cle": {"lieu": "lieu_2", "point": points_libres["lieu_2"].pop(), "ouvre": "lieu_4"},
    }


def _tirer_fiches(theme, suspects, victime, coupable):
    """Les faits de chaque suspect. L'IA les joue, mais ne peut pas les changer."""
    v = victime["nom"].split()[0]
    debuts_alibi = ["À 22 heures ?", "Hier soir ?", "À cette heure-là ?"]
    debuts_secret = ["Bon, d'accord.", "Très bien, je vais tout vous dire.", "J'ai peur, mais voilà la vérité."]
    secrets = iter(random.sample(SECRETS_INNOCENTS, 2))
    temoin = random.choice([s for s in SUSPECTS if s != coupable])      # un seul innocent a un témoin
    tirages = [random.sample(liste, 3) for liste in (theme["roles"], CARACTERES, ALIBIS, REMARQUES, RAISONS)]
    fiches = {}
    for n, (code, role, caractere, alibi, remarque, raison) in enumerate(zip(SUSPECTS, *tirages)):
        genre = suspects[code]["genre"]
        secret = random.choice(SECRETS_COUPABLE) if code == coupable else next(secrets)
        autre = suspects[random.choice([s for s in SUSPECTS if s != code])]
        textes = {
            "profession": _accord(role, genre), "personnalite": _accord(caractere, genre),
            "alibi": f"{debuts_alibi[n]} {alibi}", "secret": f"{debuts_secret[n]} {_accord(secret, genre)}",
            "remarque": _accord(remarque, victime["genre"]), "mefiance": "{x}", "raison": _accord(raison, autre["genre"]),
        }
        fiches[code] = {c: elision(t.format(v=v, x=autre["nom"].split()[0])) for c, t in textes.items()}
        fiches[code]["temoin"] = code == temoin
    return fiches


def phrase_mobile(sq):
    """Pourquoi le coupable a tué, en une phrase simple."""
    c, v = sq["suspects"][sq["coupable"]], sq["victime"]
    return elision(random.choice(UNIVERS[sq["univers"]]["mobiles"]).format(c=c["nom"].split()[0], v=v["nom"].split()[0]))


def creer_etat(joueur, heros, univers, difficulte, stats, sq, dossier):
    """Assemble le plan (Python) et les textes (IA) en un état de partie."""
    reglage = DIFFICULTES[difficulte]
    lieux = {COMMISSARIAT: {"nom": "Commissariat", "decor": COMMISSARIAT, "verrouille": False, "visite": False, "fouilles": []}}
    for cle, decor in sq["decors"].items():
        lieux[cle] = {"nom": dossier["lieux"][cle], "decor": decor, "verrouille": cle == "lieu_4",
                      "visite": cle == "lieu_1", "fouilles": []}
    return {
        "version": 3, "joueur": joueur, "heros": heros, "univers": univers, "difficulte": difficulte, "stats": dict(stats),
        "titre": dossier["titre"], "milieu": sq["milieu"], "quartier": sq["quartier"], "arme": sq["arme"],
        "mobile": dossier["mobile"], "coupable": sq["coupable"],
        "victime": {**sq["victime"], **dossier["victime"]}, "situation": dossier["situation"],
        "objectif": f"Trouver qui a tué {sq['victime']['nom']} et réunir au moins {reglage['preuves']} preuves.",
        "suspects": {s: {**sq["suspects"][s], **dossier["suspects"][s], "lieu": sq["places"][s], "tension": 0, "niveau": 0,
                         "attitude": "calme", "dialogue": []} for s in SUSPECTS},
        "lieux": lieux,
        "indices": {c: {**i, "nom": OBJETS[i["objet"]].split(" ", 1)[1].capitalize(), "description": dossier["indices"][c],
                        "trouve": False, "analyse": False} for c, i in sq["indices"].items()},
        "cle": {**sq["cle"], "nom": "Clé étiquetée", "trouvee": False},
        "lieu": "lieu_1", "pv": PV_MAX, "minutes": 0, "minutes_max": reglage["heures"] * 60, "score": 0, "avantage": 0,
        "combat": None, "derniere_agression": 0, "agressions": 0,
        "journal": [], "pistes": [], "fin": None,
    }


# ==========================================================================
# 2. TEMPS ET DÉ
# ==========================================================================
def passer_temps(etat, action):
    minutes = DUREES[action]
    if action in ("fouiller", "analyser"):
        minutes -= 2 * etat["stats"]["observation"]
    etat["minutes"] += max(5, minutes)


def lancer_de(etat, caracteristique):
    """Dé à 20 faces + caractéristique + avantage, comparé au seuil de difficulté."""
    de, stat, avantage = random.randint(1, 20), etat["stats"][caracteristique], etat["avantage"]
    etat["avantage"] = 0
    seuil, total = DIFFICULTES[etat["difficulte"]]["seuil"], de + stat + avantage
    if de == 20 or total >= seuil:
        resultat = "reussite"
    elif de != 1 and total >= seuil - 4:
        resultat = "partielle"
    else:
        resultat = "echec"
    return {"de": de, "stat": stat, "avantage": avantage, "total": total, "seuil": seuil,
            "caracteristique": CARACTERISTIQUES[caracteristique]["nom"], "resultat": resultat}


# ==========================================================================
# 3. LES ACTIONS
# Chaque fonction retourne la phrase exacte de ce qui s'est passé.
# ==========================================================================
def fouiller(etat, point):
    """Le joueur examine un endroit précis du décor. Retourne (phrase, trouvaille)."""
    lieu = etat["lieux"][etat["lieu"]]
    endroit = LIEUX_3D[lieu["decor"]]["points"][point]
    if point in lieu["fouilles"]:
        return f"Vous avez déjà fouillé cet endroit : {endroit}.", None
    passer_temps(etat, "fouiller")
    lieu["fouilles"].append(point)

    cle = etat["cle"]
    if cle["lieu"] == etat["lieu"] and cle["point"] == point:
        cle["trouvee"] = True
        etat["score"] += 10
        nom = etat["lieux"][cle["ouvre"]]["nom"]
        return f"Fouille ({endroit}) : une clé, avec une étiquette « {nom} ».", {"type": "cle", "objet": "cle", "nom": cle["nom"], "description": f"L'étiquette indique « {nom} »."}
    for code, indice in etat["indices"].items():
        if indice["lieu"] == etat["lieu"] and indice["point"] == point:
            indice["trouve"] = True
            etat["score"] += 10
            return (f"Fouille ({endroit}) : {OBJETS[indice['objet']]}. {indice['description']}",
                    {"type": "indice", "code": code, "objet": indice["objet"], "nom": indice["nom"], "description": indice["description"]})
    return f"Fouille ({endroit}) : rien d'utile.", None


def se_deplacer(etat, cible):
    """Retourne (phrase, arrive)."""
    lieu = etat["lieux"][cible]
    if lieu["verrouille"]:
        if not etat["cle"]["trouvee"]:
            return f"« {lieu['nom']} » est fermé à clé. Il faut d'abord trouver la clé.", False
        lieu["verrouille"] = False
        phrase = f"La clé marche. « {lieu['nom']} » est ouvert."
    else:
        phrase = f"Arrivée : {lieu['nom']}."
    passer_temps(etat, "aller")
    if not lieu["visite"]:
        lieu["visite"] = True
        etat["score"] += 5
    etat["lieu"] = cible
    return phrase, True


def convoquer(etat, suspect):
    """Fait venir un suspect en salle d'interrogatoire."""
    passer_temps(etat, "convoquer")
    for s in etat["suspects"].values():        # un seul suspect à la fois dans la salle
        if s["lieu"] == COMMISSARIAT:
            s["lieu"] = s.get("retour", "lieu_1")
    s = etat["suspects"][suspect]
    s["retour"], s["lieu"] = s["lieu"], COMMISSARIAT
    etat["lieu"] = COMMISSARIAT
    etat["lieux"][COMMISSARIAT]["visite"] = True
    return f"{s['nom']} est en salle d'interrogatoire."


# Les sujets possibles d'une question au suspect. L'IA lit la question et choisit le sujet.
SUJETS = {
    "alibi": "où il était hier soir, ce qu'il faisait, comment s'est passée sa soirée",
    "confirmer": "si quelqu'un peut confirmer son alibi, s'il était seul, s'il a un témoin",
    "lien": "s'il connaissait la victime, ce qu'il pensait d'elle, leur relation",
    "soupcon": "qui a pu tuer, qui il soupçonne, si la victime avait des ennemis ou des problèmes avec quelqu'un",
    "autre_suspect": "ce qu'il pense d'un autre suspect, appelé par son nom",
    "argent": "l'argent, les dettes, son travail",
    "dispute": "une dispute entre lui et la victime",
    "vu": "ce qu'il a vu, entendu ou remarqué d'étrange",
    "aveu": "s'il a tué la victime, s'il est coupable",
    "mensonge": "pourquoi il a menti",
    "cache": "s'il cache quelque chose",
    "regret": "s'il regrette quelque chose",
    "emotion": "pourquoi il est nerveux, stressé, s'il a peur",
    "autre": "tout le reste, même ce qui n'a rien à voir avec l'enquête",
}
# L'ancienne méthode, gardée en secours si l'IA ne répond pas : chercher des mots-clés.
MOTS_DES_SUJETS = [
    ("aveu", r"vous (avez|l'avez) tu|êtes (le|la) coupable|avouez|c'est vous"),
    ("mensonge", r"menti|mentez|mensonge"),
    ("confirmer", r"confirmer|témoin|prouver"),
    ("dispute", r"disput|bagarre|en colère"),
    ("argent", r"argent|dettes?|travail"),
    ("cache", r"cache"),
    ("regret", r"regrett"),
    ("alibi", r"alibi|o[uù] (étiez|etiez|étais|etais|est-ce)|22 ?h|hier soir|journée d|que faisiez|soir du meurtre|soir-là"),
    ("soupcon", r"vouloir|qui a (fait|pu|tué)|à votre avis|soupçonn|ennemi|tueur|coupable|assassin"),
    ("vu", r"bizarre|étrange|remarqué|entendu|vu quelque"),
    ("lien", r"connaissi|connu|rapports?|relation|\bami"),
    ("emotion", r"stress|nerveu|peur"),
]


def sujet_par_mots_cles(message):
    q = message.lower().replace("’", "'")
    return next((sujet for sujet, motif in MOTS_DES_SUJETS if re.search(motif, q)), "autre")


def suspect_nomme(etat, suspect, message):
    """Le prénom d'un autre suspect cité dans la question, ou None."""
    return next((x["nom"].split()[0] for c, x in etat["suspects"].items() if c != suspect and x["nom"].split()[0].lower() in message.lower()), None)


def interroger(etat, suspect, message, indice=None, sujet="autre"):
    """Fait monter la tension d'un suspect. Retourne (idée de réponse pour l'IA, révélation, jet)."""
    s = etat["suspects"][suspect]
    passer_temps(etat, "parler")
    jet, touche = None, False
    if indice:
        touche = etat["indices"][indice]["accuse"] == suspect
        deja = indice in s.setdefault("montres", [])
        s["montres"].append(indice)
        gain = 3 if deja else 35 if touche else 4
    else:
        jet = lancer_de(etat, "empathie")
        gain = {"reussite": 20, "partielle": 12, "echec": 5}[jet["resultat"]]
    if etat["lieu"] == COMMISSARIAT:
        gain = round(gain * 1.35)              # la salle d'interrogatoire met la pression
    s["tension"] = min(100, s["tension"] + gain)

    # Demander « où étiez-vous ? » donne toujours l'alibi : une question claire a une réponse claire.
    if s["niveau"] == 0 and (s["tension"] >= SEUIL_ALIBI or (not indice and sujet == "alibi")):
        s["niveau"], s["tension"] = 1, max(s["tension"], SEUIL_ALIBI)
        etat["score"] += 5
        return None, {"type": "alibi", "texte": s["alibi"]}, jet
    if s["niveau"] == 1 and s["tension"] >= SEUIL_SECRET:
        s["niveau"] = 2
        etat["score"] += 15
        return None, {"type": "secret", "texte": s["secret"]}, jet
    return idee_de_reponse(etat, suspect, sujet, message, indice, touche), None, jet


def idee_de_reponse(etat, suspect, sujet, message, indice=None, touche=False):
    """Python donne l'idée, l'IA trouve les mots. Le suspect reste ainsi cohérent du début à la fin.

    Retourne (idée, mot à garder). L'idée est une phrase que le suspect peut dire telle
    quelle : si l'IA perd le mot important, c'est cette phrase qui est utilisée."""
    s, v = etat["suspects"][suspect], etat["victime"]["nom"].split()[0]
    avoue = s["niveau"] == 2
    if indice and touche:
        return random.choice([("C'est à moi, oui. Mais ça ne prouve rien.", None), ("Je l'ai perdu il y a longtemps.", None), (f"Je l'avais prêté à {v}.", "prêt|donné")])
    if indice:
        return "Ce n'est pas à moi. Je ne sais rien là-dessus.", "pas"
    nomme = suspect_nomme(etat, suspect, message)
    if nomme and sujet in ("soupcon", "autre_suspect", "autre", "lien"):
        sujet = "autre_suspect"
    elif sujet == "autre_suspect":          # l'IA a cru voir un nom, mais aucun suspect n'est cité
        sujet = "soupcon"
    soupcon = (elision(f"Je me méfie de {s['mefiance']}. {s['raison']}"), s["mefiance"])
    idees = {
        "alibi": (s["secret"] if avoue else s["alibi"], "exact"),
        "confirmer": ("Oui, il y a des témoins. Vous pouvez vérifier.", "exact") if s["temoin"] else ("Non, personne ne peut le confirmer.", "exact"),
        "lien": (s["lien"], None),
        "soupcon": soupcon,
        "autre_suspect": soupcon if nomme == s["mefiance"] else (f"Je n'ai rien à reprocher à {nomme}.", None),
        "argent": ("Tout va bien. On peut parler d'autre chose ?", None) if re.search("argent|travail", s["secret"]) and not avoue else ("Non, je n'ai pas de problème d'argent.", "non|pas"),
        "dispute": ("Non. Enfin... non, pas du tout.", "non") if "dispute" in s["secret"] and not avoue else (f"Non, je m'entendais bien avec {v}.", "non|bien"),
        "vu": (f"Hier, dans la journée, {s['remarque']}", "inqui|téléphone|appel|du mal"),
        "aveu": ("Non. Je n'ai tué personne.", "non|pas|jamais|personne"),
        "mensonge": ("J'avais peur qu'on m'accuse.", "peur|accus") if avoue else ("Je ne mens pas.", "pas|non"),
        "cache": ("Non, j'ai tout dit maintenant.", "tout") if avoue else ("Non, rien. Pourquoi cette question ?", "non|rien"),
        "regret": (f"Je regrette de ne pas avoir aidé {v}.", "regrett|aid"),
        "emotion": (f"C'est normal. {v} vient de mourir.", None),
    }
    if sujet in idees:
        return idees[sujet]
    if re.match(r"(où|quand|combien|quel)", message.lower()):
        return "Je n'en sais rien.", "sais|idée|rien"
    return "Je ne sais pas quoi vous répondre.", "libre"


def attitudes_possibles(etat, suspect):
    """L'IA choisit l'attitude, parmi celles qui vont avec le caractère et la tension du moment."""
    s = etat["suspects"][suspect]
    liste = ["calme", "nerveux"] if s["tension"] < 35 else ["nerveux", "en_colere", "calme"] if s["tension"] < 65 else ["nerveux", "en_colere", "triste"]
    if s["personnalite"].startswith("moqueu") and s["tension"] < 65:
        liste.append("moqueur")
    return random.sample(liste, len(liste))    # ordre mélangé : un petit modèle prend souvent le même rang


def questions_possibles(etat, suspect):
    """Des questions simples, adaptées à ce que le joueur sait déjà."""
    s, v = etat["suspects"][suspect], etat["victime"]["nom"].split()[0]
    autres = [x["nom"].split()[0] for c, x in etat["suspects"].items() if c != suspect]
    if s["niveau"] == 0:
        liste = ["Où étiez-vous hier soir à 22 heures ?"] + random.sample([f"Vous connaissiez bien {v} ?", f"Qui pouvait en vouloir à {v} ?", "Vous avez vu quelque chose de bizarre ?"], 3)
    elif s["niveau"] == 1:
        liste = random.sample(["Quelqu'un peut confirmer votre alibi ?", "Vous me cachez quelque chose ?", f"Vous vous êtes disputé avec {v} ?" if s["genre"] == "homme" else f"Vous vous êtes disputée avec {v} ?", "Vous aviez besoin d'argent ?", f"Que pensez-vous de {autres[0]} ?", f"Que pensez-vous de {autres[1]} ?"], 6)
    else:
        liste = random.sample(["Pourquoi avoir menti ?", f"Vous avez tué {v} ?", "Qui a fait ça, à votre avis ?", f"{autres[0]} vous fait peur ?", "Vous regrettez quelque chose ?"], 5)
    posees = {r["texte"] for r in s["dialogue"] if r["qui"] == "joueur"}
    return ([q for q in liste if q not in posees] + [q for q in liste if q in posees])[:3]


def analyser(etat, code):
    """Le laboratoire dit à qui mène un indice."""
    indice = etat["indices"][code]
    passer_temps(etat, "analyser")
    indice["analyse"] = True
    etat["score"] += 5
    return f"Résultat du laboratoire : {OBJETS[indice['objet']]} mène à {etat['suspects'][indice['accuse']]['nom']}."


def action_libre(etat, caracteristique):
    """Action écrite par le joueur. Retourne (fait imposé au narrateur, jet)."""
    passer_temps(etat, "libre")
    jet = lancer_de(etat, caracteristique)
    if jet["resultat"] == "reussite":
        etat["avantage"] = 4
        return "L'action réussit et donne un avantage au joueur pour la suite. Elle ne révèle aucun indice.", jet
    if jet["resultat"] == "partielle":
        return "L'action réussit à moitié, avec une petite complication.", jet
    if caracteristique == "sang_froid":
        etat["pv"] = max(1, etat["pv"] - 1)
        return "L'action échoue et le joueur se fait un peu mal.", jet
    return "L'action échoue, sans conséquence grave.", jet


# ==========================================================================
# 4. LES AGRESSIONS
# Python décide quand elles arrivent. Le combat se joue en temps réel à l'écran.
# ==========================================================================
def tirer_agression(etat):
    """À l'arrivée dans un lieu, un inconnu masqué peut attaquer."""
    reglage = DIFFICULTES[etat["difficulte"]]
    if etat["lieu"] in (COMMISSARIAT, "lieu_1") or etat["agressions"] >= 2 or etat["minutes"] - etat["derniere_agression"] < 120:
        return False
    if random.random() > reglage["agression"]:
        return False
    return lancer_combat(etat, "agresseur")


def lancer_combat(etat, adversaire):
    reglage = DIFFICULTES[etat["difficulte"]]
    etat["agressions"] += 1
    etat["derniere_agression"] = etat["minutes"]
    etat["combat"] = {"adversaire": adversaire, "pv": reglage["ennemi_pv"], "degats": reglage["degats"],
                      "force": 1 + (etat["stats"]["sang_froid"] >= 4)}
    return True


def finir_combat(etat, gagne, pv):
    """Le navigateur annonce le résultat, Python le vérifie et l'applique."""
    if not etat["combat"]:
        return "Aucun combat en cours."
    etat["combat"] = None
    etat["pv"] = max(0, min(etat["pv"], int(pv)))
    if gagne and etat["pv"] > 0:
        etat["score"] += 15
        etat["pv"] = min(PV_MAX, etat["pv"] + 2)
        return "L'agresseur est maîtrisé. C'est un homme de main : il refuse de dire qui l'envoie."
    etat["pv"] = 0
    return "Vous êtes à terre."


# ==========================================================================
# 5. PISTES ET MÉMOIRE
# ==========================================================================
def pistes_possibles(etat):
    """Liste les actions utiles en ce moment. L'IA en choisit trois et les formule."""
    pistes = []
    ici = etat["lieux"][etat["lieu"]]
    if etat["lieu"] != COMMISSARIAT:
        for n, endroit in enumerate(LIEUX_3D[ici["decor"]]["points"]):
            if n not in ici["fouilles"]:
                pistes.append({"type": "fouiller", "cible": n, "texte": f"Fouiller ici : {endroit}"})
        random.shuffle(pistes)
        pistes = pistes[:2]
    for code, s in etat["suspects"].items():
        if s["niveau"] < 2 and s["lieu"] == etat["lieu"]:
            pistes.insert(0, {"type": "parler", "cible": code, "texte": f"Interroger {s['nom']}"})
    if any(i["trouve"] and not i["analyse"] for i in etat["indices"].values()):
        pistes.append({"type": "analyser", "cible": None, "texte": "Envoyer un indice au laboratoire"})
    for code, l in etat["lieux"].items():
        if code not in (etat["lieu"], COMMISSARIAT) and (not l["verrouille"] or etat["cle"]["trouvee"]) and not l["visite"]:
            pistes.append({"type": "aller", "cible": code, "texte": f"Se rendre ici : {l['nom']}"})
    for code, s in etat["suspects"].items():
        if s["niveau"] < 2 and s["lieu"] != etat["lieu"]:
            pistes.append({"type": "convoquer", "cible": code, "texte": f"Convoquer {s['nom']} au commissariat"})
    return pistes[:6] or [{"type": "accuser", "cible": None, "texte": "Porter une accusation"}]


def piste_valide(etat, p):
    """Une piste peut devenir impossible après une action : endroit déjà fouillé, suspect déplacé..."""
    s = etat["suspects"].get(p["cible"]) if p["type"] in ("parler", "convoquer") else None
    if s:
        return s["niveau"] < 2 and (s["lieu"] == etat["lieu"]) == (p["type"] == "parler")
    if p["type"] == "fouiller":
        ici = etat["lieux"][etat["lieu"]]
        return etat["lieu"] != COMMISSARIAT and p["cible"] not in ici["fouilles"] and p["texte"].endswith(LIEUX_3D[ici["decor"]]["points"][p["cible"]])
    if p["type"] == "aller":
        return p["cible"] != etat["lieu"]
    if p["type"] == "analyser":
        return any(i["trouve"] and not i["analyse"] for i in etat["indices"].values())
    return True


def completer_pistes(etat):
    """Garde les pistes encore valides et en ajoute pour en avoir toujours trois."""
    garde = [p for p in etat["pistes"] if piste_valide(etat, p)]
    for p in pistes_possibles(etat):
        if len(garde) < 3 and all((p["type"], p["cible"]) != (g["type"], g["cible"]) for g in garde):
            garde.append(p)
    etat["pistes"] = garde[:3]


def noter(etat, phrase, recit=""):
    """Le journal est la mémoire exacte du jeu : `phrase` est toujours écrite par Python."""
    etat["journal"].append({"heure": heure(etat), "lieu": etat["lieux"][etat["lieu"]]["nom"], "phrase": phrase, "recit": recit})


def heure(etat):
    m = 8 * 60 + etat["minutes"]
    return f"{m // 60 % 24:02d}:{m % 60:02d}"


# ==========================================================================
# 6. LA FIN
# ==========================================================================
FINS = {
    "aveux": {"victoire": True, "nom": "Aveux complets", "resume": "Vous aviez assez de preuves : le coupable avoue tout."},
    "condamnation": {"victoire": True, "nom": "Affaire classée", "resume": "Le coupable n'avoue pas, mais vos preuves suffisent : il va en prison."},
    "non_lieu": {"victoire": False, "nom": "Faute de preuves", "resume": "C'était la bonne personne, mais il manquait des preuves : elle ressort libre."},
    "erreur": {"victoire": False, "nom": "Erreur judiciaire", "resume": "Vous avez arrêté une personne innocente. Le vrai coupable s'enfuit."},
    "hors_service": {"victoire": False, "nom": "Hors service", "resume": "Vous êtes trop blessé pour continuer l'enquête."},
    "affaire_froide": {"victoire": False, "nom": "Affaire non résolue", "resume": "Le temps est écoulé. Le coupable n'a pas été trouvé."},
}


# La toute dernière phrase : dite par la personne arrêtée, ou par la capitaine si personne ne l'est.
DERNIERS_MOTS = {
    "aveux": ["Je ne voulais pas que ça finisse comme ça.", "D'accord. C'était moi.", "J'aurais dû dire la vérité dès le début."],
    "condamnation": ["Vous n'avez rien compris. Je n'ai rien fait !", "Vous le regretterez."],
    "non_lieu": ["Je vous avais dit que vous n'aviez rien contre moi.", "Bonne chance pour la suite, inspecteur."],
    "erreur": ["Vous vous trompez de personne !", "Ce n'est pas moi ! Cherchez encore !"],
    "hors_service": ["Reposez-vous. Quelqu'un d'autre prend l'affaire."],
    "affaire_froide": ["Donnez-moi le dossier. C'est terminé."],
}


def compter_preuves(etat, suspect):
    preuves = sum(1 for i in etat["indices"].values() if i["trouve"] and i["accuse"] == suspect)
    return preuves + (suspect == etat["coupable"] and etat["suspects"][suspect]["niveau"] == 2)


def juger(etat, suspect):
    requis, preuves = DIFFICULTES[etat["difficulte"]]["preuves"], compter_preuves(etat, suspect)
    if suspect != etat["coupable"]:
        return "erreur"
    if preuves < requis:
        return "non_lieu"
    return "aveux" if etat["suspects"][suspect]["niveau"] == 2 and preuves > requis else "condamnation"


def verifier_fin(etat):
    if etat["pv"] <= 0:
        return "hors_service"
    if etat["minutes"] >= etat["minutes_max"]:
        return "affaire_froide"
    return None


def terminer(etat, code, accuse=None):
    score = etat["score"]
    if code in ("aveux", "condamnation"):
        score += 50 + (etat["minutes_max"] - etat["minutes"]) // 10 + 2 * etat["pv"] + (30 if code == "aveux" else 0)
    if code == "erreur":
        score = max(0, score - 20)
    etat["score"] = round(score * DIFFICULTES[etat["difficulte"]]["bonus"])
    etat["combat"] = None
    etat["fin"] = {"code": code, "accuse": accuse, **FINS[code]}
