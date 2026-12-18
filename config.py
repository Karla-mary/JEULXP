"""
CONFIG.PY : tous les réglages du jeu au même endroit.
"""
from pathlib import Path

DOSSIER_PROJET = Path(__file__).parent
DOSSIER_SAUVEGARDES = DOSSIER_PROJET / "sauvegardes"
DOSSIER_JOURNAUX = DOSSIER_PROJET / "journaux"
PORT = 8600

# --------------------------------------------------------------------------
# LE MODÈLE D'IA (Ollama)
# --------------------------------------------------------------------------
ADRESSE_OLLAMA = "http://localhost:11434"
MODELE_PAR_DEFAUT = "ministral-3:3b"

# Température : 0 = prévisible, 1 et plus = surprenant (mais plus d'erreurs).
TEMPERATURES = {
    "scenariste": 0.5,   # écrit l'affaire à partir des faits tirés par Python
    "suspect": 0.3,      # fait parler un suspect : bas, pour un langage simple et clair
    "arbitre": 0.0,      # comprend l'action libre du joueur
    "lecteur": 0.0,      # comprend de quoi parle une question posée à un suspect
    "narrateur": 0.3,    # raconte et choisit les pistes
    "epilogue": 0.4,     # écrit la fin
}
TOP_P = 0.9
PENALITE_REPETITION = 1.05
TAILLE_CONTEXTE = 4096
NB_ESSAIS = 2            # si la réponse est invalide, on réessaie une fois, puis Python prend le relais
NB_REPLIQUES = 6         # dernières répliques d'une conversation renvoyées à l'IA

# --------------------------------------------------------------------------
# LES VOIX (ElevenLabs, facultatif)
# La clé personnelle est rangée hors du projet : elle ne part donc jamais avec le code.
# --------------------------------------------------------------------------
FICHIER_CLE_VOIX = Path.home() / ".brigade-hudson" / "cle_elevenlabs.txt"
DOSSIER_VOIX = DOSSIER_PROJET / "voix"      # les phrases déjà dites, pour ne pas les payer deux fois
MODELE_VOIX = "eleven_flash_v2_5"           # rapide et le moins cher

# --------------------------------------------------------------------------
# LES HISTOIRES
# Des situations simples, que tout le monde comprend en une phrase.
# victime et roles : (au masculin, au féminin)
# mobiles : {c} = le coupable, {v} = la victime
# --------------------------------------------------------------------------
HEURE_CRIME = "22 heures"
UNIVERS = {
    "concert": {
        "nom": "Le dernier concert", "accroche": "Une star est tuée une heure avant de monter sur scène.",
        "histoire": "une star de la chanson est tuée une heure avant son concert",
        "victime": ("chanteur célèbre", "chanteuse célèbre"),
        "roles": [("garde du corps", "garde du corps"), ("manager", "manager"), ("musicien", "musicienne"), ("technicien du son", "technicienne du son"), ("fan numéro un", "fan numéro un")],
        "lieux": {"appartement": "La loge de la star", "ruelle": "L'entrée des artistes", "entrepot": "Les coulisses", "bar": "Le bar du concert"},
        "mobiles": ["{c} volait de l'argent à {v}, et {v} venait de le découvrir.", "{v} voulait quitter le groupe, et {c} allait tout perdre.", "{v} avait volé une chanson à {c}."],
    },
    "reseaux": {
        "nom": "Dernière vidéo", "accroche": "Une star des réseaux promet une révélation en direct. Elle n'en aura pas le temps.",
        "histoire": "une star des réseaux sociaux est tuée juste avant une grande révélation en direct",
        "victime": ("star des réseaux", "star des réseaux"),
        "roles": [("meilleur ami", "meilleure amie"), ("caméraman", "camérawoman"), ("assistant", "assistante"), ("rival sur internet", "rivale sur internet"), ("voisin", "voisine")],
        "lieux": {"appartement": "L'appartement de la star", "ruelle": "La ruelle derrière l'immeuble", "entrepot": "Le studio vidéo", "bar": "Le café d'en bas"},
        "mobiles": ["{v} allait montrer une vidéo gênante de {c}.", "{v} gagnait de l'argent avec les idées de {c}, sans jamais le dire.", "{c} avait piraté le compte de {v}, et {v} avait des preuves."],
    },
    "halloween": {
        "nom": "La nuit d'Halloween", "accroche": "La lumière se coupe. Un cri. Quand elle revient, quelqu'un est mort.",
        "histoire": "pendant une fête d'Halloween, la lumière se coupe et quelqu'un est tué dans le noir",
        "victime": ("organisateur de la fête", "organisatrice de la fête"),
        "roles": [("ami d'enfance", "amie d'enfance"), ("voisin", "voisine"), ("cousin", "cousine"), ("DJ de la soirée", "DJ de la soirée"), ("traiteur", "traiteuse")],
        "lieux": {"appartement": "Le salon de la fête", "ruelle": "La ruelle derrière la maison", "entrepot": "Le grand sous-sol", "bar": "Le bar du quartier"},
        "mobiles": ["{v} connaissait un vieux secret sur {c} et voulait le raconter ce soir-là.", "{c} devait beaucoup d'argent à {v}.", "{v} avait trahi {c} il y a dix ans, et {c} voulait se venger."],
    },
    "loto": {
        "nom": "Le ticket gagnant", "accroche": "Huit millions au loto. Le lendemain, le gagnant est mort et le ticket a disparu.",
        "histoire": "une personne gagne huit millions au loto, elle est tuée le lendemain et le ticket a disparu",
        "victime": ("gagnant du loto", "gagnante du loto"),
        "roles": [("collègue", "collègue"), ("cousin", "cousine"), ("frère", "sœur"), ("vendeur de tickets", "vendeuse de tickets"), ("voisin", "voisine")],
        "lieux": {"appartement": "L'appartement de la victime", "ruelle": "La ruelle du bureau de tabac", "entrepot": "L'entrepôt où travaillait la victime", "bar": "Le bar des collègues"},
        "mobiles": ["{c} voulait voler le ticket gagnant.", "{c} et {v} avaient acheté le ticket ensemble, mais {v} voulait tout garder.", "{v} avait promis la moitié de l'argent à {c}, puis avait changé d'avis."],
    },
    "hotel": {
        "nom": "Chambre 13", "accroche": "La personne de la chambre 13 est morte. Tout l'hôtel sait quelque chose. Personne ne parle.",
        "histoire": "la personne qui dormait dans la chambre 13 d'un grand hôtel est tuée, et personne ne veut en parler",
        "victime": ("client de la chambre 13", "cliente de la chambre 13"),
        "roles": [("réceptionniste", "réceptionniste"), ("directeur de l'hôtel", "directrice de l'hôtel"), ("employé de ménage", "femme de ménage"), ("client de la chambre 14", "cliente de la chambre 14"), ("serveur", "serveuse")],
        "lieux": {"appartement": "La chambre 13", "ruelle": "La sortie de secours", "entrepot": "La réserve de l'hôtel", "bar": "Le bar de l'hôtel"},
        "mobiles": ["{c} volait les clients, et {v} l'avait vu faire.", "{v} était journaliste et allait révéler le secret de {c}.", "{c} avait reconnu {v} : une vieille histoire, et une vieille colère."],
    },
    "tournage": {
        "nom": "Silence, on tue", "accroche": "Sur le tournage d'un film d'horreur, le faux meurtre devient un vrai.",
        "histoire": "pendant le tournage d'un film d'horreur, une vedette est vraiment tuée",
        "victime": ("acteur principal", "actrice principale"),
        "roles": [("réalisateur", "réalisatrice"), ("cascadeur", "cascadeuse"), ("maquilleur", "maquilleuse"), ("doublure de la vedette", "doublure de la vedette"), ("producteur", "productrice")],
        "lieux": {"appartement": "Le décor du manoir", "ruelle": "La rue du tournage", "entrepot": "Le studio de cinéma", "bar": "La cantine de l'équipe"},
        "mobiles": ["{c} voulait le rôle de {v}.", "{v} voulait arrêter le film, et {c} allait tout perdre.", "{v} se moquait de {c} devant tout le monde, tous les jours."],
    },
    "casino": {
        "nom": "La partie truquée", "accroche": "Une nuit de chance incroyable. Trop incroyable pour quelqu'un.",
        "histoire": "une personne gagne une fortune au casino dans la soirée, puis elle est tuée avant de partir",
        "victime": ("grand gagnant de la soirée", "grande gagnante de la soirée"),
        "roles": [("croupier", "croupière"), ("patron du casino", "patronne du casino"), ("agent de sécurité", "agente de sécurité"), ("joueur malchanceux", "joueuse malchanceuse"), ("barman", "barmaid")],
        "lieux": {"appartement": "La suite du casino", "ruelle": "La sortie des employés", "entrepot": "La salle des machines", "bar": "Le bar du casino"},
        "mobiles": ["{c} et {v} trichaient ensemble, mais {v} voulait garder tout l'argent.", "{c} avait tout perdu contre {v}.", "{v} avait compris que {c} trichait."],
    },
    "butin": {
        "nom": "Le butin disparu", "accroche": "Un vieux braquage, un sac plein d'argent, et un complice de trop.",
        "histoire": "un ancien braqueur est tué le jour où il allait dire où il avait caché l'argent",
        "victime": ("ancien braqueur", "ancienne braqueuse"),
        "roles": [("ancien complice", "ancienne complice"), ("garagiste", "garagiste"), ("avocat", "avocate"), ("neveu", "nièce"), ("ancien gardien de banque", "ancienne gardienne de banque")],
        "lieux": {"appartement": "La planque", "ruelle": "La ruelle derrière la banque", "entrepot": "Le vieil entrepôt", "bar": "Le bar des complices"},
        "mobiles": ["{c} voulait garder tout l'argent du braquage.", "{v} allait dénoncer {c} à la police.", "{c} a tout perdu à cause du braquage de {v}."],
    },
    "mariage": {
        "nom": "Un mariage parfait", "accroche": "La veille du mariage, un invité meurt. Les mariés, eux, sourient encore.",
        "histoire": "une personne est tuée la veille d'un grand mariage, et toute la famille cache quelque chose",
        "victime": ("témoin du marié", "témoin de la mariée"),
        "roles": [("futur marié", "future mariée"), ("ex-petit ami", "ex-petite amie"), ("organisateur du mariage", "organisatrice du mariage"), ("photographe", "photographe"), ("oncle", "tante")],
        "lieux": {"appartement": "La maison de famille", "ruelle": "La ruelle du restaurant", "entrepot": "La salle des fêtes", "bar": "Le bar de la soirée"},
        "mobiles": ["{v} voulait empêcher le mariage, et {c} le savait.", "{v} avait découvert que {c} mentait à toute la famille.", "{c} était jaloux de {v} depuis des années."],
    },
}
CARACTERES = [("calme et froid", "calme et froide"), ("nerveux et pressé", "nerveuse et pressée"), ("gentil mais timide", "gentille mais timide"), ("moqueur et sûr de lui", "moqueuse et sûre d'elle"),
              ("bavard et maladroit", "bavarde et maladroite"), ("fatigué et triste", "fatiguée et triste"), ("sec et impatient", "sèche et impatiente")]
# Ce que dit chaque suspect aux deux moments clés. Écrit par Python : testée, l'IA changeait l'heure ou le lieu.
ALIBIS = ["J'étais au cinéma.", "J'étais au restaurant avec un ami.", "J'étais chez moi, devant la télé.", "J'étais dans ma voiture, au téléphone.",
          "Je promenais mon chien.", "J'étais à la salle de sport.", "J'étais dans le métro.", "J'étais chez ma mère."]
SECRETS_INNOCENTS = ["Je devais de l'argent à {v}, et j'avais honte.", "On a eu une grosse dispute hier après-midi.", "J'ai pris une photo dans ses affaires, en souvenir.", "J'ai fouillé son téléphone la semaine dernière.",
                     "J'étais amoureux de {v}.|J'étais amoureuse de {v}.", "J'ai perdu mon travail et je n'ose le dire à personne."]
SECRETS_COUPABLE = ["Mon alibi est faux. J'étais avec {v} à 22 heures.", "Mon alibi est faux. Je suis revenu sur place à 22 heures.|Mon alibi est faux. Je suis revenue sur place à 22 heures.", "Mon alibi est faux. J'ai vu {v} juste avant sa mort."]

# --------------------------------------------------------------------------
# LA DIFFICULTÉ
# heures : temps de jeu avant que l'affaire soit retirée au joueur
# --------------------------------------------------------------------------
DIFFICULTES = {
    "facile":    {"nom": "Facile",    "seuil": 9,  "heures": 14, "preuves": 2, "agression": 0.25, "ennemi_pv": 4, "degats": 1, "bonus": 1.0},
    "normal":    {"nom": "Normal",    "seuil": 12, "heures": 10, "preuves": 3, "agression": 0.35, "ennemi_pv": 5, "degats": 1, "bonus": 1.25},
    "difficile": {"nom": "Difficile", "seuil": 14, "heures": 7, "preuves": 4, "agression": 0.5,  "ennemi_pv": 6, "degats": 2, "bonus": 1.5},
}
PV_MAX = 12
POINTS_A_REPARTIR = 9
CARACTERISTIQUES = {
    "observation": {"nom": "Observation", "aide": "Instinct plus long, analyses et fouilles plus rapides"},
    "empathie": {"nom": "Empathie", "aide": "Les suspects craquent plus vite"},
    "sang_froid": {"nom": "Sang-froid", "aide": "Coups plus efficaces, actions risquées"},
}

# Durée des actions, en minutes de l'horloge du jeu
DUREES = {"fouiller": 20, "parler": 10, "aller": 30, "convoquer": 40, "analyser": 30, "libre": 15}

# Ce que chaque suspect a remarqué dans la journée : une piste d'ambiance, toujours la même pour un suspect.
REMARQUES = ["{v} avait l'air inquiet.|{v} avait l'air inquiète.", "{v} regardait son téléphone sans arrêt.", "{v} a reçu un appel et a raccroché très vite.", "{v} m'a dit que quelqu'un voulait lui faire du mal."]
RAISONS = ["{x} avait besoin d'argent.", "{x} et {v} se disputaient souvent.", "{x} était jaloux de {v}.|{x} était jalouse de {v}.", "{x} parlait souvent mal de {v}."]   # pourquoi un suspect se méfie d'un autre
LIENS = ["Je connaissais bien {v}.", "{v} et moi, on se voyait souvent.", "Je connaissais {v} depuis des années."]   # si l'IA se trompe

# --------------------------------------------------------------------------
# INGRÉDIENTS TIRÉS AU HASARD PAR PYTHON
# --------------------------------------------------------------------------
QUARTIERS = ["Harlem", "Chinatown", "Brooklyn", "Red Hook", "Greenwich Village", "Queens", "Tribeca", "Le Bronx"]
ARMES = ["un coup sur la tête", "du poison dans son verre", "une chute provoquée dans l'escalier"]

# Les modèles 3D des suspects : genre, âge et prénoms qui leur vont
MODELES_SUSPECTS = {
    "homme_a": {"genre": "homme", "age": 58, "prenoms": ["Walter", "Leonard", "Howard", "Martin"]},
    "homme_b": {"genre": "homme", "age": 31, "prenoms": ["Daniel", "Kevin", "Eric", "Jason"]},
    "homme_c": {"genre": "homme", "age": 45, "prenoms": ["Marcus", "Terrence", "Andre", "Calvin"]},
    "homme_d": {"genre": "homme", "age": 66, "prenoms": ["Harold", "Edmund", "Victor", "Stanley"]},
    "femme_a": {"genre": "femme", "age": 29, "prenoms": ["Claire", "Nora", "Holly", "Megan"]},
    "femme_b": {"genre": "femme", "age": 60, "prenoms": ["Ruth", "Judith", "Marjorie", "Helen"]},
    "femme_c": {"genre": "femme", "age": 42, "prenoms": ["Denise", "Vanessa", "Simone", "Angela"]},
    "femme_d": {"genre": "femme", "age": 35, "prenoms": ["Grace", "Julie", "Lisa", "Karen"]},
}
NOMS = ["Abbott", "Barlow", "Castell", "Delaney", "Ellison", "Farrow", "Granger", "Holloway", "Ingram", "Jarvis",
        "Keller", "Lowell", "Mercer", "Norwood", "Oakes", "Prescott", "Quincy", "Radley", "Sutter", "Thorne",
        "Underhill", "Vance", "Whitlock", "Yates", "Zeller"]
PRENOMS_VICTIME = {"homme": ["Arthur", "Samuel", "Philip", "Raymond"], "femme": ["Evelyn", "Laura", "Catherine", "Irene"]}

# Les objets 3D qui peuvent servir d'indices (voir web/js/objets.js)
OBJETS = {
    "gant": "un gant en cuir", "lettre": "une lettre froissée", "photo": "une photo déchirée", "briquet": "un briquet gravé",
    "carnet": "un carnet d'adresses", "cassette": "une cassette audio", "ticket": "un ticket de caisse",
    "telephone": "un téléphone portable", "flacon": "un flacon de comprimés", "montre": "une montre cassée",
    "lunettes": "une paire de lunettes", "bague": "une bague",
}

# Les lieux 3D. `points` : les endroits fouillables, dans le même ordre que le décor.
LIEUX_3D = {
    "appartement": {"type": "un appartement bourgeois encombré", "nom": "Appartement",
                    "points": ["la bibliothèque", "la table basse", "le canapé", "le buffet", "le bureau", "les papiers au sol"]},
    "ruelle": {"type": "une ruelle entre des immeubles de brique", "nom": "Ruelle",
               "points": ["la benne", "les sacs poubelle", "les cartons", "le pied de l'échelle", "la porte de service", "le perron"]},
    "entrepot": {"type": "un entrepôt rempli de caisses et de conteneurs", "nom": "Entrepôt",
                 "points": ["la table de travail", "les barils", "les caisses en bois", "l'établi", "le conteneur gris", "les palettes du fond"]},
    "bar": {"type": "un bar de quartier", "nom": "Bar",
            "points": ["le comptoir", "les étagères à bouteilles", "le juke-box", "la table renversée", "la banquette", "la table près de la fenêtre"]},
}
