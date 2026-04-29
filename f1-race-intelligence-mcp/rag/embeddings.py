"""BGE embedding model wrapper using FlagEmbedding."""
from __future__ import annotations

import logging
from functools import lru_cache
from typing import Union

import numpy as np

from mcp_server.config import settings

logger = logging.getLogger(__name__)


@lru_cache(maxsize=1)
def _load_model():
    """Lazy-load the BGE embedding model (cached singleton)."""
    try:
        from FlagEmbedding import FlagModel
        logger.info("Loading BGE model: %s", settings.embedding_model)
        model = FlagModel(
            settings.embedding_model,
            query_instruction_for_retrieval="Represent this sentence for searching relevant passages: ",
            use_fp16=True,
        )
        return model
    except ImportError:
        # Fallback to sentence-transformers if FlagEmbedding unavailable
        from sentence_transformers import SentenceTransformer
        logger.warning("FlagEmbedding not available, falling back to sentence-transformers")
        return SentenceTransformer(settings.embedding_model)


def embed_texts(texts: list[str]) -> list[list[float]]:
    """Embed a list of texts, returning a list of float vectors."""
    model = _load_model()
    if hasattr(model, "encode_corpus"):
        embeddings = model.encode_corpus(texts)
    else:
        embeddings = model.encode(texts, normalize_embeddings=True)
    return [emb.tolist() for emb in np.array(embeddings)]


def embed_query(query: str) -> list[float]:
    """Embed a single query string."""
    model = _load_model()
    if hasattr(model, "encode_queries"):
        emb = model.encode_queries([query])[0]
    else:
        emb = model.encode([query], normalize_embeddings=True)[0]
    return emb.tolist()
