"""Requêtes SPARQL. Les valeurs d'entités sont groupées en une seule requête."""

_LABEL = 'OPTIONAL {{ {0} rdfs:label {1} . FILTER(LANG({1}) IN ("fr", "mul")) }}'


def entity_query(pairs):
    """Toutes les déclarations (rang, date, partie) pour des couples (entité, propriété)."""
    values = "\n    ".join(f"(wd:{e} p:{p} psv:{p} psn:{p})" for e, p in sorted(set(pairs)))
    return f"""SELECT ?entity ?label ?prop ?statement ?rank ?raw ?rawUnit ?norm ?normUnit ?date ?part ?partLabel WHERE {{
  VALUES (?entity ?prop ?psv ?psn) {{
    {values}
  }}
  {_LABEL.format("?entity", "?label")}
  OPTIONAL {{
    ?entity ?prop ?statement .
    ?statement wikibase:rank ?rank ;
               ?psv [ wikibase:quantityAmount ?raw ; wikibase:quantityUnit ?rawUnit ] .
    OPTIONAL {{ ?statement ?psn [ wikibase:quantityAmount ?norm ; wikibase:quantityUnit ?normUnit ] . }}
    OPTIONAL {{ ?statement pq:P585 ?date . }}
    OPTIONAL {{ ?statement pq:P518 ?part . {_LABEL.format("?part", "?partLabel")} }}
  }}
}}"""


def named_query(pairs):
    """Même résultat que entity_query, pour des entités désignées par leur libellé exact."""
    values = "\n    ".join(f'("{name}"@{lang} "{name}" wdt:{p} p:{p} psv:{p} psn:{p})'
                           for name, p in sorted(set(pairs)) for lang in ("fr", "en", "mul"))
    return f"""SELECT DISTINCT ?name ?entity ?label ?prop ?statement ?rank ?raw ?rawUnit ?norm ?normUnit ?date ?part ?partLabel WHERE {{
  VALUES (?searched ?name ?direct ?prop ?psv ?psn) {{
    {values}
  }}
  ?entity rdfs:label ?searched ; ?direct [] .
  BIND(STR(?searched) AS ?label)
  ?entity ?prop ?statement .
  ?statement wikibase:rank ?rank ;
             ?psv [ wikibase:quantityAmount ?raw ; wikibase:quantityUnit ?rawUnit ] .
  OPTIONAL {{ ?statement ?psn [ wikibase:quantityAmount ?norm ; wikibase:quantityUnit ?normUnit ] . }}
  OPTIONAL {{ ?statement pq:P585 ?date . }}
  OPTIONAL {{ ?statement pq:P518 ?part . {_LABEL.format("?part", "?partLabel")} }}
}}"""


# Périmètre : entités ayant un code INSEE (P374) et sans date de dissolution, hors
# arrondissements municipaux, reconnus à leur code (Paris 75101-75120, Marseille
# 13201-13216, Lyon 69381-69389).
COMMUNES = f"""SELECT ?item ?label ?value WHERE {{
  {{
    SELECT ?item (MAX(?population) AS ?value) WHERE {{
      ?item wdt:P374 ?insee ; wdt:P1082 ?population .
      FILTER(?population > 150000)
      FILTER(!REGEX(?insee, "^(751(0[1-9]|1[0-9]|20)|132(0[1-9]|1[0-6])|6938[1-9])$"))
      FILTER NOT EXISTS {{ ?item wdt:P576 ?end . }}
    }}
    GROUP BY ?item
  }}
  {_LABEL.format("?item", "?label")}
}}
ORDER BY DESC(?value)"""

# Périmètre : instances directes de « rivière / fleuve », plus le Nil et l'Amazone ;
# longueurs de plus de 5 000 km, converties en mètres.
RIVERS = f"""SELECT ?item ?label ?statement ?rank ?value WHERE {{
  {{ ?item wdt:P31 wd:Q4022 . }} UNION {{ VALUES ?item {{ wd:Q3392 wd:Q3783 }} }}
  ?item p:P2043 ?statement .
  ?statement wikibase:rank ?rank ; psn:P2043 [ wikibase:quantityAmount ?value ] .
  FILTER(?value > 5000000 && ?rank != wikibase:DeprecatedRank)
  {_LABEL.format("?item", "?label")}
}}
ORDER BY DESC(?value)"""
