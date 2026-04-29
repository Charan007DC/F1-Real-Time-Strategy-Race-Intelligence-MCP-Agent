"""
RAG ingestion pipeline.

Ingests FIA Sporting Regulations, Technical Regulations, and historical
strategy documents from PDF files into the vector store.

Usage:
    python -m rag.ingestion --docs-dir /data/regulations
"""
from __future__ import annotations

import argparse
import asyncio
import logging
import os
from pathlib import Path

from rag.chunking import chunk_pdf_pages, DocumentChunk
from rag.vector_store import get_vector_store

logger = logging.getLogger(__name__)

SUPPORTED_EXTENSIONS = {".pdf", ".txt", ".md"}


def extract_pdf_pages(path: Path) -> list[tuple[int, str]]:
    """Extract (page_number, text) from a PDF file using pypdf."""
    from pypdf import PdfReader

    reader = PdfReader(str(path))
    pages = []
    for i, page in enumerate(reader.pages):
        text = page.extract_text() or ""
        if text.strip():
            pages.append((i + 1, text))
    logger.info("Extracted %d pages from %s", len(pages), path.name)
    return pages


def extract_text_file(path: Path) -> list[tuple[int, str]]:
    """Read a plain text or markdown file as a single 'page'."""
    text = path.read_text(encoding="utf-8", errors="ignore")
    return [(1, text)]


async def ingest_file(path: Path, store) -> int:
    """Ingest a single file into the vector store. Returns chunk count."""
    ext = path.suffix.lower()
    if ext == ".pdf":
        pages = extract_pdf_pages(path)
    elif ext in {".txt", ".md"}:
        pages = extract_text_file(path)
    else:
        logger.warning("Skipping unsupported file: %s", path)
        return 0

    chunks: list[DocumentChunk] = chunk_pdf_pages(pages, source=path.name)
    if not chunks:
        logger.warning("No chunks produced from %s", path)
        return 0

    await store.upsert(chunks)
    logger.info("Ingested %d chunks from %s", len(chunks), path.name)
    return len(chunks)


async def ingest_directory(docs_dir: str) -> dict[str, int]:
    """Ingest all supported documents from a directory."""
    store = get_vector_store()
    docs_path = Path(docs_dir)
    if not docs_path.exists():
        raise FileNotFoundError(f"Documents directory not found: {docs_dir}")

    results: dict[str, int] = {}
    files = [f for f in docs_path.rglob("*") if f.suffix.lower() in SUPPORTED_EXTENSIONS]

    if not files:
        logger.warning("No supported documents found in %s", docs_dir)
        return results

    for file_path in files:
        try:
            count = await ingest_file(file_path, store)
            results[file_path.name] = count
        except Exception as exc:
            logger.exception("Failed to ingest %s: %s", file_path, exc)
            results[file_path.name] = 0

    total = sum(results.values())
    logger.info("Ingestion complete: %d files, %d total chunks", len(results), total)
    return results


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    from mcp_server.config import settings as _settings

    parser = argparse.ArgumentParser(description="Ingest FIA documents into vector store")
    parser.add_argument(
        "--docs-dir",
        default=_settings.regulations_dir,
        help="Path to local regulations directory (default: ./data/regulations)",
    )
    args = parser.parse_args()
    asyncio.run(ingest_directory(args.docs_dir))
