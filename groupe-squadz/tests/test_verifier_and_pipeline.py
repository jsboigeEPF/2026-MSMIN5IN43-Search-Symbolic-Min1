from src.decoders.llm_client import LLMClient
from src.decoders.pipeline import run_level
from src.tasks.task1_json import TASK1_DATASET
from src.tasks.task2_dsl import TASK2_DATASET
from src.tasks.task3_z3 import TASK3_DATASET
from src.verifier.independent_verifier import verify_task1, verify_task2


def test_mock_pipeline_all_levels():
    client = LLMClient("mock")
    for level in [0, 1, 2, 3]:
        r1 = run_level(client, "task1_json", TASK1_DATASET[0], level=level)
        assert r1["syntax_valid"] is True

        r2 = run_level(client, "task2_dsl", TASK2_DATASET[0], level=level)
        assert r2["syntax_valid"] is True

        r3 = run_level(client, "task3_z3", TASK3_DATASET[0], level=level)
        assert r3["syntax_valid"] is True


def test_unsat_schedule_detected_by_z3():
    client = LLMClient("mock")
    unsat_item = TASK3_DATASET[1]
    res = run_level(client, "task3_z3", unsat_item, level=3)
    assert res["syntax_valid"] is True
    assert res["constraint_valid"] is False
    assert res["attempts"] == 1


def test_task1_invalid_json_rejected():
    """Vérifie qu'un JSON violant le schéma TASK1_SCHEMA est rejeté."""
    invalid_json = (
        '{"title": "Panne", "priority": "urgent", '
        '"estimated_hours": 4.0, "tags": ["db"], "requires_escalation": true}'
    )
    res = verify_task1(invalid_json, TASK1_DATASET[0]["expected"])
    assert res["syntax_valid"] is False
    assert res["constraint_valid"] is False
    assert res["semantic_score"] == 0.0


def test_task2_invalid_dsl_rejected():
    """Vérifie qu'une requête DSL ne respectant pas DSL_GRAMMAR est rejetée."""
    invalid_dsl = 'SELECT * FROM logs WHERE status == "error"'
    res = verify_task2(invalid_dsl, TASK2_DATASET[0]["expected_tokens"])
    assert res["syntax_valid"] is False
    assert res["constraint_valid"] is False
    assert res["semantic_score"] == 0.0


def test_level3_repair_loop_recovers_after_error():
    """Vérifie qu'une sortie invalide au niveau 3 déclenche une réparation et réussit."""
    client = LLMClient("mock")
    calls = {"count": 0}
    original_generate = client.generate

    def flaky_generate(system_prompt, user_prompt, response_format=None, temperature=0.2):
        calls["count"] += 1
        if calls["count"] == 1:
            # JSON mal formé : _grammar_enforce ne peut pas le réparer seul, donc échec validation -> réparation
            return {
                "text": '{"title": "Incident test", "priority": "high"',
                "latency_ms": 5.0,
                "prompt_tokens": 10,
                "completion_tokens": 10,
                "total_tokens": 20,
            }
        return original_generate(system_prompt, user_prompt, response_format=response_format, temperature=temperature)

    client.generate = flaky_generate
    res = run_level(client, "task1_json", TASK1_DATASET[0], level=3)

    assert calls["count"] == 2
    assert res["attempts"] == 2
    assert res["syntax_valid"] is True
    assert res["constraint_valid"] is True