from langchain_core.embeddings import Embeddings
from sklearn.feature_extraction.text import HashingVectorizer


class LocalHashEmbeddings(Embeddings):
    """A simple offline embedding model for local workshop demos."""

    def __init__(self, n_features: int = 256):
        self.vectorizer = HashingVectorizer(
            n_features=n_features,
            alternate_sign=False,
            norm="l2",
        )

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        matrix = self.vectorizer.transform(texts)
        return matrix.toarray().tolist()

    def embed_query(self, text: str) -> list[float]:
        matrix = self.vectorizer.transform([text])
        return matrix.toarray()[0].tolist()
