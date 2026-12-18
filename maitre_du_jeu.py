"""
MAITRE_DU_JEU.PY : le dialogue avec l'IA (Ollama).

Chaque fonction envoie un prompt, vérifie la réponse et la nettoie. Si l'IA
échoue, un texte de secours écrit par Python prend le relais : le jeu ne bloque
jamais. Chaque appel est noté dans journaux/appels.jsonl pour l'analyser.
"""
import json
import random
import re
import time
from datetime import datetime

import ollama

import moteur
import prompts
from config import (
    ADRESSE_OLLAMA, DOSSIER_JOURNAUX, LIENS, NB_ESSAIS, NB_REPLIQUES, PENALITE_REPETITION,
    TAILLE_CONTEXTE, TEMPERATURES, TOP_P,
)


class ErreurIA(Exception):
    """Ollama est injoignable ou le modèle n'est pas installé."""


class ReponseInvalide(Exception):
    """L'IA a répondu, mais la réponse est inutilisable."""


def modeles_installes():
    try:
        return sorted(m.model for m in ollama.Client(host=ADRESSE_OLLAMA, timeout=5).list().models)
    except Exception as erreur:
        raise ErreurIA("Ollama ne répond pas. Ouvrez l'application Ollama, puis réessayez.") from erreur


# ==========================================================================
# NETTOYER LES TEXTES DE L'IA
# ==========================================================================
def nettoyer(texte, mots_max=45):
    """Retire la mise en forme et coupe proprement les textes trop longs ou interrompus."""
    texte = re.sub(r"[*_#`{}\[\]|<>]+", "", str(texte)).replace("\n", " ")
    texte = re.sub(r"[^\x00-\u024F\u2010-\u2027\u20AC]", "", texte)   # caractères étrangers échappés par l'IA
    texte = re.sub(r"\([^)]*\)", "", texte)                      # didascalies entre parenthèses
    texte = re.sub(r"\s+", " ", texte).strip(" \"«»-–—:")
    phrases = re.split(r"(?<=[.!?…])\s+", texte)
    if len(phrases) > 1 and not re.search(r"[.!?…]$", phrases[-1]):
        phrases.pop()                                            # dernière phrase coupée en plein milieu
    garde = []
    for p in phrases:
        if garde and len(" ".join(garde + [p]).split()) > mots_max:
            break
        garde.append(p)
    texte = " ".join(garde)
    if len(texte.split()) > mots_max:
        texte = " ".join(texte.split()[:mots_max]).rstrip(",;:") + "…"
    return moteur.elision(texte)


def trop_complique(texte):
    """Repère le style « poète » : mots compliqués ou comparaisons, que l'on refuse."""
    return bool(re.search(r"\bcomme (un|une|si|des|le|la)\b|\bâme\b|\bécho\b|\bombres?\b|silence (qui|de|lourd)|\bessence\b|suicid", texte.lower()))


def _exiger(condition, message):
    if not condition:
        raise ValueError(message)


def _journaliser(**infos):
    DOSSIER_JOURNAUX.mkdir(exist_ok=True)
    with open(DOSSIER_JOURNAUX / "appels.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps({"date": datetime.now().isoformat(timespec="seconds"), **infos}, ensure_ascii=False) + "\n")


def _verifier(reponse, schema):
    for champ, regle in schema["properties"].items():
        valeur = reponse.get(champ)
        if regle["type"] == "boolean":
            _exiger(isinstance(valeur, bool), f"booléen attendu : {champ}")
        else:
            _exiger(isinstance(valeur, str), f"texte attendu : {champ}")
            _exiger("enum" not in regle or valeur in regle["enum"], f"valeur interdite : {champ} = {valeur}")


def demander(role, modele, systeme, message, schema, controle=None, longueur_max=260):
    """Pose une question à l'IA et retourne un dictionnaire Python."""
    client = ollama.Client(host=ADRESSE_OLLAMA, timeout=180)
    for essai in range(1, NB_ESSAIS + 1):
        debut, contenu, reponse = time.time(), "", None
        try:
            reponse = client.chat(
                model=modele,
                messages=[{"role": "system", "content": systeme}, {"role": "user", "content": message}],
                format=schema,      # Ollama force l'IA à suivre ce schéma JSON
                think=False, keep_alive="30m",
                options={"temperature": TEMPERATURES[role], "top_p": TOP_P, "repeat_penalty": PENALITE_REPETITION,
                         "num_ctx": TAILLE_CONTEXTE, "num_predict": longueur_max, "seed": random.randint(1, 10**6)},
            )
            contenu = reponse.message.content or ""
            donnees = json.loads(contenu)
            _verifier(donnees, schema)
            donnees = controle(donnees) if controle else donnees
            _journaliser(role=role, modele=modele, essai=essai, valide=True, secondes=round(time.time() - debut, 1),
                         tokens_lus=reponse.prompt_eval_count, tokens_ecrits=reponse.eval_count, reponse=donnees)
            return donnees
        except ollama.ResponseError as erreur:
            if erreur.status_code == 404:
                raise ErreurIA(f"Le modèle « {modele} » n'est pas installé. Dans un terminal : ollama pull {modele}") from erreur
            raison = str(erreur)
        except (ValueError, AttributeError, KeyError, TypeError) as erreur:
            raison = str(erreur)
        except Exception as erreur:
            raise ErreurIA("Connexion à Ollama impossible. Vérifiez que l'application Ollama est ouverte.") from erreur
        _journaliser(role=role, modele=modele, essai=essai, valide=False, secondes=round(time.time() - debut, 1),
                     erreur=raison, reponse=contenu[:1500])
    raise ReponseInvalide(role)


# ==========================================================================
# RÔLE 1 : LE SCÉNARISTE
# Python connaît déjà les faits. L'IA les met en phrases, et Python vérifie
# qu'elle ne les a pas changés. Sinon, il garde sa propre version, plus simple.
# ==========================================================================
def ecrire_dossier(modele, sq, avancement=lambda texte, part: None):
    def essayer(prompt, schema, controle, secours, longueur):
        try:
            return demander("scenariste", modele, prompts.SYSTEME_SCENARISTE, prompt, schema, controle, longueur)
        except ReponseInvalide:
            return secours

    v, noms = sq["victime"], [s["nom"] for s in sq["suspects"].values()]
    e = "e" if v["genre"] == "femme" else ""

    # --- l'affaire
    def controle_affaire(d):
        d = {"titre": nettoyer(d["titre"], 7).rstrip("."), "victime": nettoyer(d["victime"], 20), "situation": nettoyer(d["situation"], 80)}
        _exiger(all(d.values()), "champ vide")
        _exiger(all(n.split()[0] in d["situation"] for n in noms + [v["nom"]]), "un nom manque dans la situation")
        _exiger("22" in d["situation"], "l'heure manque dans la situation")
        _exiger(not trop_complique(d["situation"] + d["titre"]), "style trop compliqué")
        return d

    avancement("Ouverture du dossier", 0.1)
    fiches = sq["fiches"]
    liste = ", ".join(f"{s['nom']}, {fiches[c]['profession']}" for c, s in list(sq["suspects"].items())[:2]) + f", et {noms[2]}, {fiches['suspect_3']['profession']}"
    affaire = essayer(prompts.prompt_affaire(sq), prompts.SCHEMA_AFFAIRE, controle_affaire, {
        "titre": sq["milieu"], "victime": f"{v['profession'][0].upper()}{v['profession'][1:]}.",
        "situation": f"Bonjour. La victime s'appelle {v['nom']}. On l'a tué{e} hier soir à 22 heures. Trois personnes étaient là : {liste}. L'une de ces personnes ment.",
    }, 240)

    # --- les suspects : l'IA imagine leur lien avec la victime. Alibis et secrets viennent de Python.
    prenom_v = v["nom"].split()[0]
    famille = r"sœur|frère|cousin|fil(s|le)\b|mari\b|femme|mère|père|oncle|tante|nièce|neveu|famille"     # l'IA se trompe dans les liens de parenté
    secours = {c: random.choice(LIENS).format(v=prenom_v) for c in fiches}

    def controle_liens(d):
        r = {}
        for c in fiches:
            t = nettoyer(d[c], 16)
            ok = prenom_v in t and len(t.split()) <= 18 and re.search(r"\b(je|j'|on|nous|mon|ma|mes|moi)", t.lower().replace("’", "'")) and not trop_complique(t) and not HORS_SUJET.search(t.lower()) and v["nom"] not in t and not re.search(famille, t.lower())
            r[c] = t if ok else secours[c]
        return r

    avancement("Recherche d'informations sur les suspects", 0.45)
    liens = essayer(prompts.prompt_liens(sq), prompts.SCHEMA_LIENS, controle_liens, secours, 150)
    suspects = {c: {**f, "lien": liens[c]} for c, f in fiches.items()}

    # --- les indices
    def controle_indices(d):
        r = {}
        for c, i in sq["indices"].items():
            prenom, t = sq["suspects"][i["accuse"]]["nom"].split()[0], nettoyer(d[c], 18)
            autres = [x.split()[0] for x in noms if x.split()[0] != prenom]
            ok = prenom.lower() in t.lower() and not any(a.lower() in t.lower() for a in autres) and not trop_complique(t) and not HORS_SUJET.search(t.lower())
            r[c] = t if ok else _indice_simple(i["objet"], prenom)
        return r

    avancement("Passage de la police scientifique", 0.75)
    indices = essayer(prompts.prompt_indices(sq), prompts.SCHEMA_INDICES, controle_indices,
                      {c: _indice_simple(i["objet"], sq["suspects"][i["accuse"]]["nom"].split()[0]) for c, i in sq["indices"].items()}, 260)
    avancement("Prêt", 1)
    return {"titre": affaire["titre"], "mobile": moteur.phrase_mobile(sq), "situation": affaire["situation"], "victime": {"description": affaire["victime"]},
            "suspects": suspects, "lieux": sq["noms_lieux"], "indices": indices}


# Une phrase de décor qui parle du meurtre ou d'empreintes donnerait une fausse information au joueur.
HORS_SUJET = re.compile(r"\bmorte?\b|\btuée?\b|meurtre|assassin|empreinte|\bsang\b|coupable|minuit|disparition")
INDICES_SIMPLES = {
    "gant": "Les initiales de {p} sont cousues à l'intérieur.", "lettre": "Elle est signée {p}.", "photo": "On reconnaît {p} à côté de la victime.", "briquet": "Le prénom {p} est gravé dessus.",
    "carnet": "Il appartient à {p}. Une page a été arrachée.", "cassette": "On entend la voix de {p}. Le ton est menaçant.", "ticket": "Il est au nom de {p}, hier soir à 21 h 50.",
    "telephone": "Le dernier appel vient de {p}.", "flacon": "L'étiquette porte le nom de {p}.", "montre": "Elle est à {p}. Elle s'est arrêtée à 22 heures.",
    "lunettes": "Ce sont celles de {p}. Un verre est cassé.", "bague": "Le prénom {p} est gravé à l'intérieur.",
}


def _indice_simple(objet, prenom):
    return moteur.elision(INDICES_SIMPLES[objet].format(p=prenom))


# ==========================================================================
# RÔLE 2 : LE SUSPECT
# ==========================================================================
def comprendre_question(etat, code, message):
    """De quoi parle la question du joueur ? L'IA lit la phrase ; les mots-clés servent de secours."""
    try:
        return demander("lecteur", etat["modele"], prompts.SYSTEME_LECTEUR, prompts.prompt_lecteur(etat, code, message), prompts.schema_lecteur(), None, 20)["sujet"]
    except ReponseInvalide:
        return moteur.sujet_par_mots_cles(message)


def faire_parler(etat, code, message, idee, mot, court=False):
    """Retourne la réplique du suspect et son attitude. « idee » et « mot » viennent de moteur.idee_de_reponse."""
    attitudes = moteur.attitudes_possibles(etat, code)
    secours = {"replique": idee, "attitude": attitudes[0]}
    if mot == "exact":
        return secours

    def controle(d):
        sans_geste = re.sub(r"\*[^*]*\*?", "", d["replique"])            # *sourit* : un geste, pas une parole
        replique = " ".join(re.split(r"(?<=[.!?…])\s+", nettoyer(sans_geste, 20))[:2])
        texte = replique.lower().replace("’", "'")
        _exiger(len(replique) > 1, "réplique vide")
        _exiger(not re.search(r"consigne|\bidée :|je l'ai tuée?|j'ai tué|je suis (le|la) coupable", texte), "le suspect sort de son rôle")
        _exiger(not trop_complique(replique), "style trop compliqué")
        _exiger(mot in (None, "libre") or re.search(mot.lower(), texte), "l'idée importante a disparu")
        return {"replique": replique, "attitude": d["attitude"]}

    try:
        return demander("suspect", etat["modele"], prompts.systeme_suspect(etat, code),
                        prompts.prompt_suspect(etat, code, message, "libre, avec ce que tu sais. N'invente rien." if mot == "libre" else idee, court, NB_REPLIQUES),
                        prompts.schema_replique(attitudes), controle, 90)
    except ReponseInvalide:
        return secours


# ==========================================================================
# RÔLE 3 : L'ARBITRE
# ==========================================================================
MOTS_CLES = {"interroger": ["interrog", "question", "demande à", "parler", "confront"], "analyser": ["analys", "labo"], "accuser": ["accus", "arrête", "inculp"],
             "aller": ["vais", "aller", "rendre", "file à"], "fouiller": ["fouill", "cherch", "examin", "inspect", "regard"]}


def cible_citee(etat, texte):
    mots = re.findall(r"\w+", texte.lower())
    for code, s in etat["suspects"].items():
        if any(len(m) > 2 and m in mots for m in re.findall(r"\w+", s["nom"].lower())):
            return code
    return next((c for c, l in etat["lieux"].items() if l["nom"].lower() in texte.lower()), "aucune")


def comprendre(etat, action):
    """Transforme la phrase du joueur en une action que Python sait appliquer."""
    try:
        a = demander("arbitre", etat["modele"], prompts.SYSTEME_ARBITRE, prompts.prompt_arbitre(etat, action), prompts.schema_arbitre(etat), None, 110)
    except ReponseInvalide:
        type_ = next((t for t, l in MOTS_CLES.items() if any(m in action.lower() for m in l)), "autre")
        a = {"type": type_, "cible": "aucune", "caracteristique": "observation", "geste": "reflechir", "possible": True, "raison": ""}
    attendues = {"interroger": etat["suspects"], "accuser": etat["suspects"], "aller": etat["lieux"]}.get(a["type"])
    if attendues is not None and a["cible"] not in attendues:
        a["cible"] = cible_citee(etat, action)
        if a["cible"] not in attendues and a["type"] != "accuser":
            a["type"] = "autre"
    a["raison"] = nettoyer(a["raison"], 25)
    return a


# ==========================================================================
# RÔLE 4 : LE NARRATEUR
# ==========================================================================
def raconter(etat, fait, pistes):
    """Raconte un fait décidé par Python et choisit 3 pistes."""
    def controle(d):
        recit = nettoyer(d["recit"], 30)
        _exiger(len(recit) > 10, "récit trop court")
        _exiger(not re.search(r"suspect_\d|lieu_\d|fait :|\bsang\b|empreinte|\bindices?\b|\bpreuves?\b", recit.lower()) and not trop_complique(recit), "le narrateur invente ou complique")
        return {"recit": recit, "numeros": [int(d[c]) - 1 for c in ("piste_a", "piste_b", "piste_c")]}

    try:
        r = demander("narrateur", etat["modele"], prompts.SYSTEME_NARRATEUR, prompts.prompt_narrateur(etat, fait, pistes), prompts.schema_narrateur(pistes), controle, 110)
    except ReponseInvalide:
        r = {"recit": "", "numeros": []}
    ordre = list(dict.fromkeys(r["numeros"] + list(range(len(pistes)))))[:3]
    return r["recit"], [pistes[n] for n in ordre]


# ==========================================================================
# RÔLE 5 : L'ÉPILOGUE
# La vérité est toujours écrite par Python : la fin doit être claire.
# ==========================================================================
def ecrire_epilogue(etat):
    c, v = etat["suspects"][etat["coupable"]], etat["victime"]
    verite = f"{c['nom']} a tué {v['nom']}. {etat['mobile']}"

    def controle(d):
        texte = nettoyer(d["epilogue"], 50)
        _exiger(len(texte) > 30, "épilogue trop court")
        _exiger(not trop_complique(texte), "style trop compliqué")
        return texte

    try:
        texte = demander("epilogue", etat["modele"], prompts.SYSTEME_EPILOGUE, prompts.prompt_epilogue(etat), prompts.SCHEMA_EPILOGUE, controle, 180)
    except (ErreurIA, ReponseInvalide):
        texte = etat["fin"]["resume"]
    return {"epilogue": f"{verite} {texte}", "derniere_replique": random.choice(moteur.DERNIERS_MOTS[etat["fin"]["code"]])}
