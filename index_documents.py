"""
index_documents.py

Extracts text from PDF/DOCX files, splits into chunks using one of three
strategies, generates embeddings via Google Gemini API, and stores everything
in a PostgreSQL database with pgvector.

Usage:
    python index_documents.py <file_path> --strategy <fixed|sentence|paragraph>
"""

import argparse
import os
import re
import sys
from datetime import datetime, timezone

# Ensure UTF-8 output on Windows (handles non-ASCII filenames)
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

from dotenv import load_dotenv

load_dotenv()

# ---------------------------------------------------------------------------
# Text extraction
# ---------------------------------------------------------------------------

def extract_text(file_path: str) -> str:
    """Extract clean text from a PDF or DOCX file."""
    ext = os.path.splitext(file_path)[1].lower()
    if ext == ".pdf":
        return _extract_pdf(file_path)
    elif ext == ".docx":
        return _extract_docx(file_path)
    else:
        print(f"Error: unsupported file type '{ext}'. Use .pdf or .docx")
        sys.exit(1)


def _extract_pdf(path: str) -> str:
    from pypdf import PdfReader
    reader = PdfReader(path)
    pages = [page.extract_text() or "" for page in reader.pages]
    return "\n".join(pages).strip()


def _extract_docx(path: str) -> str:
    from docx import Document
    doc = Document(path)
    parts = []
    for p in doc.paragraphs:
        if p.text.strip():
            parts.append(p.text)
    for table in doc.tables:
        for row in table.rows:
            cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
            if cells:
                parts.append(" | ".join(cells))
    return "\n".join(parts).strip()


# ---------------------------------------------------------------------------
# Chunking strategies
# ---------------------------------------------------------------------------

def chunk_fixed_size(text: str, size: int = 500, overlap: int = 100) -> list[str]:
    """Split text into fixed-size character chunks with overlap."""
    chunks = []
    start = 0
    while start < len(text):
        end = start + size
        chunks.append(text[start:end])
        start += size - overlap
    return chunks


def chunk_by_sentences(text: str) -> list[str]:
    """Split text into individual sentences."""
    sentences = re.split(r'(?<=[.!?])\s+', text)
    return [s.strip() for s in sentences if s.strip()]


def chunk_by_paragraphs(text: str) -> list[str]:
    """Split text by paragraph boundaries (double newlines or single newlines)."""
    # Try double newline first
    paragraphs = re.split(r'\n\s*\n', text)
    # If that produces only one chunk, fall back to single newlines
    if len(paragraphs) <= 1:
        paragraphs = text.split('\n')
    return [p.strip() for p in paragraphs if p.strip()]


STRATEGIES = {
    "fixed": chunk_fixed_size,
    "sentence": chunk_by_sentences,
    "paragraph": chunk_by_paragraphs,
}

# ---------------------------------------------------------------------------
# Embeddings (Google Gemini API)
# ---------------------------------------------------------------------------

def get_embeddings(chunks: list[str]) -> list[list[float]]:
    """Generate embeddings for a list of text chunks using Gemini API."""
    from google import genai
    from google.genai import types

    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        print("Error: GEMINI_API_KEY not set in .env file")
        sys.exit(1)

    client = genai.Client(api_key=api_key)

    result = client.models.embed_content(
        model="gemini-embedding-001",
        contents=chunks,
        config=types.EmbedContentConfig(
            task_type="RETRIEVAL_DOCUMENT",
            output_dimensionality=768,
        ),
    )

    return [e.values for e in result.embeddings]


# ---------------------------------------------------------------------------
# Database
# ---------------------------------------------------------------------------

def get_connection():
    """Create a PostgreSQL connection from POSTGRES_URL env var."""
    import psycopg

    db_url = os.getenv("POSTGRES_URL")
    if not db_url:
        print("Error: POSTGRES_URL not set in .env file")
        sys.exit(1)

    return psycopg.connect(db_url)


def init_db(conn) -> None:
    """Create the pgvector extension and documents table if they don't exist."""
    with conn.cursor() as cur:
        cur.execute("CREATE EXTENSION IF NOT EXISTS vector")
        cur.execute("""
            CREATE TABLE IF NOT EXISTS document_chunks (
                id            SERIAL PRIMARY KEY,
                chunk_text    TEXT NOT NULL,
                embedding     vector(768),
                filename      TEXT NOT NULL,
                split_strategy TEXT NOT NULL,
                created_at    TIMESTAMPTZ DEFAULT NOW()
            )
        """)
    conn.commit()


def store_chunks(
    conn,
    chunks: list[str],
    embeddings: list[list[float]],
    filename: str,
    strategy: str,
) -> None:
    """Insert chunks and their embeddings into the database."""
    from pgvector.psycopg import register_vector
    register_vector(conn)

    with conn.cursor() as cur:
        for chunk_text, embedding in zip(chunks, embeddings):
            cur.execute(
                """
                INSERT INTO document_chunks (chunk_text, embedding, filename, split_strategy)
                VALUES (%s, %s, %s, %s)
                """,
                (chunk_text, embedding, filename, strategy),
            )
    conn.commit()


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Index a document: extract text, chunk, embed, and store in PostgreSQL."
    )
    parser.add_argument("file", help="Path to a PDF or DOCX file")
    parser.add_argument(
        "--strategy",
        choices=["fixed", "sentence", "paragraph"],
        default="paragraph",
        help="Chunking strategy (default: paragraph)",
    )
    args = parser.parse_args()

    if not os.path.isfile(args.file):
        print(f"Error: file not found: {args.file}")
        sys.exit(1)

    filename = os.path.basename(args.file)

    # 1. Extract text
    print(f"Extracting text from {filename}...")
    text = extract_text(args.file)
    if not text:
        print("Error: no text extracted from the file")
        sys.exit(1)
    print(f"  Extracted {len(text)} characters")

    # 2. Chunk
    print(f"Chunking with strategy: {args.strategy}...")
    chunk_fn = STRATEGIES[args.strategy]
    chunks = chunk_fn(text)
    print(f"  Created {len(chunks)} chunks")

    # 3. Embed
    print("Generating embeddings via Gemini API...")
    embeddings = get_embeddings(chunks)
    print(f"  Generated {len(embeddings)} embeddings (dim={len(embeddings[0])})")

    # 4. Store
    print("Storing in PostgreSQL...")
    conn = get_connection()
    init_db(conn)
    store_chunks(conn, chunks, embeddings, filename, args.strategy)
    conn.close()
    print(f"Done! {len(chunks)} chunks stored for '{filename}'")


if __name__ == "__main__":
    main()
