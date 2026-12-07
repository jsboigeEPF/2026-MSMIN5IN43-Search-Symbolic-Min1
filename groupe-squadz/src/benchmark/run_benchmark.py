import json
import os
from pathlib import Path
from typing import Any, Dict, List

import pandas as pd
from dotenv import load_dotenv

load_dotenv(override=True)

from src.decoders.llm_client import LLMClient
from src.decoders.pipeline import run_level
from src.tasks.task1_json import TASK1_DATASET
from src.tasks.task2_dsl import TASK2_DATASET
from src.tasks.task3_z3 import TASK3_DATASET


def run_all(backend: str | None = None, limit_per_task: int | None = None) -> List[Dict[str, Any]]:
    load_dotenv()
    client = LLMClient(backend=backend)
    records: List[Dict[str, Any]] = []

    t1_items = TASK1_DATASET[:limit_per_task] if limit_per_task else TASK1_DATASET
    t2_items = TASK2_DATASET[:limit_per_task] if limit_per_task else TASK2_DATASET
    t3_items = TASK3_DATASET[:limit_per_task] if limit_per_task else TASK3_DATASET

    jobs = [
        ("task1_json", t1_items),
        ("task2_dsl", t2_items),
        ("task3_z3", t3_items),
    ]

    for task_type, items in jobs:
        for item in items:
            for level in [0, 1, 2, 3]:
                print(f"[{client.backend} | {client.model}] {task_type} ({item['id']}) - niveau {level}...")
                res = run_level(client=client, task_type=task_type, item=item, level=level)
                res["backend"] = client.backend
                res["model"] = client.model
                records.append(res)

    return records

def main() -> None:
    load_dotenv(override=True)
    out_dir = Path("results")
    out_dir.mkdir(exist_ok=True)

    backend = os.getenv("LLM_BACKEND", "openrouter").strip().lower()
    records = run_all(backend=backend)

    raw_path = out_dir / f"benchmark_{backend}.json"
    with raw_path.open("w", encoding="utf-8") as f:
        json.dump(records, f, ensure_ascii=False, indent=2)

    df = pd.DataFrame(records)
    summary = (
        df.groupby(["task_type", "level"], as_index=False)
        .agg(
            n=("item_id", "count"),
            syntax_valid_rate=("syntax_valid", "mean"),
            constraint_valid_rate=("constraint_valid", "mean"),
            avg_semantic_score=("semantic_score", "mean"),
            avg_tokens=("total_tokens", "mean"),
            avg_latency_ms=("latency_ms", "mean"),
        )
    )
    summary_path = out_dir / f"summary_{backend}.csv"
    summary.to_csv(summary_path, index=False)

    print("=== RÉSUMÉ PAR TÂCHE ET NIVEAU ===")
    print(summary.to_string(index=False))
    print(f"\nFichiers enregistrés : {raw_path} et {summary_path}")


if __name__ == "__main__":
    main()