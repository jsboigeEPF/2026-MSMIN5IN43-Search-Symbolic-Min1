from typing import Any, Dict, List

TASK1_SCHEMA: Dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "required": ["title", "priority", "estimated_hours", "tags", "requires_escalation"],
    "properties": {
        "title": {"type": "string", "minLength": 3, "maxLength": 100},
        "priority": {"type": "string", "enum": ["low", "medium", "high", "critical"]},
        "estimated_hours": {"type": "number", "minimum": 0.5, "maximum": 100},
        "tags": {
            "type": "array",
            "minItems": 1,
            "maxItems": 5,
            "items": {"type": "string", "minLength": 2}
        },
        "requires_escalation": {"type": "boolean"}
    }
}

TASK1_DATASET: List[Dict[str, Any]] = [
    {
        "id": "t1_01",
        "prompt": "Panne critique sur la base de données de production depuis 10 minutes. Il faut escalader immédiatement au niveau 2, estimation 4 heures. Tags: database, prod.",
        "expected": {"priority": "critical", "requires_escalation": True, "min_hours": 3.0, "max_hours": 5.0}
    },
    {
        "id": "t1_02",
        "prompt": "Petite faute d'orthographe sur la page À propos du site vitrine. Aucune urgence, pas d'escalade, environ 1 heure de travail. Tag: ui.",
        "expected": {"priority": "low", "requires_escalation": False, "min_hours": 0.5, "max_hours": 2.0}
    },
    {
        "id": "t1_03",
        "prompt": "Lentilles de latence sur l'API de paiement pour 15% des clients. Priorité haute, escalade requise vers l'équipe réseau, environ 6.5 heures.",
        "expected": {"priority": "high", "requires_escalation": True, "min_hours": 5.0, "max_hours": 8.0}
    }
]