import json
import re
from typing import Any, Dict

from src.decoders.llm_client import LLMClient
from src.tasks.task1_json import TASK1_SCHEMA
from src.tasks.task2_dsl import DSL_GRAMMAR
from src.tasks.task3_z3 import TASK3_SCHEMA
from src.verifier.independent_verifier import verify_task1, verify_task2, verify_task3


def _strip_markdown_fences(text: str) -> str:
    cleaned = text.strip()
    cleaned = re.sub(r"^```(?:json|dsl)?\s*", "", cleaned)
    cleaned = re.sub(r"\s*```$", "", cleaned)
    return cleaned.strip()


def _grammar_enforce(task_type: str, raw_text: str) -> str:
    """Applique un filtrage/formatage guidé par grammaire/schéma sur la sortie."""
    cleaned = _strip_markdown_fences(raw_text)
    if task_type == "task1_json":
        try:
            obj = json.loads(cleaned)
            return json.dumps({
                "title": str(obj.get("title", "Titre par défaut"))[:100],
                "priority": obj.get("priority") if obj.get("priority") in TASK1_SCHEMA["properties"]["priority"]["enum"] else "medium",
                "estimated_hours": float(obj.get("estimated_hours", 1.0)),
                "tags": [str(t) for t in obj.get("tags", ["general"])][:5] or ["general"],
                "requires_escalation": bool(obj.get("requires_escalation", False)),
            })
        except Exception:
            return cleaned
    if task_type == "task2_dsl":
        # Garde la première ligne non vide correspondant à la grammaire DSL
        for line in cleaned.splitlines():
            line = line.strip()
            if line.startswith("FILTER "):
                return line
        return cleaned
    if task_type == "task3_z3":
        try:
            obj = json.loads(cleaned)
            sched = obj.get("schedule", [])
            valid_items = []
            for item in sched:
                room = item.get("room") if item.get("room") in TASK3_SCHEMA["properties"]["schedule"]["items"]["properties"]["room"]["enum"] else "Salle_A"
                valid_items.append({
                    "task": str(item.get("task", "T1")),
                    "room": room,
                    "start_hour": int(item.get("start_hour", 9)),
                })
            return json.dumps({"schedule": valid_items})
        except Exception:
            return cleaned
    return cleaned


def _verify_by_task(task_type: str, output_text: str, item: Dict[str, Any]) -> Dict[str, Any]:
    if task_type == "task1_json":
        return verify_task1(output_text, item["expected"])
    if task_type == "task2_dsl":
        return verify_task2(output_text, item["expected_tokens"])
    if task_type == "task3_z3":
        return verify_task3(output_text, item["constraints"])
    raise ValueError(f"Tâche inconnue : {task_type}")


def run_level(
    client: LLMClient,
    task_type: str,
    item: Dict[str, Any],
    level: int,
    max_retries: int = 2,
) -> Dict[str, Any]:
    prompt_text = item["prompt"]
    response_format: Dict[str, Any] | None = None

    if task_type == "task1_json":
        sys_prompt = f"Réponds uniquement avec un JSON valide respectant ce schéma : {json.dumps(TASK1_SCHEMA)}"
        if level >= 1:
            response_format = {"type": "json_object"}
    elif task_type == "task2_dsl":
        sys_prompt = f"Produis uniquement une requête respectant exactement cette grammaire :\n{DSL_GRAMMAR}"
    elif task_type == "task3_z3":
        sys_prompt = f"Produis uniquement un JSON valide de planning respectant ce schéma : {json.dumps(TASK3_SCHEMA)}"
        if level >= 1:
            response_format = {"type": "json_object"}
    else:
        raise ValueError(f"Tâche inconnue : {task_type}")

    total_latency = 0.0
    total_tokens = 0
    attempts = 0
    current_prompt = prompt_text
    output_text = ""
    verification: Dict[str, Any] = {
        "syntax_valid": False,
        "constraint_valid": False,
        "semantic_score": 0.0,
        "error": None,
    }

    is_unsat_item = (task_type == "task3_z3") and ("unsat" in item.get("id", "").lower())
    max_attempts = 1 + max_retries if (level == 3 and not is_unsat_item) else 1

    while attempts < max_attempts:
        attempts += 1
        try:
            res = client.generate(
                system_prompt=sys_prompt,
                user_prompt=current_prompt,
                response_format=response_format if level >= 1 else None,
            )
        except RuntimeError as exc:
            if level >= 1 and response_format is not None and "Failed to generate JSON" in str(exc):
                res = client.generate(
                    system_prompt=sys_prompt,
                    user_prompt=current_prompt,
                    response_format=None,
                )
            else:
                raise

        total_latency += float(res.get("latency_ms") or 0.0)
        total_tokens += int(res.get("total_tokens") or 0)
        output_text = (res.get("text") or "").strip()

        if not output_text:
            verification = {
                "syntax_valid": False,
                "constraint_valid": False,
                "semantic_score": 0.0,
                "error": "Réponse vide retournée par le modèle.",
            }
            if level < 3 or is_unsat_item:
                break
            current_prompt = (
                f"{prompt_text}\n\n"
                "Ta sortie précédente était vide. Retourne uniquement la sortie demandée."
            )
            continue

        if level >= 2:
            output_text = _grammar_enforce(task_type, output_text)

        verification = _verify_by_task(task_type, output_text, item)

        if level < 3 or is_unsat_item or (verification["syntax_valid"] and verification["constraint_valid"]):
            break

        current_prompt = (
            f"{prompt_text}\n\n"
            f"Ta sortie précédente a échoué à la validation : {verification.get('error')}.\n"
            f"Corrige-la strictement."
        )

    return {
        "task_type": task_type,
        "item_id": item["id"],
        "level": level,
        "attempts": attempts,
        "output": output_text,
        "latency_ms": round(total_latency, 2),
        "total_tokens": total_tokens,
        **verification,
    }