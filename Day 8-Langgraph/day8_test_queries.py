from pprint import pprint
from day8_customer_support_graph import build_graph

TEST_QUERIES = [
    "I need a refund because I was charged twice.",
    "My invoice amount looks wrong this month.",
    "Please cancel my subscription immediately.",
    "My payment failed but money was deducted.",
    "I cannot log in after resetting my password.",
    "SSO sign-in is broken for my team.",
    "The dashboard is slow and timing out.",
    "The export keeps failing with an error.",
    "What does your product do?",
    "How do I invite my teammates?"
]

if __name__ == "__main__":
    app = build_graph()

    for i, query in enumerate(TEST_QUERIES, start=1):
        print(f"\n{'=' * 90}")
        print(f"TEST {i}: {query}")
        result = app.invoke({"user_query": query})
        pprint(result)