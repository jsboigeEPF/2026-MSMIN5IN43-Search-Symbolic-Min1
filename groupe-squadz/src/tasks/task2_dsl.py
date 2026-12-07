from typing import Any, Dict, List

# Grammaire formelle de notre mini-DSL (utilisée par le parseur et adaptable en GBNF)
DSL_GRAMMAR = r"""
start: "FILTER" condition ("AND" condition)* ("ORDER BY" FIELD DIRECTION)? ("LIMIT" INT)?
condition: FIELD OP value
FIELD: "status" | "priority" | "latency_ms" | "service" | "region"
OP: "==" | "!=" | ">=" | "<=" | ">" | "<"
DIRECTION: "ASC" | "DESC"
value: STRING | INT
STRING: /"[a-zA-Z0-9_\-]+"/
INT: /[0-9]+/

%import common.WS
%ignore WS
"""

# Équivalent GBNF pour llama.cpp / outlines
DSL_GBNF = r"""
root        ::= "FILTER " condition (" AND " condition)* (" ORDER BY " field " " direction)? (" LIMIT " int)?
condition   ::= field " " op " " value
field       ::= "status" | "priority" | "latency_ms" | "service" | "region"
op          ::= "==" | "!=" | ">=" | "<=" | ">" | "<"
direction   ::= "ASC" | "DESC"
value       ::= string | int
string      ::= "\"" [a-zA-Z0-9_-]+ "\""
int         ::= [0-9]+
"""

TASK2_DATASET: List[Dict[str, Any]] = [
    {
        "id": "t2_01",
        "prompt": "Donne les 10 premiers logs du service auth en erreur (status error), triés par latency_ms décroissant.",
        "expected_tokens": ["FILTER", "service", "\"auth\"", "status", "\"error\"", "ORDER BY latency_ms DESC", "LIMIT 10"]
    },
    {
        "id": "t2_02",
        "prompt": "Filtre les requêtes de la région eu-west dont la latence est supérieure ou égale à 250 ms, limite à 5 résultats.",
        "expected_tokens": ["FILTER", "region", "\"eu-west\"", "latency_ms >= 250", "LIMIT 5"]
    },
    {
        "id": "t2_03",
        "prompt": "Affiche les incidents ouverts (status open) de priorité supérieure à 2 triés par priority croissant.",
        "expected_tokens": ["FILTER", "status", "\"open\"", "priority > 2", "ORDER BY priority ASC"]
    }
]