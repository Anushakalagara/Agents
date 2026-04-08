import json
from pathlib import Path
from traced_agent import ask_agent

BASE_DIR = Path(__file__).resolve().parent
DATASET_PATH = BASE_DIR / "eval_dataset.json"


def extract_text_from_result(result) -> str:
    """
    Convert the returned agent structure into plain text for evaluation.
    """
    if isinstance(result, dict):
        return json.dumps(result, ensure_ascii=False)
    return str(result)


def keyword_score(output_text: str, expected_keywords: list) -> float:
    """
    Calculate a simple keyword hit score.
    """
    output_lower = output_text.lower()
    hits = sum(1 for kw in expected_keywords if kw.lower() in output_lower)
    return round(hits / len(expected_keywords), 2) if expected_keywords else 0.0


def detect_success(output_text: str) -> bool:
    """
    Simple success heuristic:
    - output should contain either 'answer'
    - and should not contain an obvious runtime error
    """
    lower = output_text.lower()
    if "error" in lower and "knowledge search error" in lower:
        return False
    return '"answer"' in lower or "'answer'" in lower or "answer" in lower


def run_evaluation():
    with open(DATASET_PATH, "r", encoding="utf-8") as f:
        dataset = json.load(f)

    results = []

    for i, item in enumerate(dataset, start=1):
        query = item["query"]
        expected_keywords = item["expected_keywords"]

        result, latency = ask_agent(query)
        output_text = extract_text_from_result(result)

        score = keyword_score(output_text, expected_keywords)
        success = detect_success(output_text)

        row = {
            "case_id": i,
            "query": query,
            "latency_sec": latency,
            "success": success,
            "keyword_score": score,
            "output": output_text
        }
        results.append(row)

    return results


def print_summary(results):
    total = len(results)
    passed = sum(1 for r in results if r["success"])
    avg_latency = round(sum(r["latency_sec"] for r in results) / total, 3)
    avg_score = round(sum(r["keyword_score"] for r in results) / total, 3)

    print("\n========== EVALUATION SUMMARY ==========")
    print(f"Total cases       : {total}")
    print(f"Passed            : {passed}")
    print(f"Failed            : {total - passed}")
    print(f"Pass rate         : {round((passed / total) * 100, 2)}%")
    print(f"Average latency   : {avg_latency} sec")
    print(f"Average kw score  : {avg_score}")

    print("\n========== PER-CASE RESULTS ==========")
    for r in results:
        print("-" * 80)
        print(f"Case ID      : {r['case_id']}")
        print(f"Query        : {r['query']}")
        print(f"Latency      : {r['latency_sec']} sec")
        print(f"Success      : {r['success']}")
        print(f"Keyword Score: {r['keyword_score']}")
        print(f"Output       : {r['output'][:500]}")


if __name__ == "__main__":
    results = run_evaluation()
    print_summary(results)