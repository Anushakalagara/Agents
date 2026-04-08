import os
from pathlib import Path

from dotenv import load_dotenv
from langchain_community.document_loaders import DirectoryLoader, TextLoader
from langchain_community.vectorstores import FAISS
from langchain_text_splitters import RecursiveCharacterTextSplitter
from local_embeddings import LocalHashEmbeddings

BASE_DIR = Path(__file__).resolve().parent
DATA_PATH = BASE_DIR / "data"
VECTORSTORE_PATH = BASE_DIR / "vectorstore" / "faiss_index"

ENV_PATH = BASE_DIR / ".env"
load_dotenv(dotenv_path=ENV_PATH, override=True)
EMBEDDING_MODEL_NAME = os.getenv("EMBEDDING_MODEL_NAME", "local-hash-embeddings")

def load_documents():
    if not DATA_PATH.exists():
        raise FileNotFoundError(f"Data folder not found: {DATA_PATH}")

    loader = DirectoryLoader(
        str(DATA_PATH),
        glob="**/*.md",
        loader_cls=TextLoader,
        loader_kwargs={"encoding": "utf-8"},
    )
    documents = loader.load()
    documents = [doc for doc in documents if doc.page_content.strip()]

    if not documents:
        raise ValueError(
            f"No non-empty markdown documents were found in {DATA_PATH}. "
            "Add content to at least one .md file before running ingestion."
        )

    return documents

def split_documents(documents):
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=500,
        chunk_overlap=100,
    )
    chunks = splitter.split_documents(documents)
    chunks = [chunk for chunk in chunks if chunk.page_content.strip()]
    return chunks

def build_vectorstore(chunks):
    if not chunks:
        raise ValueError("No chunks were created. Check your markdown files and data path.")

    VECTORSTORE_PATH.parent.mkdir(parents=True, exist_ok=True)

    embeddings = LocalHashEmbeddings()
    vectorstore = FAISS.from_documents(chunks, embeddings)
    vectorstore.save_local(str(VECTORSTORE_PATH))
    print(f"Vector store saved at: {VECTORSTORE_PATH}")

if __name__ == "__main__":
    try:
        print(f"Reading docs from: {DATA_PATH}")

        documents = load_documents()
        print(f"Loaded {len(documents)} non-empty documents")

        for i, doc in enumerate(documents, start=1):
            print(f"Doc {i}: {doc.metadata.get('source')} | length={len(doc.page_content)}")

        chunks = split_documents(documents)
        print(f"Created {len(chunks)} chunks")

        for i, chunk in enumerate(chunks[:5], start=1):
            print(f"Chunk {i}: length={len(chunk.page_content)}")

        build_vectorstore(chunks)
    except Exception as exc:
        print(f"Ingestion failed: {exc}")
