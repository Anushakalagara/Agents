import json
import time
from pathlib import Path
from src.agent import run_agent

BASE_DIR = Path(__file__).resolve().parent.parent
DATASET_PATH = BASE_DIR / "eval_dataset.json"


def output_to_text(result) -> str:
    if isinstance(result, dict):
        return json.dumps(result, ensure_ascii=False)
    return str(result)


def keyword_score(output_text: str, expected_keywords: list) -> float:
    lower = output_text.lower()
    hits = sum(1 for kw in expected_keywords if kw.lower() in lower)
    return round(hits / len(expected_keywords), 2) if expected_keywords else 0.0


def run_eval():
    with open(DATASET_PATH, "r", encoding="utf-8") as f:
        dataset = json.load(f)

    rows = []

    for i, item in enumerate(dataset, start=1):
        query = item["query"]
        expected_keywords = item["expected_keywords"]

        start = time.time()
        result = run_agent(query)
        end = time.time()

        output_text = output_to_text(result)
        rows.append({
            "case_id": i,
            "query": query,
            "latency_sec": round(end - start, 3),
            "keyword_score": keyword_score(output_text, expected_keywords),
            "output": output_text
        })

    return rows


def print_eval_summary(rows):
    total = len(rows)
    avg_latency = round(sum(r["latency_sec"] for r in rows) / total, 3)
    avg_score = round(sum(r["keyword_score"] for r in rows) / total, 3)
    pass_rate = round(sum(1 for r in rows if r["keyword_score"] >= 0.5) / total * 100, 2)

    print("\n========= POC 1 EVALUATION SUMMARY =========")
    print(f"Total cases      : {total}")
    print(f"Average latency  : {avg_latency} sec")
    print(f"Average kw score : {avg_score}")
    print(f"Pass rate        : {pass_rate}%")

    print("\n========= CASE DETAILS =========")
    for row in rows:
        print("-" * 80)
        print(f"Case ID       : {row['case_id']}")
        print(f"Query         : {row['query']}")
        print(f"Latency       : {row['latency_sec']} sec")
        print(f"Keyword Score : {row['keyword_score']}")
        print(f"Output        : {row['output'][:500]}")