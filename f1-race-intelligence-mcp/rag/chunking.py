"""Document chunking strategies for FIA regulation PDFs."""
from __future__ import annotations

import re
import logging
from dataclasses import dataclass
from typing import Iterator

logger = logging.getLogger(__name__)

CHUNK_SIZE = 512       # tokens / chars
CHUNK_OVERLAP = 64


@dataclass
class DocumentChunk:
    text: str
    source: str
    page: int
    chunk_index: int
    metadata: dict


def chunk_text(
    text: str,
    source: str,
    page: int = 0,
    chunk_size: int = CHUNK_SIZE,
    overlap: int = CHUNK_OVERLAP,
) -> list[DocumentChunk]:
    """
    Split text into overlapping chunks, preserving sentence boundaries where possible.
    """
    # Normalise whitespace
    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        return []

    # Split on sentence boundaries first
    sentences = re.split(r"(?<=[.!?])\s+", text)
    chunks: list[DocumentChunk] = []
    current = ""
    chunk_idx = 0

    for sentence in sentences:
        if len(current) + len(sentence) + 1 <= chunk_size:
            current = (current + " " + sentence).strip()
        else:
            if current:
                chunks.append(
                    DocumentChunk(
                        text=current,
                        source=source,
                        page=page,
                        chunk_index=chunk_idx,
                        metadata={"source": source, "page": page},
                    )
                )
                chunk_idx += 1
                # Overlap: keep last `overlap` chars
                current = current[-overlap:] + " " + sentence if overlap else sentence
            else:
                current = sentence

    if current:
        chunks.append(
            DocumentChunk(
                text=current,
                source=source,
                page=page,
                chunk_index=chunk_idx,
                metadata={"source": source, "page": page},
            )
        )

    logger.debug("Chunked '%s' page %d into %d chunks", source, page, len(chunks))
    return chunks


def chunk_pdf_pages(pages: list[tuple[int, str]], source: str) -> list[DocumentChunk]:
    """Chunk a list of (page_number, text) tuples."""
    all_chunks: list[DocumentChunk] = []
    for page_num, page_text in pages:
        all_chunks.extend(chunk_text(page_text, source=source, page=page_num))
    return all_chunks
