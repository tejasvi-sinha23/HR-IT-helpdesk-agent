"""Ingest Markdown policies into pgvector and retrieve cited passages.

Run from the project root with ``python -m app.ingest``. Requires DATABASE_URL,
GEMINI_API_KEY, psycopg[binary], pgvector, and langchain-google-genai to be configured.
"""

import hashlib
import os
import re
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
import psycopg
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from pgvector.psycopg import register_vector

from app.config import GEMINI_API_KEY

load_dotenv()

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DOCS_DIR = Path(os.getenv("POLICY_DOCS_DIR", PROJECT_ROOT / "docs"))
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://helpdesk:helpdesk@localhost:5433/helpdesk")
EMBEDDING_MODEL = "models/gemini-embedding-001"
CHUNK_SIZE = 500
CHUNK_OVERLAP = 80
EMBEDDING_DIMENSIONS = 768


def _split_long_text(text: str, chunk_size: int, overlap: int) -> list[str]:
    """Split a section near word boundaries while retaining a small overlap."""
    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        return []
    chunks: list[str] = []
    start = 0
    while start < len(text):
        end = min(start + chunk_size, len(text))
        if end < len(text):
            boundary = text.rfind(" ", start + chunk_size // 2, end)
            if boundary > start:
                end = boundary
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end >= len(text):
            break
        start = max(start + 1, end - overlap)
    return chunks


def chunk_markdown(markdown: str, source: str, chunk_size: int = CHUNK_SIZE,
                   overlap: int = CHUNK_OVERLAP) -> list[dict[str, str]]:
    """Split markdown at headings, then size-limit each section with overlap."""
    chunks: list[dict[str, str]] = []
    section = "Document"
    body: list[str] = []

    def flush() -> None:
        content = "\n".join(body).strip()
        for part in _split_long_text(content, chunk_size, overlap):
            chunks.append({"text": part, "source": source, "section": section})

    for line in markdown.splitlines():
        heading = re.match(r"^#{1,6}\s+(.+?)\s*#*\s*$", line)
        if heading:
            flush()
            section = heading.group(1).strip()
            body = []
        else:
            body.append(line)
    flush()
    return chunks


def load_chunks(docs_dir: str | Path = DOCS_DIR, chunk_size: int = CHUNK_SIZE,
                overlap: int = CHUNK_OVERLAP) -> list[dict[str, str]]:
    """Load and chunk every Markdown file in a docs directory."""
    root = Path(docs_dir)
    chunks: list[dict[str, str]] = []
    for path in sorted(root.glob("*.md")):
        chunks.extend(chunk_markdown(path.read_text(encoding="utf-8"), path.name, chunk_size, overlap))
    return chunks


def _client() -> GoogleGenerativeAIEmbeddings:
    if not GEMINI_API_KEY:
        raise RuntimeError("GEMINI_API_KEY is required for policy embeddings")
    return GoogleGenerativeAIEmbeddings(model=EMBEDDING_MODEL, google_api_key=GEMINI_API_KEY)


def _embed(client: GoogleGenerativeAIEmbeddings, texts: list[str]) -> list[list[float]]:
    return client.embed_documents(texts, output_dimensionality=EMBEDDING_DIMENSIONS)


def _ensure_table(conn: psycopg.Connection) -> None:
    with conn.cursor() as cur:
        cur.execute("CREATE EXTENSION IF NOT EXISTS vector")
        cur.execute(f"""CREATE TABLE IF NOT EXISTS policy_chunks (
            chunk_id TEXT PRIMARY KEY,
            content TEXT NOT NULL,
            source TEXT NOT NULL,
            section TEXT NOT NULL,
            embedding vector({EMBEDDING_DIMENSIONS}) NOT NULL,
            updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
        )""")
        cur.execute("CREATE INDEX IF NOT EXISTS policy_chunks_embedding_idx ON policy_chunks USING hnsw (embedding vector_cosine_ops)")


def ingest_policies(docs_dir: str | Path = DOCS_DIR, batch_size: int = 64) -> int:
    """Embed policy chunks and idempotently upsert them into pgvector."""
    chunks = load_chunks(docs_dir)
    if not chunks:
        return 0
    client = _client()
    with psycopg.connect(DATABASE_URL) as conn:
        register_vector(conn)
        _ensure_table(conn)
        with conn.cursor() as cur:
            for offset in range(0, len(chunks), batch_size):
                batch = chunks[offset:offset + batch_size]
                embeddings = _embed(client, [item["text"] for item in batch])
                for item, embedding in zip(batch, embeddings):
                    identity = f"{item['source']}\0{item['section']}\0{item['text']}".encode("utf-8")
                    chunk_id = hashlib.sha256(identity).hexdigest()
                    cur.execute(
                        """INSERT INTO policy_chunks (chunk_id, content, source, section, embedding)
                           VALUES (%s, %s, %s, %s, %s::vector)
                           ON CONFLICT (chunk_id) DO UPDATE SET content = EXCLUDED.content,
                             source = EXCLUDED.source, section = EXCLUDED.section,
                             embedding = EXCLUDED.embedding, updated_at = now()""",
                        (chunk_id, item["text"], item["source"], item["section"], embedding),
                    )
    return len(chunks)


def retrieve_policy(query: str, k: int = 3) -> dict[str, Any]:
    """Return the most relevant policy chunks and source/section citations."""
    if not query.strip():
        return {"chunks": [], "citations": []}
    if k < 1:
        return {"chunks": [], "citations": []}
    client = _client()
    query_embedding = client.embed_query(query, output_dimensionality=EMBEDDING_DIMENSIONS)
    with psycopg.connect(DATABASE_URL) as conn:
        register_vector(conn)
        _ensure_table(conn)
        with conn.cursor() as cur:
            cur.execute(
                """SELECT content, source, section, 1 - (embedding <=> %s::vector) AS score
                   FROM policy_chunks ORDER BY embedding <=> %s::vector LIMIT %s""",
                (query_embedding, query_embedding, k),
            )
            rows = cur.fetchall()
    results = [
        {"text": row[0], "source": row[1], "section": row[2], "score": float(row[3])}
        for row in rows
    ]
    citations = [{"source": item["source"], "section": item["section"]} for item in results]
    return {"chunks": results, "citations": citations}


if __name__ == "__main__":
    count = ingest_policies()
    print(f"Upserted {count} policy chunks from {DOCS_DIR}")