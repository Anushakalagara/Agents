def web_search_tool(query: str):
    """
    Mock web search tool.
    Replace later with Tavily, SerpAPI, DuckDuckGo, etc.
    """
    return [
        {
            "title": "Sample Web Result 1",
            "source": "https://example.com/article1",
            "content": f"Relevant web content for query: {query}"
        },
        {
            "title": "Sample Web Result 2",
            "source": "https://example.com/article2",
            "content": f"Additional information related to: {query}"
        }
    ]
