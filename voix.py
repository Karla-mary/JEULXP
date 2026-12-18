"""
VOIX.PY : les voix des personnages, avec ElevenLabs (facultatif).

La clé est personnelle et secrète : elle est rangée dans votre dossier
utilisateur, jamais dans le projet. Sans clé, le jeu utilise la voix du navigateur.
Chaque phrase déjà dite est gardée dans le dossier voix/ : la rejouer est gratuit.
"""
import hashlib
import json
import os
import urllib.error
import urllib.request

from config import DOSSIER_VOIX, FICHIER_CLE_VOIX, MODELE_VOIX

ADRESSE = "https://api.elevenlabs.io"
# personnage : (genre, âge, voix de secours si la liste du compte est illisible)
PERSONNAGES = {
    "inspectrice": ("female", "middle_aged", "Xb7hH8MSUJpSbSDYk0k2"), "inspecteur": ("male", "middle_aged", "onwK4e9ZLuTAKqWW03F9"),
    "femme_a": ("female", "young", "cgSgspJ2msm6clMCkdW9"), "femme_b": ("female", "old", "pFZP5JQG7iQjIQuC4Bku"),
    "femme_c": ("female", "middle_aged", "XrExE9yKIg1WjnnlVkGX"), "femme_d": ("female", "young", "FGY2WhTYpPnrIDTdsKH5"),
    "homme_a": ("male", "old", "JBFqnCBsd6RMkjVDRZzb"), "homme_b": ("male", "young", "iP95p4xoKVk53GoZ742B"),
    "homme_c": ("male", "middle_aged", "nPczCjzI2devNBz1zQrb"), "homme_d": ("male", "old", "pqHfZKP75CvOlQylNhV4"),
    "policier": ("male", "young", "cjVigY5qzO86Huf0OWal"), "capitaine": ("female", "middle_aged", "EXAVITQu4vr4xnSDxMaL"),
}
_attribuees = {}


class ErreurVoix(Exception):
    """La voix n'a pas pu être créée. Le message est destiné au joueur."""


def lire_cle():
    if os.environ.get("ELEVENLABS_API_KEY"):
        return os.environ["ELEVENLABS_API_KEY"].strip()
    return FICHIER_CLE_VOIX.read_text(encoding="utf-8").strip() if FICHIER_CLE_VOIX.exists() else ""


def _appeler(chemin, cle, donnees=None):
    requete = urllib.request.Request(ADRESSE + chemin, data=json.dumps(donnees).encode() if donnees else None,
                                     headers={"xi-api-key": cle, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(requete, timeout=15) as reponse:
            return reponse.read()
    except urllib.error.HTTPError as erreur:
        try:
            detail = json.loads(erreur.read()).get("detail")
        except (ValueError, AttributeError):
            detail = None
        code = (detail.get("status") or detail.get("code") or "") if isinstance(detail, dict) else ""
        if "quota" in code:
            raise ErreurVoix("Votre crédit ElevenLabs du mois est épuisé. Le jeu continue avec la voix du navigateur.") from erreur
        if "permission" in code:
            raise ErreurVoix("permission") from erreur
        if erreur.code == 401:
            raise ErreurVoix("ElevenLabs refuse cette clé. Vérifiez que vous l'avez copiée en entier.") from erreur
        if erreur.code in (402, 403):
            raise ErreurVoix("Votre compte ElevenLabs n'a pas accès à cette voix.") from erreur
        if erreur.code == 429:
            raise ErreurVoix("ElevenLabs reçoit trop de demandes. Réessayez dans un instant.") from erreur
        raise ErreurVoix(f"ElevenLabs a renvoyé une erreur ({erreur.code}).") from erreur
    except (urllib.error.URLError, TimeoutError, OSError) as erreur:
        raise ErreurVoix("ElevenLabs est injoignable. Vérifiez votre connexion internet.") from erreur


def choisir_voix(cle):
    """Donne à chaque personnage une voix du compte qui correspond à son genre et à son âge."""
    _attribuees.clear()
    _attribuees.update({p: secours for p, (_, _, secours) in PERSONNAGES.items()})
    try:
        voix = json.loads(_appeler("/v2/voices?page_size=100&voice_type=default", cle)).get("voices", [])
    except ErreurVoix as erreur:
        if str(erreur) == "permission":     # clé limitée à la synthèse : on garde les voix de secours
            return
        raise
    libres = {v["voice_id"]: v.get("labels") or {} for v in voix}
    for p, (_, _, secours) in PERSONNAGES.items():      # d'abord celles qui existent toujours
        if secours in libres:
            libres.pop(secours)
        else:
            _attribuees[p] = None
    for p, (genre, age, secours) in PERSONNAGES.items():
        if _attribuees[p]:
            continue
        candidates = [v for v, l in libres.items() if l.get("gender") == genre]
        candidates.sort(key=lambda v: libres[v].get("age") != age)
        _attribuees[p] = candidates[0] if candidates else secours
        libres.pop(_attribuees[p], None)


def enregistrer_cle(cle):
    """Vérifie la clé auprès d'ElevenLabs, puis la range dans le dossier utilisateur."""
    cle = cle.strip()
    if not cle.isascii() or not 20 <= len(cle) <= 200 or any(c.isspace() for c in cle):
        raise ErreurVoix("Cette clé n'a pas le bon format. Copiez-la en entier depuis ElevenLabs.")
    choisir_voix(cle)
    FICHIER_CLE_VOIX.parent.mkdir(exist_ok=True)
    FICHIER_CLE_VOIX.write_text(cle, encoding="utf-8")


def oublier_cle():
    FICHIER_CLE_VOIX.unlink(missing_ok=True)
    _attribuees.clear()


def dire(texte, personnage):
    """Retourne le fichier audio (mp3) de cette phrase."""
    cle = lire_cle()
    if not cle:
        raise ErreurVoix("Aucune clé ElevenLabs.")
    if personnage not in PERSONNAGES:
        raise ErreurVoix("Personnage inconnu.")
    texte = " ".join(texte.split())[:400]
    if not _attribuees:
        choisir_voix(cle)
    identifiant = _attribuees[personnage]
    DOSSIER_VOIX.mkdir(exist_ok=True)
    fichier = DOSSIER_VOIX / (hashlib.sha256(f"{MODELE_VOIX}|{identifiant}|{texte}".encode()).hexdigest()[:24] + ".mp3")
    if not fichier.exists():
        audio = _appeler(f"/v1/text-to-speech/{identifiant}?output_format=mp3_44100_64", cle, {
            "text": texte, "model_id": MODELE_VOIX, "language_code": "fr",
            "voice_settings": {"stability": 0.4, "similarity_boost": 0.75, "style": 0.3}})
        fichier.write_bytes(audio)
    return fichier
