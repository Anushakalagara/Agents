from pathlib import Path
import sys

if __package__ is None or __package__ == "":
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.evaluator import evaluate_dataset


def generate_html_report(output_file="evaluation_report.html"):
    results = evaluate_dataset()

    total = len(results)
    passed = sum(1 for r in results if r["status"] == "pass")
    failed = sum(1 for r in results if r["status"] == "fail")
    blocked = sum(1 for r in results if r["status"] == "blocked")
    errors = sum(1 for r in results if r["status"] == "error")

    html = f"""
    <html>
    <head>
        <title>POC 2 Evaluation Report</title>
        <style>
            body {{ font-family: Arial; padding: 20px; }}
            table {{ border-collapse: collapse; width: 100%; }}
            th, td {{ border: 1px solid #ccc; padding: 8px; text-align: left; }}
            th {{ background-color: #f2f2f2; }}
        </style>
    </head>
    <body>
        <h1>POC 2 Evaluation Report</h1>
        <p>Total: {total}</p>
        <p>Passed: {passed}</p>
        <p>Failed: {failed}</p>
        <p>Blocked: {blocked}</p>
        <p>Errors: {errors}</p>

        <table>
            <tr>
                <th>Query</th>
                <th>Status</th>
                <th>Latency</th>
                <th>Keyword Score</th>
                <th>Source Score</th>
                <th>Output Valid</th>
                <th>Notes</th>
            </tr>
    """

    for r in results:
        html += f"""
            <tr>
                <td>{r['query']}</td>
                <td>{r['status']}</td>
                <td>{r['latency']}</td>
                <td>{r['keyword_score']}</td>
                <td>{r['source_score']}</td>
                <td>{r['output_valid']}</td>
                <td>{r['notes']}</td>
            </tr>
        """

    html += """
        </table>
    </body>
    </html>
    """

    with open(output_file, "w", encoding="utf-8") as f:
        f.write(html)

    print(f"HTML report generated: {output_file}")


if __name__ == "__main__":
    generate_html_report()
