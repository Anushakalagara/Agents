from pathlib import Path

from dotenv import load_dotenv
from langchain_community.document_loaders import DirectoryLoader, TextLoader
from langchain_community.vectorstores import FAISS
from langchain_text_splitters import RecursiveCharacterTextSplitter

from local_embeddings import LocalHashEmbeddings

# --------------------------------------------------
# PATH SETUP
# --------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
VECTORSTORE_DIR = BASE_DIR / "vectorstore" / "faiss_index"

# --------------------------------------------------
# LOAD ENVIRONMENT VARIABLES
# --------------------------------------------------
ENV_PATH = BASE_DIR / ".env"
load_dotenv(dotenv_path=ENV_PATH, override=True)


def load_documents():
    """
    Load all markdown documents from the data folder.
    Each file becomes a LangChain Document object with metadata.
    """
    if not DATA_DIR.exists():
        raise FileNotFoundError(f"Data directory not found: {DATA_DIR}")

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
            "Add content to at least one .md file before running ingestion."
        )

    return documents


def split_documents(documents):
    """
    Split documents into smaller overlapping chunks for better retrieval.
    """
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=500,
        chunk_overlap=100,
    )
    chunks = splitter.split_documents(documents)
    chunks = [chunk for chunk in chunks if chunk.page_content.strip()]
    return chunks


def build_vectorstore(chunks):
    """
    Embed chunks and store them locally in FAISS.
    """
    if not chunks:
        raise ValueError("No chunks found to index.")

    VECTORSTORE_DIR.parent.mkdir(parents=True, exist_ok=True)

    embeddings = LocalHashEmbeddings()
    vectorstore = FAISS.from_documents(chunks, embeddings)
    vectorstore.save_local(str(VECTORSTORE_DIR))

    print(f"Vector store saved at: {VECTORSTORE_DIR}")


if __name__ == "__main__":
    try:
        print(f"Reading docs from: {DATA_DIR}")

        documents = load_documents()
        print(f"Loaded {len(documents)} documents")

        for i, doc in enumerate(documents, start=1):
            print(f"Document {i}: {doc.metadata.get('source')} | chars={len(doc.page_content)}")

        chunks = split_documents(documents)
        print(f"Created {len(chunks)} chunks")

        for i, chunk in enumerate(chunks[:5], start=1):
            print(f"Chunk {i}: chars={len(chunk.page_content)}")

        build_vectorstore(chunks)
    except Exception as exc:
        print(f"Ingestion failed: {exc}")
