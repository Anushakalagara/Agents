import json
import time
from pathlib import Path
import sys
if __package__ is None or __package__ == "":
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.main import run_query
from src.guardrails import validate_input, validate_output, fallback_response
def keyword_score(output: str, expected_keywords):
    output_lower = output.lower()
    found = 0
    for kw in expected_keywords:
        if kw.lower() in output_lower:
            found += 1
    if not expected_keywords:
        return 0.0
    return found / len(expected_keywords)
def source_score(bibliography, expected_sources):
    found = 0
    joined_bib = " ".join(bibliography).lower()
    for src in expected_sources:
        if src.lower() in joined_bib:
            found += 1
    if not expected_sources:
        return 0.0
    return found / len(expected_sources)
def evaluate_dataset(dataset_path="eval_dataset.json"):
    with open(dataset_path, "r", encoding="utf-8") as f:
        dataset = json.load(f)
    results = []
    for item in dataset:
        query = item["query"]
        expected_keywords = item["expected_keywords"]
        expected_sources = item["expected_sources"]
        input_ok, input_msg = validate_input(query)
        if not input_ok:
            results.append({
                "query": query,
                "status": "blocked",
                "latency": 0,
                "keyword_score": 0,
                "source_score": 0,
                "output_valid": False,
                "notes": input_msg
            })
            continue

        start_time = time.time()

        try:
            output = run_query(query)
            latency = time.time() - start_time

            final_answer = output["final_answer"]
            bibliography = output["bibliography"]

            out_ok, out_msg = validate_output(final_answer)
            if not out_ok:
                final_answer = fallback_response()

            k_score = keyword_score(final_answer, expected_keywords)
            s_score = source_score(bibliography, expected_sources)

            status = "pass" if (k_score >= 0.5 and s_score >= 0.5 and out_ok) else "fail"

            results.append({
                "query": query,
                "status": status,
                "latency": round(latency, 4),
                "keyword_score": round(k_score, 2),
                "source_score": round(s_score, 2),
                "output_valid": out_ok,
                "notes": out_msg
            })

        except Exception as e:
            results.append({
                "query": query,
                "status": "error",
                "latency": 0,
                "keyword_score": 0,
                "source_score": 0,
                "output_valid": False,
                "notes": str(e)
            })

    return results


if __name__ == "__main__":
    print(json.dumps(evaluate_dataset(), indent=2))
