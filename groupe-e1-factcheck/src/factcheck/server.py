"""Serveur local de la plateforme : API JSON et page web/index.html.

Usage :
    PYTHONPATH=src python -m factcheck.server            # hors ligne (cache seul)
    PYTHONPATH=src python -m factcheck.server --online   # autorise Wikidata
"""

import argparse
import copy
import json
import math
import re
import threading
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from factcheck import queries
from factcheck.client import DATA_DIR, CacheMiss, SparqlClient, SparqlError
from factcheck.dates import KINDS, date_query, judge_date
from factcheck.export_web import ROOT
from factcheck.history import API
from factcheck.parse import PROPERTIES, parse
from factcheck.verify import judge_value

# Seuls ces fichiers sont servis.
PAGES = {"/": ("index.html", "text/html"), "/index.html": ("index.html", "text/html"),
         "/results.js": ("results.js", "text/javascript")}
MAX_BODY = 4096
# Cache commité : permet la démonstration de la saisie libre sans réseau.
DEMO_CACHE = DATA_DIR / "demo_cache"
MAX_VALUE = 1e15
APPROX_TOLERANCE = 0.03


class BadRequest(ValueError):
    pass


def _entities(payload):
    return [{"id": e["id"], "libelle": e.get("label", e["id"]),
             "description": e.get("description", "")} for e in payload.get("search", [])]


def search(client, text):
    if not text:
        return []
    return client.get_json(API, {"action": "wbsearchentities", "search": text, "language": "fr",
                                 "uselang": "fr", "type": "item", "limit": "7",
                                 "format": "json", "maxlag": "5"}, _entities)


def _sentence(body):
    sentence = str(body.get("phrase", "")).strip()
    if not 5 <= len(sentence) <= 300:
        raise BadRequest("Saisissez une phrase de 5 à 300 caractères.")
    return sentence


def understand(client, body):
    found = parse(_sentence(body))
    if found["refus"]:  # aucune recherche d'entité pour une phrase refusée
        return {**found, "candidats": []}
    return {**found, "candidats": search(client, found["sujet"])}


def _name_words(text):
    words = re.split(r"[\s'’-]+", text.casefold())
    return {w for w in words if w and w not in ("le", "la", "les", "l", "de", "du", "des", "d")}


# Noms de type : les partager ne dit rien sur l'identité (« tour », « mont »…).
GENERIC = set("tour mont pic volcan colline aiguille col musée château pont viaduc tunnel barrage "
              "canal ville commune région département pays fleuve rivière lac mer île cathédrale "
              "basilique église palais arc statue mur université gare parc place abbaye phare "
              "opéra centre".split())


def _partial_match(subject, label):
    """L'un des deux noms contient l'autre, hors noms de type non contradictoires."""
    own, other = subject - GENERIC, label - GENERIC
    if not own or not other:
        return subject <= label or label <= subject
    kinds, other_kinds = subject & GENERIC, label & GENERIC
    if kinds and other_kinds and not kinds & other_kinds:
        return False
    return own <= other or other <= own


def differences(read, checked):
    """Compare les champs envoyés à la lecture de la phrase.

    Renvoie les écarts (le verdict ne porte alors pas sur la phrase) et un avertissement
    quand un des deux noms (entité, sujet) ne fait que contenir l'autre. Deux homonymes de même
    libellé ne sont pas détectables ici.
    """
    year = None if checked["nom_propriete"] in KINDS else checked["annee"]
    found = []
    if checked["nom_propriete"] != read["propriete"]:
        found.append(f"propriété : « {read['propriete']} » dans la phrase, "
                     f"« {checked['nom_propriete']} » vérifiée")
    if not math.isclose(checked["valeur"], read["valeur"], rel_tol=1e-12):
        shown = [f"{v:.12g}".replace(".", ",") for v in (read["valeur"], checked["valeur"])]
        found.append(f"valeur : {shown[0]} dans la phrase, {shown[1]} vérifiée")
    if year != read["annee"]:
        found.append(f"année : {read['annee'] or 'non précisée'} dans la phrase, "
                     f"{year or 'non précisée'} vérifiée")
    if checked["nom_propriete"] not in KINDS and checked["approximatif"] != read["approximatif"]:
        found.append("caractère approximatif différent de celui de la phrase")
    warning = None
    subject, label = _name_words(read["sujet"]), _name_words(checked["libelle"])
    if subject != label:
        message = f"« {read['sujet']} » dans la phrase, « {checked['libelle']} » vérifiée"
        if _partial_match(subject, label):
            warning = f"Entité à confirmer : {message}."
        else:
            found.append(f"entité : {message}")
    return found, warning


def verify(client, body):
    entity, label = str(body.get("entite", "")), str(body.get("libelle", ""))
    key, value, year = body.get("propriete"), body.get("valeur"), body.get("annee")
    # Seuls ces champs contrôlés entrent dans la requête SPARQL.
    if (not re.fullmatch(r"Q[1-9]\d{0,11}", entity) or not isinstance(key, str)
            or key not in {**PROPERTIES, **KINDS} or not label):
        raise BadRequest("Entité ou propriété invalide.")
    # La comparaison écarte aussi NaN, l'infini et les entiers trop grands pour un flottant.
    if (isinstance(value, bool) or not isinstance(value, (int, float))
            or not 0 < value <= MAX_VALUE):
        raise BadRequest("La valeur doit être un nombre positif (au plus 10^15).")
    if year is not None and (not isinstance(year, int) or not 1000 <= year <= 2100):
        raise BadRequest("Année invalide.")
    # Le refus est revérifié ici : la page n'est pas la seule à pouvoir appeler l'API.
    read = parse(_sentence(body))
    if read["refus"]:
        raise BadRequest(read["refus"])
    # Ce qui est réellement vérifié, pour l'afficher à côté de la phrase saisie.
    checked = {"entite": entity, "libelle": label, "nom_propriete": key, "valeur": value,
               "annee": year, "approximatif": bool(body.get("approximatif")) and key not in KINDS,
               "pid": list(KINDS[key][0]) if key in KINDS else [PROPERTIES[key][0]],
               "unite": "(année)" if key in KINDS else PROPERTIES[key][2]}
    changed, warning = differences(read, checked)
    gap = {"ecarts": changed, "avertissement_entite": warning}
    if key in KINDS:
        if value != int(value):
            raise BadRequest("Une année est un nombre entier.")
        query = date_query(entity, key)
        answer = client.query(query)
        return {**judge_date(key, label, int(value), answer["rows"]), "requete": query,
                "consulte_le": answer["fetched_at"][:10], "verifie": {**checked, "annee": None},
                **gap}
    prop, unit, symbol, factor = PROPERTIES[key]
    spec = {"entite": entity, "propriete": prop, "libelle": label, "unite": unit,
            "valeur": value * factor, "symbole": "m²" if unit == "Q25343" else
            "m" if unit == "Q11573" else symbol, "annee": year}
    if body.get("approximatif"):
        spec["tolerance"] = APPROX_TOLERANCE
    query = queries.entity_query([(entity, prop)])
    answer = client.query(query)
    spec["consulte_en"] = int(answer["fetched_at"][:4])
    try:
        outcome = judge_value(spec, answer["rows"])
    except LookupError as exc:
        outcome = {"verdict": "inverifiable", "valeur": None, "incertitudes": [str(exc)]}
    if read["perimetre"]:
        # Rien ne prouve que l'entité choisie couvre ce périmètre : aucun verdict.
        outcome["verdict"] = "inverifiable"
        outcome["incertitudes"].insert(0, f"La phrase précise « {read['perimetre']} » : ce périmètre "
                                       "n'est pas contrôlé, vérifiez l'entité choisie.")
    return {**outcome, "requete": query, "consulte_le": answer["fetched_at"][:10],
            "verifie": checked, **gap}


class Handler(BaseHTTPRequestHandler):
    client = None
    timeout = 10  # délai de lecture d'une connexion, en secondes
    lock = threading.Lock()  # une seule requête vers Wikidata à la fois

    def _send(self, status, body, kind="application/json; charset=utf-8"):
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, status, data):
        self._send(status, json.dumps(data, ensure_ascii=False).encode())

    def _local(self):
        # Refuse les noms d'hôte étrangers (attaque par « DNS rebinding »).
        return self.headers.get("Host", "").split(":")[0] in ("127.0.0.1", "localhost")

    def do_GET(self):
        if not self._local():
            return self._json(403, {"erreur": "Hôte refusé."})
        path = self.path.split("?")[0]
        if path == "/api/etat":
            return self._json(200, {"enLigne": self.client.online,
                                    "unites": {**{k: v[2] for k, v in PROPERTIES.items()},
                                               **{k: "(année)" for k in KINDS}},
                                    "proprietes": {**{k: v[2] for k, v in PROPERTIES.items()},
                                                   **{k: v[1] for k, v in KINDS.items()}}})
        if path not in PAGES:
            return self._json(404, {"erreur": "Introuvable."})
        name, kind = PAGES[path]
        self._send(200, (ROOT / "web" / name).read_bytes(), f"{kind}; charset=utf-8")

    def _answer(self, route, body):
        """Répond depuis le cache sans attendre ; le verrou ne sert que pour le réseau."""
        cached = copy.copy(self.client)
        cached.online = False
        try:
            return route(cached, body)
        except CacheMiss:
            if not self.client.online:
                raise
        with self.lock:
            return route(self.client, body)

    def do_POST(self):
        route = {"/api/comprendre": understand, "/api/verifier": verify}.get(self.path)
        # Exiger du JSON empêche un autre site de déclencher des appels (CSRF).
        if (not self._local() or not route
                or not self.headers.get("Content-Type", "").startswith("application/json")):
            return self._json(403, {"erreur": "Requête refusée."})
        try:
            length = int(self.headers.get("Content-Length", 0))
            if not 0 < length <= MAX_BODY:
                raise BadRequest("Taille de requête invalide.")
            body = json.loads(self.rfile.read(length).decode("utf-8"))
            if not isinstance(body, dict):
                raise BadRequest("Objet JSON attendu.")
            self._json(200, self._answer(route, body))
        except BadRequest as exc:
            self._json(400, {"erreur": str(exc)})
        except (ValueError, RecursionError):  # longueur, encodage ou JSON illisibles
            self._json(400, {"erreur": "Requête illisible."})
        except TimeoutError:
            self.close_connection = True
            self._json(400, {"erreur": "Corps de requête incomplet : délai dépassé."})
        except SparqlError as exc:
            self._json(503, {"erreur": str(exc)})
        except Exception:  # ne jamais couper la connexion sans réponse
            traceback.print_exc()
            self._json(500, {"erreur": "Erreur interne."})


def make_server(client, port=8000):
    handler = type("BoundHandler", (Handler,), {"client": client})
    return ThreadingHTTPServer(("127.0.0.1", port), handler)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--online", action="store_true", help="autorise les appels à Wikidata")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    client = SparqlClient(online=args.online, cache_dir=DATA_DIR / "state" / "web_cache",
                          fallback_dir=DEMO_CACHE)
    server = make_server(client, args.port)
    print(f"http://127.0.0.1:{args.port} ({'en ligne' if args.online else 'hors ligne'})")
    server.serve_forever()


if __name__ == "__main__":
    main()
