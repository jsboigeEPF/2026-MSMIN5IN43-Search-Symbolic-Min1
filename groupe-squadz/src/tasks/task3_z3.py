from typing import Any, Dict, List, Tuple
import z3

TASK3_SCHEMA: Dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "required": ["schedule"],
    "properties": {
        "schedule": {
            "type": "array",
            "minItems": 1,
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["task", "room", "start_hour"],
                "properties": {
                    "task": {"type": "string"},
                    "room": {"type": "string", "enum": ["Salle_A", "Salle_B"]},
                    "start_hour": {"type": "integer", "minimum": 8, "maximum": 18}
                }
            }
        }
    }
}

TASK3_DATASET: List[Dict[str, Any]] = [
    {
        "id": "t3_01",
        "prompt": (
            "Planifie 3 réunions entre 9h et 13h dans Salle_A ou Salle_B (sans chevauchement dans la même salle) : "
            "T1 (durée 2h, doit finir au plus tard à 12h), "
            "T2 (durée 2h, ne peut pas commencer avant 10h), "
            "T3 (durée 1h, doit être dans Salle_A après T1)."
        ),
        "constraints": {
            "day_start": 9,
            "day_end": 13,
            "rooms": ["Salle_A", "Salle_B"],
            "tasks": {
                "T1": {"duration": 2, "earliest": 9, "latest_end": 12},
                "T2": {"duration": 2, "earliest": 10, "latest_end": 13},
                "T3": {"duration": 1, "earliest": 9, "latest_end": 13, "required_room": "Salle_A"}
            },
            "precedence": [("T1", "T3")]
        }
    },
    {
        "id": "t3_02_unsat",
        "prompt": (
            "Planifie 3 réunions de 2h chacune (T1, T2, T3) uniquement dans Salle_A entre 9h et 12h sans chevauchement."
        ),
        "constraints": {
            "day_start": 9,
            "day_end": 12,
            "rooms": ["Salle_A"],
            "tasks": {
                "T1": {"duration": 2, "earliest": 9, "latest_end": 12, "required_room": "Salle_A"},
                "T2": {"duration": 2, "earliest": 9, "latest_end": 12, "required_room": "Salle_A"},
                "T3": {"duration": 2, "earliest": 9, "latest_end": 12, "required_room": "Salle_A"}
            },
            "precedence": []
        }
    }
]


def verify_schedule_with_z3(schedule: List[Dict[str, Any]], spec: Dict[str, Any]) -> Tuple[bool, List[str]]:
    """Vérifie avec Z3 si le planning proposé satisfait toutes les contraintes du problème."""
    errors: List[str] = []
    tasks_spec = spec["tasks"]
    by_name = {item["task"]: item for item in schedule}

    if set(by_name.keys()) != set(tasks_spec.keys()):
        errors.append(f"Tâches attendues {set(tasks_spec.keys())}, reçues {set(by_name.keys())}")
        return False, errors

    solver = z3.Solver()
    starts = {}
    rooms = {}

    for t_name, t_info in tasks_spec.items():
        item = by_name[t_name]
        s = z3.Int(f"start_{t_name}")
        r = z3.String(f"room_{t_name}")
        starts[t_name] = s
        rooms[t_name] = r

        # Fixer aux valeurs proposées par le LLM
        solver.add(s == int(item["start_hour"]))
        solver.add(r == str(item["room"]))

        # Contraintes du domaine
        dur = t_info["duration"]
        solver.add(s >= t_info["earliest"])
        solver.add(s + dur <= t_info["latest_end"])
        solver.add(z3.Or([r == rm for rm in spec["rooms"]]))
        if "required_room" in t_info:
            solver.add(r == t_info["required_room"])

    # Non-chevauchement si même salle
    task_names = list(tasks_spec.keys())
    for i in range(len(task_names)):
        for j in range(i + 1, len(task_names)):
            t1, t2 = task_names[i], task_names[j]
            d1, d2 = tasks_spec[t1]["duration"], tasks_spec[t2]["duration"]
            solver.add(
                z3.Implies(
                    rooms[t1] == rooms[t2],
                    z3.Or(starts[t1] + d1 <= starts[t2], starts[t2] + d2 <= starts[t1])
                )
            )

    # Précédences
    for before, after in spec.get("precedence", []):
        d_before = tasks_spec[before]["duration"]
        solver.add(starts[before] + d_before <= starts[after])

    if solver.check() == z3.sat:
        return True, []
    return False, ["Violation des contraintes Z3 (collision, horaire ou précédence)."]