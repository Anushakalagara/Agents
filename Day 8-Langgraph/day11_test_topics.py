from pprint import pprint

from day11_multi_agent_pipeline import build_graph, load_state_from_json


TEST_TOPICS = [
    "AI content creation workflows for internal platforms",
    "SSO login troubleshooting and authentication reliability",
    "billing refund handling in SaaS platforms",
    "data export troubleshooting for analytics products",
    "team collaboration features in modern workflow platforms"
]


if __name__ == "__main__":
    app = build_graph()

    for i, topic in enumerate(TEST_TOPICS, start=1):
        print(f"\n{'=' * 100}")
        print(f"TEST {i}: {topic}")
        result = app.invoke({"topic": topic})

        print("\n--- FINAL ARTICLE ---\n")
        print(result.get("final_article", ""))

        print("\n--- LATENCY ---")
        print(result.get("latency_seconds"))

        print("\n--- HANDOFF LOG ---")
        pprint(result.get("handoff_log"))

        print("\n--- VALIDATION FLAGS ---")
        print({
            "planner_valid": result.get("planner_valid"),
            "researcher_valid": result.get("researcher_valid"),
            "writer_valid": result.get("writer_valid"),
        })

    print("\n=== LAST SAVED STATE FROM JSON ===")
    pprint(load_state_from_json())