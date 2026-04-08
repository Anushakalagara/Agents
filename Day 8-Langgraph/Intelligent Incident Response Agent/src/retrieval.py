from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

try:
    from src.models import RetrievedReference
except ModuleNotFoundError:
    from models import RetrievedReference


WORD_RE = re.compile(r"[a-zA-Z0-9_./:-]+")


@dataclass
class KnowledgeChunk:
    title: str
    source: str
    section: str
    content: str
    score: float = 0.0


def source_priority(source: str) -> float:
    source_lower = source.lower()
    if "/runbooks/" in source_lower:
        return 8.0
    if "/policies/" in source_lower:
        return 5.0
    if "/support_notes/" in source_lower:
        return 2.5
    if "/incidents/" in source_lower:
        return -1.5
    return 0.0


def chunk_text(text: str, size: int = 900) -> list[str]:
    text = text.strip()
    if not text:
        return []
    return [text[i : i + size].strip() for i in range(0, len(text), size) if text[i : i + size].strip()]


def normalize(text: str) -> list[str]:
    return [token.lower() for token in WORD_RE.findall(text)]


def load_knowledge(data_dir: Path) -> list[KnowledgeChunk]:
    chunks: list[KnowledgeChunk] = []
    for path in sorted(data_dir.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in {".md", ".txt", ".log"}:
            continue
        title = path.stem.replace("_", " ").replace("-", " ").title()
        for idx, piece in enumerate(chunk_text(path.read_text(encoding="utf-8")), start=1):
            chunks.append(
                KnowledgeChunk(
                    title=title,
                    source=path.relative_to(data_dir.parent).as_posix(),
                    section=f"chunk-{idx}",
                    content=piece,
                )
            )
    return chunks


def score_chunk(query_terms: set[str], query_text: str, chunk: KnowledgeChunk) -> float:
    chunk_terms = set(normalize(chunk.content))
    overlap = len(query_terms & chunk_terms) * 3.0
    text = query_text.lower()
    content = chunk.content.lower()
    bonuses = {
        "timeout": ["latency", "timeout", "504"],
        "etl": ["etl", "pipeline", "warehouse", "schema", "airflow"],
        "login": ["login", "sso", "auth", "token", "certificate"],
        "payment": ["payment", "billing", "checkout"],
    }
    bonus = 0.0
    for trigger, related in bonuses.items():
        if trigger in text:
            bonus += sum(1.2 for token in related if token in content)
    return overlap + bonus + source_priority(chunk.source)


def retrieve_references(query: str, notes: str, data_dir: Path, top_k: int = 5) -> list[RetrievedReference]:
    query_text = f"{query}\n{notes}".strip()
    query_terms = set(normalize(query_text))
    chunks = load_knowledge(data_dir)

    scored: list[KnowledgeChunk] = []
    for chunk in chunks:
        score = score_chunk(query_terms, query_text, chunk)
        if score > 0:
            scored.append(
                KnowledgeChunk(
                    title=chunk.title,
                    source=chunk.source,
                    section=chunk.section,
                    content=chunk.content,
                    score=score,
                )
            )

    top_chunks = sorted(scored, key=lambda item: item.score, reverse=True)[:top_k]
    return [
        RetrievedReference(
            title=chunk.title,
            source=chunk.source,
            section=chunk.section,
            rationale=(
                f"Relevant operational match from {chunk.source.split('/')[1]} guidance. "
                f"Score={chunk.score:.1f}"
            ),
            excerpt=chunk.content[:280].replace("\n", " ").strip(),
        )
        for chunk in top_chunks
    ]
