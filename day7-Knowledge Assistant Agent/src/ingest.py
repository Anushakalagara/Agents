from pathlib import Path

from dotenv import load_dotenv
from langchain_community.document_loaders import DirectoryLoader, TextLoader
from langchain_community.vectorstores import FAISS
from langchain_text_splitters import RecursiveCharacterTextSplitter

try:
    from src.local_embeddings import LocalHashEmbeddings
except ModuleNotFoundError:
    from local_embeddings import LocalHashEmbeddings

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
VECTORSTORE_DIR = BASE_DIR / "vectorstore" / "faiss_index"
ENV_PATH = BASE_DIR / ".env"
load_dotenv(dotenv_path=ENV_PATH, override=True)
def load_documents():
    if not DATA_DIR.exists():
        raise FileNotFoundError(f"Data folder not found: {DATA_DIR}")

    loader = DirectoryLoader(
        str(DATA_DIR),
        glob="**/*.md",
        loader_cls=TextLoader,
        loader_kwargs={"encoding": "utf-8"},
    )
    documents = loader.load()
    documents = [doc for doc in documents if doc.page_content.strip()]

    if not documents:
        raise ValueError(
            f"No non-empty markdown documents were found in {DATA_DIR}. "
            "Add content to at least one .md file before building the index."
        )

    return documents


def split_documents(documents):
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=500,
        chunk_overlap=100,
    )
    chunks = splitter.split_documents(documents)
    return [chunk for chunk in chunks if chunk.page_content.strip()]


def build_vectorstore():
    docs = load_documents()
    chunks = split_documents(docs)
    if not chunks:
        raise ValueError("No chunks found to index.")

    VECTORSTORE_DIR.parent.mkdir(parents=True, exist_ok=True)

    embeddings = LocalHashEmbeddings()
    vectorstore = FAISS.from_documents(chunks, embeddings)
    vectorstore.save_local(str(VECTORSTORE_DIR))

    return len(docs), len(chunks)


if __name__ == "__main__":
    try:
        doc_count, chunk_count = build_vectorstore()
        print(f"Built vector store from {doc_count} docs and {chunk_count} chunks.")
    except Exception as exc:
        print(f"Index build failed: {exc}")
