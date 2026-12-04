"""Accès au Wikidata Query Service avec cache disque et limitation de débit.

Règles :
- une réponse en cache n'est jamais redemandée ;
- hors ligne par défaut : le réseau doit être activé explicitement ;
- les requêtes partent une par une, espacées d'au moins ``min_interval`` secondes ;
- ``Retry-After`` est respecté, y compris après redémarrage du programme.

Limite connue : l'état est partagé par fichier mais sans verrou ; ne pas lancer
deux processus en ligne en même temps.
"""

import hashlib
import json
import os
import time
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

import requests

WDQS_URL = "https://query.wikidata.org/sparql"
USER_AGENT = "factcheck-student-project/0.1 (educational SPARQL client)"
DATA_DIR = Path(__file__).resolve().parents[2] / "data"
RETRY_STATUS = {429, 502, 503, 504}


class SparqlError(Exception):
    """Erreur de base du client."""


class CacheMiss(SparqlError):
    """Requête absente du cache alors que le client est hors ligne."""


class QueryError(SparqlError):
    """Requête refusée ou en échec côté serveur : réessayer ne servirait à rien."""


class ServiceUnavailable(SparqlError):
    """Service injoignable, saturé ou réponse illisible."""


class RateLimited(ServiceUnavailable):
    """Le serveur demande d'attendre plus longtemps que ce que l'on accepte."""


class SparqlClient:
    def __init__(self, cache_dir=DATA_DIR / "cache", state_dir=DATA_DIR / "state",
                 online=False, endpoint=WDQS_URL, min_interval=5.0, timeout=65.0,
                 max_retries=2, max_wait=120.0, session=None,
                 sleep=time.sleep, clock=time.time, fallback_dir=None):
        self.cache_dir = Path(cache_dir)
        # Cache de secours, en lecture seule (démonstration sans réseau).
        self.fallback_dir = Path(fallback_dir) if fallback_dir else None
        self.state_dir = Path(state_dir)
        self.online = online
        self.endpoint = endpoint
        self.min_interval = min_interval
        self.timeout = timeout
        self.max_retries = max_retries
        self.max_wait = max_wait
        self.session = session or requests.Session()
        self.sleep = sleep
        self.clock = clock

    def cache_path(self, query):
        key = hashlib.sha256(f"{self.endpoint}\n{query.strip()}".encode()).hexdigest()
        return self.cache_dir / f"{key[:20]}.json"

    def cached_path(self, query):
        """Fichier à lire : le cache, sinon le cache de secours."""
        path = self.cache_path(query)
        if not path.exists() and self.fallback_dir and (self.fallback_dir / path.name).exists():
            return self.fallback_dir / path.name
        return path

    def query(self, query):
        """Renvoie un dict : rows, fetched_at, from_cache.

        ``rows`` vide est un résultat valide (donnée absente), mis en cache.
        """
        path = self.cached_path(query)
        if path.exists():
            try:
                entry = json.loads(path.read_text(encoding="utf-8"))
                return {"rows": entry["rows"], "fetched_at": entry["fetched_at"],
                        "from_cache": True}
            except (ValueError, KeyError, TypeError) as exc:
                raise SparqlError(f"Cache illisible : {path}") from exc
        if not self.online:
            raise CacheMiss(f"Requête absente du cache ({path.name}) en mode hors ligne.")

        rows = self._fetch(
            query, lambda: self.session.post(
                self.endpoint, data={"query": query},
                headers={"User-Agent": USER_AGENT, "Accept": "application/sparql-results+json"},
                timeout=self.timeout), self._parse)
        fetched_at = self._now_iso()
        self._write_json(path, {"endpoint": self.endpoint, "query": query.strip(),
                                "fetched_at": fetched_at, "rows": rows})
        return {"rows": rows, "fetched_at": fetched_at, "from_cache": False}

    def get_json(self, url, params, transform):
        """GET JSON (API MediaWiki) avec le même cache et la même limitation de débit.

        Seul le résultat de ``transform`` est écrit sur le disque.
        """
        key = url + "?" + "&".join(f"{k}={v}" for k, v in sorted(params.items()))
        path = self.cached_path(key)
        if path.exists():
            try:
                return json.loads(path.read_text(encoding="utf-8"))["data"]
            except (ValueError, KeyError, TypeError) as exc:
                raise SparqlError(f"Cache illisible : {path}") from exc
        if not self.online:
            raise CacheMiss(f"Requête absente du cache ({path.name}) en mode hors ligne.")

        def parse(response):
            try:
                payload = response.json()
            except ValueError as exc:
                raise ServiceUnavailable("Réponse illisible ou tronquée.") from exc
            if "error" in payload:  # l'API signale ses erreurs avec un statut 200
                raise ServiceUnavailable(f"Erreur d'API : {payload['error'].get('code')}")
            return transform(payload)

        data = self._fetch(
            key, lambda: self.session.get(url, params=params, timeout=self.timeout,
                                          headers={"User-Agent": USER_AGENT}), parse)
        self._write_json(path, {"request": key, "fetched_at": self._now_iso(), "data": data})
        return data

    def _fetch(self, query, send, parse):
        for attempt in range(self.max_retries + 1):
            self._wait_turn()
            retry_after = None
            try:
                response = send()
            except requests.RequestException as exc:
                reason = type(exc).__name__
                self._log(reason, query)
            else:
                status = response.status_code
                reason = f"HTTP {status}"
                self._log(reason, query)
                if status == 200:
                    return parse(response)
                if status not in RETRY_STATUS:
                    raise QueryError(f"{reason} : {response.text[:300]}")
                retry_after = self._retry_after(response.headers.get("Retry-After"))

            delay = retry_after if retry_after is not None else 10.0 * 2 ** attempt
            # Mémorisé avant tout abandon : le prochain lancement attendra aussi.
            self._update_state(blocked_until=self.clock() + delay)
            if delay > self.max_wait:
                raise RateLimited(f"{reason} : attendre {delay:.0f} s avant de réessayer.")
        raise ServiceUnavailable(f"{reason} après {self.max_retries + 1} essais.")

    def _wait_turn(self):
        state = self._read_state()
        now = self.clock()
        wait = max(state.get("last_call", 0) + self.min_interval - now,
                   state.get("blocked_until", 0) - now, 0)
        if wait > self.max_wait and state.get("blocked_until", 0) > now:
            raise RateLimited(f"Service en pause : encore {wait:.0f} s à attendre.")
        if wait:
            self.sleep(wait)
        self._update_state(last_call=self.clock())

    def _retry_after(self, value):
        if not value:
            return None
        try:
            return max(float(value), 0.0)
        except ValueError:
            try:
                return max(parsedate_to_datetime(value).timestamp() - self.clock(), 0.0)
            except (TypeError, ValueError):
                return None

    @staticmethod
    def _parse(response):
        try:
            payload = response.json()
            if "boolean" in payload:  # requête ASK
                return [{"boolean": {"type": "literal", "value": str(payload["boolean"]).lower()}}]
            return payload["results"]["bindings"]
        except (ValueError, KeyError, TypeError) as exc:
            # WDQS peut tronquer le JSON quand une requête dépasse son délai.
            raise ServiceUnavailable("Réponse illisible ou tronquée.") from exc

    def _read_state(self):
        try:
            return json.loads((self.state_dir / "rate.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}

    def _update_state(self, **values):
        self._write_json(self.state_dir / "rate.json", {**self._read_state(), **values})

    def _now_iso(self):
        return datetime.fromtimestamp(self.clock(), timezone.utc).isoformat(timespec="seconds")

    def _log(self, outcome, query):
        self.state_dir.mkdir(parents=True, exist_ok=True)
        with open(self.state_dir / "requests.log", "a", encoding="utf-8") as log:
            log.write(f"{self._now_iso()}\t{outcome}\t{self.cache_path(query).stem}\n")

    @staticmethod
    def _write_json(path, data):
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
        os.replace(tmp, path)
