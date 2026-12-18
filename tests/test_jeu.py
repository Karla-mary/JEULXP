"""
Tests automatiques des règles, sans IA (voir faux_ollama.py).
    pip install pytest   puis   pytest
"""
import json
import random
import sys
from pathlib import Path

import pytest

sys.path[:0] = [str(Path(__file__).parent.parent), str(Path(__file__).parent)]

import faux_ollama
import maitre_du_jeu as mj
import moteur
import partie
import prompts
import serveur
import voix
from config import UNIVERS

MODELE = "faux-modele:test"
STATS = {"observation": 3, "empathie": 3, "sang_froid": 3}


@pytest.fixture(autouse=True)
def faux_serveur(monkeypatch, tmp_path):
    s = faux_ollama.lancer(0)
    monkeypatch.setattr(mj, "ADRESSE_OLLAMA", f"http://127.0.0.1:{s.server_address[1]}")
    monkeypatch.setattr(mj, "DOSSIER_JOURNAUX", tmp_path / "journaux")
    monkeypatch.setattr(partie, "DOSSIER_SAUVEGARDES", tmp_path / "sauvegardes")
    faux_ollama.PANNES.clear()
    random.seed(1)
    yield
    s.shutdown()


@pytest.fixture
def etat():
    return partie.demarrer(MODELE, "Morgan Reyes", "inspecteur", "loto", "normal", STATS)


def test_chaque_affaire_a_une_solution():
    for n in range(300):
        s = moteur.tirer_squelette(list(UNIVERS)[n % len(UNIVERS)])
        assert sum(i["accuse"] == s["coupable"] for i in s["indices"].values()) == 4
        prenoms = [x["nom"].split()[0] for x in s["suspects"].values()] + [s["victime"]["nom"].split()[0]]
        assert len(set(prenoms)) == 4
        assert not any("{" in t for f in s["fiches"].values() for t in f.values() if isinstance(t, str))
        caches = [(i["lieu"], i["point"]) for i in s["indices"].values()] + [(s["cle"]["lieu"], s["cle"]["point"])]
        assert len(set(caches)) == 7 and s["cle"]["lieu"] != s["cle"]["ouvre"]
        assert len({x["nom"] for x in s["suspects"].values()} | {s["victime"]["nom"]}) == 4


def test_la_cle_trouvee_tot_ouvre_la_porte_plus_tard(etat):
    etat, scene = partie.aller(etat, "lieu_4")
    assert not scene["arrive"] and etat["lieu"] == "lieu_1"
    etat, _ = partie.aller(etat, "lieu_2")
    etat["combat"] = None
    etat, scene = partie.fouiller(etat, etat["cle"]["point"])
    assert scene["trouvaille"]["type"] == "cle"
    etat, _ = partie.parler(etat, "suspect_1", "Bonjour")
    etat, scene = partie.aller(etat, "lieu_4")
    assert scene["arrive"] and etat["lieu"] == "lieu_4"


def test_les_secrets_ne_fuient_pas(etat):
    """Ni le navigateur, ni le narrateur, ni le suspect ne reçoivent la solution."""
    donnees = json.dumps(partie.vue(etat), ensure_ascii=False)
    assert "coupable" not in donnees and etat["mobile"] not in donnees
    assert all(s["secret"] not in donnees for s in etat["suspects"].values()) and "mefiance" not in donnees and "temoin" not in donnees
    assert "coupable" not in prompts.decrire_etat(etat)
    p = prompts.systeme_suspect(etat, etat["coupable"]) + prompts.prompt_suspect(etat, etat["coupable"], "Bonjour", "Je ne sais pas.", False, 6)
    assert etat["suspects"][etat["coupable"]]["secret"] not in p


def test_les_pistes_sont_toujours_jouables(etat):
    for _ in range(3):
        etat, _ = partie.fouiller(etat, next(p["cible"] for p in etat["pistes"] + moteur.pistes_possibles(etat) if p["type"] == "fouiller"))
        assert 1 <= len(etat["pistes"]) <= 3 and all(moteur.piste_valide(etat, p) for p in etat["pistes"])
    etat, _ = partie.convoquer(etat, "suspect_1")
    assert not any(p["type"] == "fouiller" for p in etat["pistes"])


def test_interrogatoire_alibi_puis_secret(etat):
    for c in etat["indices"].values():
        c["trouve"] = True
    preuves = [c for c, i in etat["indices"].items() if i["accuse"] == etat["coupable"]]
    etat, s1 = partie.parler(etat, etat["coupable"], None, preuves[0])
    assert s1["revelation"]["type"] == "alibi" and s1["replique"] == etat["suspects"][etat["coupable"]]["alibi"]
    etat, s2 = partie.parler(etat, etat["coupable"], None, preuves[0])
    assert s2["tension"] - s1["tension"] <= 4           # remontrer le même indice ne sert à rien
    for c in preuves[1:3]:
        etat, s = partie.parler(etat, etat["coupable"], None, c)
    assert etat["suspects"][etat["coupable"]]["niveau"] == 2


@pytest.mark.parametrize("preuves,secret,attendu", [(0, 0, "non_lieu"), (2, 0, "non_lieu"), (2, 2, "condamnation"), (3, 0, "condamnation"), (3, 2, "aveux")])
def test_fins_bon_coupable(etat, preuves, secret, attendu):
    c = etat["coupable"]
    for i in [i for i in etat["indices"].values() if i["accuse"] == c][:preuves]:
        i["trouve"] = True
    etat["suspects"][c]["niveau"] = secret
    etat, scene = partie.accuser(etat, c)
    if attendu != "non_lieu":                           # le coupable résiste d'abord
        assert scene["resiste"] == c and etat["fin"] is None
        etat, _ = partie.combat(etat, True, 8)
        etat, _ = partie.accuser(etat, c)
    assert etat["fin"]["code"] == attendu and etat["fin"]["epilogue"]


def test_autres_defaites(etat):
    innocent = next(s for s in etat["suspects"] if s != etat["coupable"])
    assert partie.accuser(etat, innocent)[0]["fin"]["code"] == "erreur"
    moteur.lancer_combat(etat, "agresseur")
    assert partie.combat(etat, False, 0)[0]["fin"]["code"] == "hors_service"
    etat["minutes"] = etat["minutes_max"] - 1
    assert partie.fouiller(etat, 0)[0]["fin"]["code"] == "affaire_froide"


def test_le_combat_ne_peut_pas_rendre_plus_de_vie(etat):
    etat["pv"] = 5
    moteur.lancer_combat(etat, "agresseur")
    assert partie.combat(etat, True, 999)[0]["pv"] == 7     # 5, plus 2 de récupération


def test_actions_libres(etat):
    apres, scene = partie.libre(etat, "Je me téléporte à Paris")
    assert "refus" in scene and apres["minutes"] == etat["minutes"]
    nom = etat["suspects"]["suspect_2"]["nom"]
    assert partie.libre(etat, f"J'accuse {nom}")[1]["guide"] == {"type": "accuser", "cible": "suspect_2"}
    apres, scene = partie.libre(etat, "J'appelle un ami journaliste")
    assert scene["recit"] and scene["geste"] == "telephoner" and apres["minutes"] > etat["minutes"]


def test_l_ia_repond_n_importe_quoi(monkeypatch):
    faux_ollama.PANNES += ["cassé"] * 14                    # tout le scénario échoue : textes de secours
    etat = partie.demarrer(MODELE, "Morgan", "inspectrice", "halloween", "facile", STATS)
    assert all(i["description"] for i in etat["indices"].values()) and all(s["alibi"] for s in etat["suspects"].values())
    faux_ollama.PANNES += ["cassé", '{"replique": "seul"}']
    _, scene = partie.parler(etat, "suspect_1", "Où étiez-vous ?")
    assert scene["replique"] and len(scene["questions"]) == 3


def test_nettoyage_des_textes():
    assert mj.nettoyer("**L'Écho** des *Enclaves*") == "L'Écho des Enclaves"
    assert mj.nettoyer("Bonjour. " + "mot " * 60, 10) == "Bonjour."
    assert mj.nettoyer("(il soupire) Non, inspecteur.") == "Non, inspecteur."
    assert mj.nettoyer("Je ne sais pas. Je crois qu'il éta") == "Je ne sais pas."      # phrase coupée
    assert mj.nettoyer("La voix de Arthur.") == "La voix d'Arthur."
    assert mj.nettoyer("Je note 记 tout.") == "Je note tout."


def test_les_reponses_compliquees_sont_refusees(etat):
    """Poésie ou aveu trop tôt : la réponse est refusée."""
    mauvaise = json.dumps({"replique": "Le silence est comme une ombre sur mon âme.", "attitude": "calme"})
    aveu = json.dumps({"replique": "Oui, je l'ai tué.", "attitude": "calme"})
    faux_ollama.PANNES += [mauvaise, aveu]
    _, scene = partie.parler(etat, "suspect_1", "Parlez-moi de vous.")
    assert "ombre" not in scene["replique"] and "tué" not in scene["replique"]
    assert len(scene["questions"]) == 3


def test_une_question_claire_donne_l_alibi(etat):
    _, scene = partie.parler(etat, "suspect_2", "Où étiez-vous hier soir à 22 heures ?")
    assert scene["revelation"] == {"type": "alibi", "texte": etat["suspects"]["suspect_2"]["alibi"]}
    _, scene = partie.parler(etat, "suspect_2", "Quelqu'un peut confirmer votre alibi ?")
    assert "témoins" in scene["replique"] or "Non, personne" in scene["replique"]


def test_l_ia_comprend_une_question_sans_mot_cle(etat):
    """« Il y avait quelqu'un avec vous ? » ne contient aucun mot-clé, mais l'IA y reconnaît la question du témoin."""
    q = "Il y avait quelqu'un avec vous ?"
    assert moteur.sujet_par_mots_cles(q) == "autre"
    etat["suspects"]["suspect_3"]["niveau"] = 1
    faux_ollama.PANNES.append(json.dumps({"sujet": "confirmer"}))
    _, scene = partie.parler(etat, "suspect_3", q)
    assert "témoins" in scene["replique"] or "Non, personne" in scene["replique"]
    faux_ollama.PANNES += ["cassé"] * 2                    # l'IA ne répond pas : les mots-clés prennent le relais
    assert mj.comprendre_question(etat, "suspect_3", "Quelqu'un peut confirmer ?") == "confirmer"


def test_l_ia_ne_peut_pas_changer_les_faits():
    """Si l'IA change l'alibi ou oublie un nom, Python garde sa version."""
    sq = moteur.tirer_squelette("hotel")
    faux = json.dumps({"suspect_1": "ami", "suspect_2": "C'est moi qui l'ai tué.", "suspect_3": "Le meurtre a eu lieu à minuit."})
    faux_ollama.PANNES += [json.dumps({"titre": "X", "victime": "Y.", "situation": "Il s'est passé quelque chose."})] * 2 + [faux]
    d = mj.ecrire_dossier(MODELE, sq)
    for c, f in sq["fiches"].items():
        assert d["suspects"][c]["alibi"] == f["alibi"] and d["suspects"][c]["secret"] == f["secret"]
        assert sq["victime"]["nom"].split()[0] in d["suspects"][c]["lien"]
    assert all(s["nom"] in d["situation"] for s in sq["suspects"].values())


def test_voix(monkeypatch, tmp_path):
    """Clé vérifiée, jamais renvoyée, et une phrase déjà dite n'est pas payée deux fois."""
    appels = []

    def faux_appel(chemin, cle, donnees=None):
        appels.append(chemin)
        if cle.startswith("mauvaise"):
            raise voix.ErreurVoix("ElevenLabs refuse cette clé.")
        return b"mp3" if donnees else json.dumps({"voices": [{"voice_id": "f1", "labels": {"gender": "female", "age": "young"}}]}).encode()

    monkeypatch.delenv("ELEVENLABS_API_KEY", raising=False)
    monkeypatch.setattr(voix, "_appeler", faux_appel)
    monkeypatch.setattr(voix, "FICHIER_CLE_VOIX", tmp_path / "perso" / "cle.txt")
    monkeypatch.setattr(voix, "DOSSIER_VOIX", tmp_path / "voix")
    c = serveur.app.test_client()
    assert c.post("/api/cle-voix", json={"cle": "mauvaise" * 4}).status_code == 502 and not voix.lire_cle()
    bonne = "sk_" + "a" * 40
    r = c.post("/api/cle-voix", json={"cle": bonne})
    assert r.get_json() == {"voix": True} and bonne not in c.get("/api/accueil").get_data(as_text=True)
    for _ in range(2):
        assert c.post("/api/voix", json={"texte": "Bonjour.", "qui": "femme_a"}).data == b"mp3"
    assert sum("text-to-speech" in a for a in appels) == 1
    c.post("/api/cle-voix", json={"cle": ""})
    assert not voix.lire_cle()


def test_sauvegarde(etat):
    etat, _ = partie.fouiller(etat, 0)
    assert partie.charger(etat["fichier"]) == json.loads(json.dumps(etat))
    with pytest.raises(ValueError):
        partie.charger("../config.json")


def test_modele_absent_ou_ollama_ferme(etat, monkeypatch):
    etat["modele"] = "inconnu"
    with pytest.raises(mj.ErreurIA, match="ollama pull"):
        partie.parler(etat, "suspect_1", "Bonjour")
    monkeypatch.setattr(mj, "ADRESSE_OLLAMA", "http://127.0.0.1:9")
    with pytest.raises(mj.ErreurIA):
        mj.modeles_installes()


def test_serveur():
    c = serveur.app.test_client()
    assert c.get("/api/accueil").get_json()["modeles"] == [MODELE]
    r = c.post("/api/nouvelle", json={"nom": "Ana", "heros": "inspectrice", "univers": "surprise", "difficulte": "facile", "stats": STATS, "modele": MODELE})
    assert r.status_code == 200 and r.get_json()["etat"]["joueur"] == "Ana"
    assert c.post("/api/action/fouiller", json={"point": 1}).get_json()["scene"]["phrase"]
    assert c.post("/api/action/inconnue", json={}).status_code == 404


def test_equilibrage():
    """400 parties d'un joueur parfait. C'est un maximum : une vraie personne gagne moins souvent."""
    for difficulte, (mini, maxi) in {"facile": (.95, 1), "normal": (.8, 1), "difficile": (.2, .97)}.items():
        gagnees = sum(_simuler(difficulte) for _ in range(400)) / 400
        print(difficulte, f"{gagnees:.0%}")
        assert mini <= gagnees <= maxi


def _simuler(difficulte):
    sq = moteur.tirer_squelette("loto")
    e = moteur.creer_etat("T", "inspecteur", "loto", difficulte, STATS, sq, {
        "titre": "", "mobile": "", "situation": "", "victime": {}, "lieux": {f"lieu_{i}": str(i) for i in range(1, 5)},
        "indices": {f"indice_{i}": "" for i in range(1, 7)}, "suspects": {s: {**sq["fiches"][s], "lien": ""} for s in moteur.SUSPECTS}})
    for lieu in ("lieu_1", "lieu_2", "lieu_3", "lieu_4"):
        if lieu != e["lieu"]:
            moteur.se_deplacer(e, lieu)
        for code, s in e["suspects"].items():
            if s["lieu"] == lieu:
                for _ in range(2):
                    moteur.interroger(e, code, "Parlez-moi de vous")
        for p in random.sample(range(6), 6):
            restes = [i for i in e["indices"].values() if i["lieu"] == lieu and not i["trouve"]] or (lieu == e["cle"]["lieu"] and not e["cle"]["trouvee"])
            if not restes or e["minutes"] > e["minutes_max"] - 30:
                break
            moteur.fouiller(e, p)
    if e["minutes"] >= e["minutes_max"]:
        return False
    s = max(e["suspects"], key=lambda s: moteur.compter_preuves(e, s))
    return moteur.FINS[moteur.juger(e, s)]["victoire"]
