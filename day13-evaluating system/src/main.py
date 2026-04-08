from pathlib import Path
import sys

if __package__ is None or __package__ == "":
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.tools.rag_tool import rag_search_tool
from src.tools.web_search import web_search_tool


def run_query(query: str) -> dict:
    web_results = web_search_tool(query)
    rag_results = rag_search_tool(query)

    all_results = web_results + rag_results
    bibliography = [item["source"] for item in all_results]

    snippets = " ".join(item["content"] for item in all_results)
    final_answer = (
        f"Query: {query}\n\n"
        f"Research summary: {snippets}\n\n"
        "This response combines web research and internal retrieval to produce a grounded answer."
    )

    return {
        "query": query,
        "final_answer": final_answer,
        "bibliography": bibliography,
    }


if __name__ == "__main__":
    sample = run_query("Compare LangChain and LangGraph")
    print(sample["final_answer"])
    print("\nBibliography:", sample["bibliography"])
