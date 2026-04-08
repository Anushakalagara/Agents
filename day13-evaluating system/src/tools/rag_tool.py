def rag_search_tool(query: str):
    """
    Mock RAG retrieval tool.
    Replace later with vector DB retrieval.
    """
    return [
        {
            "title": "Internal Knowledge Doc",
            "source": "internal_doc_1",
            "content": f"Internal retrieved information for query: {query}"
        }
    ]
