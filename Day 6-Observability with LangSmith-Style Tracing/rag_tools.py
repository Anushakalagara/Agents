from pathlib import Path
from dotenv import load_dotenv
from langchain_core.tools import tool
from langchain_openai import OpenAIEmbeddings
from langchain_community.vectorstores import FAISS

BASE_DIR = Path(__file__).resolve().parent
VECTORSTORE_DIR = BASE_DIR / "vectorstore" / "faiss_index"

load_dotenv(BASE_DIR / ".env")


@tool
def knowledge_search(query: str) -> str:
    """
    Search the internal knowledge base and return the top matching chunks
    with source file names.
    """
    try:
        embeddings = OpenAIEmbeddings(model="text-embedding-3-small")

        vectorstore = FAISS.load_local(
            str(VECTORSTORE_DIR),
            embeddings,
            allow_dangerous_deserialization=True,
        )

        docs = vectorstore.similarity_search(query, k=3)

        if not docs:
            return "No relevant documents found."

        results = []
        for i, doc in enumerate(docs, start=1):
            source = Path(doc.metadata.get("source", "unknown_source")).name
            content = doc.page_content.strip()
            results.append(f"[Source {i}: {source}]\n{content}")

        return "\n\n".join(results)

    except Exception as e:
        return f"Knowledge search error: {e}"