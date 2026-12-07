from src.decoders.llm_client import LLMClient
from src.decoders.pipeline import run_level
from src.tasks.task1_json import TASK1_DATASET
from src.tasks.task2_dsl import TASK2_DATASET
from src.tasks.task3_z3 import TASK3_DATASET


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