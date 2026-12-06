"""Résolution des contradictions (lot B). Spécification : README, section « Règle de résolution (C4) ».

    python -m provenance.resolve [affirmations.jsonl …] [--out data/raw/resolved.csv]

Sans fichier en argument, lit data/raw/claims/*.jsonl. Pour chaque (film, propriété fonctionnelle)
de la vue courante, chaque stratégie choisit une valeur ; à égalité, elle s'abstient (pas de ligne).
Sortie : resolved.csv = entity_id, property, value, score, strategy.
"""
import argparse
import csv
import math
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

from provenance.claims import AS_OF_FORMAT, METHODS, PROPERTIES, SOURCES, confidence, read_jsonl

ROOT = Path(__file__).resolve().parents[2]
CLAIMS_DIR = ROOT / "data/raw/claims"
OUT = ROOT / "data/raw/resolved.csv"

MAIN = "accu"  # la stratégie dont les valeurs sont assertées dans le graphe final
N_FALSE = 10  # ACCU : nombre de valeurs fausses plausibles pour une propriété
SMOOTHING = 2  # accu_learned : poids de la fiabilité a priori, en nombre d'observations fictives
ROUNDS = 10  # accu_learned : nombre d'itérations


def current_view(claims):
    """Pour chaque (film, propriété, source), les affirmations du as_of le plus récent."""
    latest = {}
    for c in claims:
        key = (c["entity_id"], c["property"], c["source"])
        latest[key] = max(latest.get(key, ""), c["as_of"])
    return [c for c in claims if c["as_of"] == latest[(c["entity_id"], c["property"], c["source"])]]


def candidates(claims):
    """(film, propriété fonctionnelle) -> valeur -> source -> affirmation (la plus confiante si doublon)."""
    items = defaultdict(lambda: defaultdict(dict))
    for c in current_view(claims):
        if PROPERTIES[c["property"]][0]:
            by_source = items[(c["entity_id"], c["property"])][c["value"]]
            if c["source"] not in by_source or confidence(c) > confidence(by_source[c["source"]]):
                by_source[c["source"]] = c
    return items


def vote(accuracy):
    """Vote ACCU d'une source de précision `accuracy` (Dong et al., VLDB 2009)."""
    a = min(max(accuracy, 0.01), 0.99)
    return math.log(N_FALSE * a / (1 - a))


def accu_scores(values, accuracy):
    return {v: sum(vote(accuracy(c)) for c in by_source.values()) for v, by_source in values.items()}


def learn_accuracy(items):
    """Précision de chaque (source, propriété), apprise des accords entre sources.

    On part de la fiabilité a priori ; à chaque tour, la précision d'une source sur une propriété devient
    la probabilité moyenne (softmax des votes ACCU) des valeurs qu'elle affirme, lissée vers l'a priori."""
    accuracy = {}

    def claim_accuracy(c):
        prior = SOURCES[c["source"]][1]
        return accuracy.get((c["source"], c["property"]), prior) * METHODS[c["method"]]

    for _ in range(ROUNDS):
        seen = defaultdict(list)
        for values in items.values():
            scores = accu_scores(values, claim_accuracy)
            top = max(scores.values())
            weights = {v: math.exp(s - top) for v, s in scores.items()}
            total = sum(weights.values())
            for v, by_source in values.items():
                for c in by_source.values():
                    seen[(c["source"], c["property"])].append(weights[v] / total)
        accuracy = {(s, p): (SMOOTHING * SOURCES[s][1] + sum(ps)) / (SMOOTHING + len(ps))
                    for (s, p), ps in seen.items()}
    return accuracy, claim_accuracy


def epoch(as_of):
    return int(datetime.strptime(as_of, AS_OF_FORMAT).replace(tzinfo=timezone.utc).timestamp())


def strategies(items):
    """Nom -> fonction (valeurs d'un item) -> score de chaque valeur. La valeur au score maximal gagne."""
    _, learned = learn_accuracy(items)
    return {
        "majority": lambda vals: {v: len(srcs) for v, srcs in vals.items()},
        "source_priority": lambda vals: {v: max(SOURCES[s][1] for s in srcs) for v, srcs in vals.items()},
        "max_confidence": lambda vals: {v: max(map(confidence, srcs.values())) for v, srcs in vals.items()},
        "weighted_vote": lambda vals: {v: sum(map(confidence, srcs.values())) for v, srcs in vals.items()},
        "noisy_or": lambda vals: {v: 1 - math.prod(1 - confidence(c) for c in srcs.values())
                                  for v, srcs in vals.items()},
        "most_recent": lambda vals: {v: max(epoch(c["as_of"]) for c in srcs.values()) for v, srcs in vals.items()},
        "accu": lambda vals: accu_scores(vals, confidence),
        "accu_learned": lambda vals: accu_scores(vals, learned),
    }


def resolve(claims):
    """Lignes de resolved.csv : une par (film, propriété fonctionnelle, stratégie), sauf abstention."""
    items = candidates(claims)
    named = strategies(items)
    rows = []
    for (entity_id, prop), values in sorted(items.items()):
        for name, score in named.items():
            scores = score(values)
            best = max(scores.values())
            winners = [v for v, s in scores.items() if math.isclose(s, best, rel_tol=1e-9)]
            if len(winners) == 1:
                rows.append({"entity_id": entity_id, "property": prop, "value": winners[0],
                             "score": round(best, 4), "strategy": name})
    return rows


def write_csv(rows, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["entity_id", "property", "value", "score", "strategy"])
        writer.writeheader()
        writer.writerows(rows)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Résout les contradictions (règle C4) et écrit resolved.csv.")
    parser.add_argument("claims", nargs="*", type=Path, help="défaut : data/raw/claims/*.jsonl")
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args(argv)
    files = args.claims or sorted(CLAIMS_DIR.glob("*.jsonl"))
    if not files:
        sys.exit(f"resolve : aucun fichier d'affirmations dans {CLAIMS_DIR}")
    claims = [c for path in files for c in read_jsonl(path)]
    rows = resolve(claims)
    write_csv(rows, args.out)
    items = candidates(claims)
    contested = sum(len(values) > 1 for values in items.values())
    print(f"resolve : {len(items)} (film, propriété) dont {contested} en contradiction -> {args.out}")
    for name in strategies(items):
        decided = sum(r["strategy"] == name for r in rows)
        print(f"  {name:<16} {decided} décidés, {len(items) - decided} abstentions")


if __name__ == "__main__":
    main()
