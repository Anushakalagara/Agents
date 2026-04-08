from day8_customer_support_graph import build_graph
from day8_quickstart_graph import build_quickstart_graph

if __name__ == "__main__":
    quickstart_app = build_quickstart_graph()
    support_app = build_graph()

    quickstart_mermaid = quickstart_app.get_graph().draw_mermaid()
    support_mermaid = support_app.get_graph().draw_mermaid()

    with open("day8_quickstart_graph_mermaid.md", "w", encoding="utf-8") as f:
        f.write("```mermaid\n")
        f.write(quickstart_mermaid)
        f.write("\n```")

    with open("day8_support_graph_mermaid.md", "w", encoding="utf-8") as f:
        f.write("```mermaid\n")
        f.write(support_mermaid)
        f.write("\n```")

    print("Saved Mermaid graph files for Day 8.")