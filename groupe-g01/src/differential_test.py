"""Comparaison des attentes SMT avec les validateurs Python."""

import json
from collections.abc import Callable, Iterable, Iterator, Mapping
from pathlib import Path

if __package__:
    from .validators import VALIDATORS
else:
    from validators import VALIDATORS


_OUTCOMES = {
    (True, True): "true_positive",
    (False, False): "true_negative",
    (False, True): "false_positive",
    (True, False): "false_negative",
}
_DIVERGENCES = ("false_positive", "false_negative")
_FIELDS = ("format", "input", "expected", "violated_constraint")


def _json_lines(source: str) -> Iterator:
    for line in source.splitlines():
        if line.strip():
            try:
                yield json.loads(line)
            except json.JSONDecodeError as error:
                yield error


def _records(source: Mapping | Iterable | str | Path) -> Iterator:
    if isinstance(source, Path):
        document = source.read_text(encoding="utf-8-sig")
        if source.suffix.lower() == ".jsonl":
            yield from _json_lines(document)
            return
        if source.suffix.lower() == ".json":
            try:
                source = json.loads(document)
            except json.JSONDecodeError as error:
                yield error
                return
            if isinstance(source, list):
                yield from source
            elif isinstance(source, Mapping) and isinstance(source.get("cases"), list):
                yield from source["cases"]
            else:
                yield source
            return
        source = document
    if isinstance(source, str):
        if not source.strip():
            return
        try:
            document = json.loads(source)
        except json.JSONDecodeError:
            yield from _json_lines(source)
        else:
            if isinstance(document, list):
                yield from document
            elif isinstance(document, Mapping) and isinstance(document.get("cases"), list):
                yield from document["cases"]
            else:
                yield document
    elif isinstance(source, Mapping):
        if isinstance(source.get("cases"), list):
            yield from source["cases"]
        else:
            yield source
    elif isinstance(source, Iterable) and not isinstance(source, (bytes, bytearray)):
        yield from source
    else:
        yield source


def _evaluate(index: int, record: object, validators: Mapping) -> dict:
    result = dict.fromkeys(_FIELDS)
    result.update(index=index, actual=None)
    if isinstance(record, json.JSONDecodeError):
        return dict(result, status="malformed", reason=f"JSON invalide : {record.msg}")
    if not isinstance(record, Mapping):
        return dict(result, status="malformed", reason="Objet attendu")

    missing = [field for field in _FIELDS if field not in record]
    if missing:
        return dict(result, status="malformed", reason=f"Champs manquants : {', '.join(missing)}")

    format_name, value, expected, constraint = (record[field] for field in _FIELDS)
    unknown = isinstance(expected, str) and expected == "unknown"
    if not isinstance(format_name, str) or not format_name.strip():
        return dict(result, status="malformed", reason="Format non vide attendu")
    if type(expected) is not bool and not unknown:
        return dict(result, status="malformed", reason="Attendu : booléen ou 'unknown'")
    # Z3 peut retourner unknown avant de produire une chaîne à tester.
    if not isinstance(value, str) and not (unknown and value is None):
        return dict(result, status="malformed", reason="Chaîne à tester invalide")
    if constraint is not None and not isinstance(constraint, str):
        return dict(result, status="malformed", reason="Contrainte : chaîne ou null attendue")

    result.update({field: record[field] for field in _FIELDS})
    if format_name not in validators:
        return dict(result, status="unknown_format", reason="Aucun validateur enregistré")
    if unknown:
        return dict(result, status="unknown", reason="Résultat SMT indéterminé")

    actual = validators[format_name](value)
    if type(actual) is not bool:
        raise TypeError(f"Le validateur {format_name!r} doit retourner un booléen")
    return dict(result, actual=actual, status=_OUTCOMES[expected, actual])


def run_differential_tests(
    source: Mapping | Iterable | str | Path,
    validators: Mapping[str, Callable[[str], bool]] | None = None,
) -> dict:
    """Compare un cas, un itérable de cas, du texte JSON/JSONL ou un Path UTF-8.

    Le rapport contient summary, results et divergences, sérialisables en JSON.
    Les indices commencent à 1. Seuls les cas comparables entrent dans le taux
    de divergence, exprimé en pourcentage (None si aucun cas comparable).
    """
    registry = VALIDATORS if validators is None else validators
    summary = dict.fromkeys((*_OUTCOMES.values(), "unknown", "unknown_format", "malformed"), 0)
    results = []
    divergences = []
    for index, record in enumerate(_records(source), start=1):
        result = _evaluate(index, record, registry)
        results.append(result)
        status = result["status"]
        summary[status] += 1
        if status in _DIVERGENCES:
            divergences.append(result)

    comparable = sum(summary[outcome] for outcome in _OUTCOMES.values())
    summary.update(
        total=len(results),
        comparable=comparable,
        divergence_count=len(divergences),
        divergence_rate=100 * len(divergences) / comparable if comparable else None,
    )
    return {"summary": summary, "results": results, "divergences": divergences}
