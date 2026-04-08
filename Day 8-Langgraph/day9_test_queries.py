from pprint import pprint
from day9_research_assistant_graph import build_graph, load_state_from_json

TEST_QUERIES = [
    "latest authentication outage patterns",
    "internal billing refund policy",
    "compare our internal login troubleshooting guidance with recent authentication outage patterns",
    "recent API latency causes and our internal platform guidance",
    "company invoice policy",
    "research best practices for retrieval quality",
    "internal export failure troubleshooting",
    "combine company billing rules with recent payment failure guidance",
    "what does our platform support",
    "recent SSO login failure patterns and company login runbook",
    "today's industry notes on payment incident patterns",
    "internal platform feature overview",
    "compare invoice FAQ with recent payment support incidents",
    "latest note on API latency",
    "internal login policy and recent auth issues"
]
if __name__ == "__main__":
    app = build_graph()                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  
    for i, query in enumerate(TEST_QUERIES, start=1):
        print(f"\n{'=' * 100}")
        print(f"TEST {i}: {query}")
        result = app.invoke({"original_query": query})
        pprint(result)

    print("\n=== LAST SAVED STATE ===")
    pprint(load_state_from_json())