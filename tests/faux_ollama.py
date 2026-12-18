"""
FAUX_OLLAMA.PY : un faux serveur Ollama, pour tester le code sans IA.
Il prouve que le programme fonctionne, pas que l'IA raconte bien.
    python tests/faux_ollama.py [port]
"""
import json
import random
import re
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PANNES = []      # réponses cassées servies en premier (utilisé par les tests)
DELAI = [0.0]    # secondes d'attente simulées
R = random.Random(3)
REPLIQUES = ["Oui, on travaillait ensemble depuis trois ans.", "Je ne sais pas. Je n'ai rien vu.", "Franchement, je ne comprends pas qui a pu faire ça."]


def repondre(systeme, message, schema):
    if PANNES:
        return PANNES.pop(0)
    champs = schema["properties"]
    if "situation" in champs:
        v = re.search(r"Victime : ([^,]+), (.+)\.", message)
        suspects = re.search(r"Trois suspects : (.+)\.", message)[1]
        r = {"titre": "Le dernier soir", "victime": "Une personne que tout le monde aimait bien.",
             "situation": f"Bonjour. La victime s'appelle {v[1]}. C'est arrivé hier soir à 22 heures. Trois personnes étaient là : {suspects}. L'une des trois ment."}
    elif "suspect_1" in champs:
        prenom = re.search(r"Écris le prénom (\S+)", message)[1]
        r = {c: f"Je travaillais avec {prenom} depuis cinq ans." for c in champs}
    elif "indice_1" in champs:
        r = {c: f"On peut lire le prénom de {n} dessus." for c, n in re.findall(r"- (indice_\d) : .+?, (\S+)", message)}
    elif "sujet" in champs:
        import moteur                 # le faux modèle « comprend » avec les mots-clés
        r = {"sujet": moteur.sujet_par_mots_cles(message.split("QUESTION : « ")[1][:-2])}
    elif "replique" in champs:
        r = {"replique": R.choice(REPLIQUES), "attitude": champs["attitude"]["enum"][0]}
    elif "geste" in champs:
        t = message.split("ACTION : ")[1].lower()
        types = {"fouill": "fouiller", "interrog": "interroger", "vais": "aller", "labo": "analyser", "accuse": "accuser"}
        ty = next((v for k, v in types.items() if k in t), "autre")
        cible = next((c for c, n in re.findall(r"- (\w+) : ([^\n]+)", message) if n.lower() in t), "aucune")
        ok = "télépor" not in t
        r = {"type": ty, "cible": cible, "caracteristique": "observation", "geste": "telephoner" if "appel" in t else "reflechir", "possible": ok, "raison": "" if ok else "Personne ne peut se téléporter."}
    elif "epilogue" in champs:
        r = {"epilogue": "L'affaire est terminée. Vous rentrez enfin chez vous."}
    else:
        n = champs["piste_a"]["enum"]
        r = {"recit": "Vous entrez. Tout est calme.", "piste_a": n[0], "piste_b": n[min(1, len(n) - 1)], "piste_c": n[-1]}
    return json.dumps(r, ensure_ascii=False)


class Serveur(BaseHTTPRequestHandler):
    def _envoyer(self, donnees, code=200):
        corps = json.dumps(donnees).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(corps)))
        self.end_headers()
        self.wfile.write(corps)

    def do_GET(self):
        self._envoyer({"models": [{"model": "faux-modele:test", "name": "faux-modele:test"}]})

    def do_POST(self):
        d = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if d["model"] != "faux-modele:test":
            return self._envoyer({"error": "model not found"}, 404)
        time.sleep(DELAI[0])
        texte = repondre(d["messages"][0]["content"], d["messages"][1]["content"], d["format"])
        self._envoyer({"model": d["model"], "created_at": "2026-01-01T00:00:00Z", "done": True, "message": {"role": "assistant", "content": texte}, "prompt_eval_count": 100, "eval_count": 50})

    def log_message(self, *args):
        pass


def lancer(port):
    serveur = ThreadingHTTPServer(("127.0.0.1", port), Serveur)
    threading.Thread(target=serveur.serve_forever, daemon=True).start()
    return serveur


if __name__ == "__main__":
    DELAI[0] = 0.4
    lancer(int(sys.argv[1]) if len(sys.argv) > 1 else 11434)
    threading.Event().wait()
