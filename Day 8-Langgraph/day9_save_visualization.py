from day9_research_assistant_graph import build_graph

if __name__ == "__main__":
    app = build_graph()
    mermaid = app.get_graph().draw_mermaid()

    with open("day9_research_graph_mermaid.md", "w", encoding="utf-8") as f:
        f.write("```mermaid\n")
        f.write(mermaid)
        f.write("\n```")

    print("Saved Day 9 Mermaid graph.")