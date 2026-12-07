import json
from typing import Any, Dict
import jsonschema
from lark import Lark, LarkError

from src.tasks.task1_json import TASK1_SCHEMA
from src.tasks.task2_dsl import DSL_GRAMMAR
from src.tasks.task3_z3 import TASK3_SCHEMA, verify_schedule_with_z3

_DSL_PARSER = Lark(DSL_GRAMMAR, start="start", parser="earley")


def verify_task1(raw_output: str, expected: Dict[str, Any]) -> Dict[str, Any]:
    try:
        data = json.loads(raw_output)
        jsonschema.validate(instance=data, schema=TASK1_SCHEMA)
    except (json.JSONDecodeError, jsonschema.ValidationError) as exc:
        return {"syntax_valid": False, "constraint_valid": False, "semantic_score": 0.0, "error": str(exc)}

    score = 0.0
    if data["priority"] == expected["priority"]:
        score += 0.4
    if data["requires_escalation"] == expected["requires_escalation"]:
        score += 0.3
    if expected["min_hours"] <= data["estimated_hours"] <= expected["max_hours"]:
        score += 0.3

    return {"syntax_valid": True, "constraint_valid": True, "semantic_score": round(score, 2), "error": None}


def verify_task2(raw_output: str, expected_tokens: list[str]) -> Dict[str, Any]:
    cleaned = raw_output.strip()
    try:
        _DSL_PARSER.parse(cleaned)
    except LarkError as exc:
        return {"syntax_valid": False, "constraint_valid": False, "semantic_score": 0.0, "error": str(exc)}

    hits = sum(1 for tok in expected_tokens if tok in cleaned)
    score = hits / max(1, len(expected_tokens))
    return {"syntax_valid": True, "constraint_valid": True, "semantic_score": round(score, 2), "error": None}


def verify_task3(raw_output: str, spec: Dict[str, Any]) -> Dict[str, Any]:
    try:
        data = json.loads(raw_output)
        jsonschema.validate(instance=data, schema=TASK3_SCHEMA)
    except (json.JSONDecodeError, jsonschema.ValidationError) as exc:
        return {"syntax_valid": False, "constraint_valid": False, "semantic_score": 0.0, "error": str(exc)}

    ok, errors = verify_schedule_with_z3(data["schedule"], spec)
    return {
        "syntax_valid": True,
        "constraint_valid": ok,
        "semantic_score": 1.0 if ok else 0.0,
        "error": "; ".join(errors) if errors else None
    }