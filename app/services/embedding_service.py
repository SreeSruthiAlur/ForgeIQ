"""
Embedding Service for ForgeIQ.

Wraps a local Sentence Transformer model for generating text embeddings.
The model is loaded once and reused across requests.

Model: all-MiniLM-L6-v2 (384-dimensional, ~80MB, fast on CPU)
No paid APIs required.
"""

import logging
from typing import Optional

logger = logging.getLogger(__name__)

# Lazy-loaded singleton
_model = None
_MODEL_NAME = "all-MiniLM-L6-v2"


def _get_model():
    """Load the embedding model once and cache it."""
    global _model
    if _model is None:
        try:
            from sentence_transformers import SentenceTransformer
            logger.info(f"Loading embedding model: {_MODEL_NAME}")
            _model = SentenceTransformer(_MODEL_NAME)
            logger.info("Embedding model loaded successfully.")
        except Exception as e:
            logger.error(f"Failed to load embedding model: {e}")
            raise RuntimeError(
                f"Could not load embedding model '{_MODEL_NAME}'. "
                f"Ensure sentence-transformers is installed: pip install sentence-transformers. "
                f"Error: {e}"
            )
    return _model


def generate_embedding(text: str) -> list[float]:
    """
    Generate an embedding vector for a single text string.

    Args:
        text: The text to embed.

    Returns:
        A list of floats representing the embedding vector.
    """
    model = _get_model()
    embedding = model.encode(text, convert_to_numpy=True)
    return embedding.tolist()


def generate_embeddings(texts: list[str]) -> list[list[float]]:
    """
    Generate embedding vectors for multiple texts (batched).

    Args:
        texts: List of text strings to embed.

    Returns:
        List of embedding vectors.
    """
    if not texts:
        return []
    model = _get_model()
    embeddings = model.encode(texts, convert_to_numpy=True, show_progress_bar=False)
    return [e.tolist() for e in embeddings]


def get_model_info() -> dict:
    """Return info about the currently loaded embedding model."""
    return {
        "model_name": _MODEL_NAME,
        "loaded": _model is not None,
        "dimensions": 384,
    }
