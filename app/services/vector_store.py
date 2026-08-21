"""
Vector Store Service for ForgeIQ.

Wraps ChromaDB for persistent local semantic storage.
Provides clean interface for indexing products, storing document chunks,
and performing semantic search.

Storage location: data/chroma/  (relative to project root)
"""

import logging
import os
from typing import Optional

import chromadb

from app.services.embedding_service import generate_embedding, generate_embeddings
from app.models.product import Product

logger = logging.getLogger(__name__)

# ChromaDB persistent storage path
_CHROMA_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    "data", "chroma"
)

_COLLECTION_NAME = "forgeiq_products"

# Lazy-loaded singleton
_client: Optional[chromadb.ClientAPI] = None
_collection = None


def _get_collection():
    """Initialize ChromaDB client and collection (singleton)."""
    global _client, _collection
    if _collection is None:
        try:
            os.makedirs(_CHROMA_PATH, exist_ok=True)
            _client = chromadb.PersistentClient(path=_CHROMA_PATH)
            _collection = _client.get_or_create_collection(
                name=_COLLECTION_NAME,
                metadata={"hnsw:space": "cosine"},
            )
            logger.info(
                f"ChromaDB initialized at {_CHROMA_PATH}, "
                f"collection '{_COLLECTION_NAME}' "
                f"({_collection.count()} existing documents)"
            )
        except Exception as e:
            logger.error(f"ChromaDB initialization failed: {e}")
            raise RuntimeError(f"Could not initialize ChromaDB: {e}")
    return _collection


def _product_to_chunks(product: Product) -> list[tuple[str, dict]]:
    """
    Convert a Product into text chunks with metadata for indexing.

    Returns list of (chunk_text, metadata_dict) tuples.
    """
    chunks = []

    # Build a summary chunk from product fields + attributes
    lines = []
    if product.product_name:
        lines.append(f"Product: {product.product_name}")
    if product.manufacturer:
        lines.append(f"Manufacturer: {product.manufacturer}")
    if product.model:
        lines.append(f"Model: {product.model}")
    if product.category:
        lines.append(f"Category: {product.category}")

    for attr in product.attributes:
        unit_str = f" {attr.normalized_unit or attr.unit}" if (attr.unit or attr.normalized_unit) else ""
        display_val = attr.normalized_value if attr.normalized_value is not None else attr.value
        lines.append(f"{attr.name}: {display_val}{unit_str}")

    if lines:
        summary_text = "\n".join(lines)
        # Base metadata for this chunk
        base_meta = {
            "product_id": product.product_id,
            "chunk_type": "product_summary",
        }
        if product.product_name:
            base_meta["product_name"] = product.product_name
        if product.manufacturer:
            base_meta["manufacturer"] = product.manufacturer

        # Add source info from first source document
        if product.source_documents:
            sd = product.source_documents[0]
            base_meta["source_type"] = sd.source_type
            base_meta["source_name"] = sd.source_name

        chunks.append((summary_text, base_meta))

    # Also create per-attribute chunks for fine-grained retrieval
    for attr in product.attributes:
        unit_str = f" {attr.unit}" if attr.unit else ""
        attr_text = f"{attr.name}: {attr.value}{unit_str}"
        if attr.raw_text and attr.raw_text != attr_text:
            attr_text += f" (raw: {attr.raw_text})"

        attr_meta = {
            "product_id": product.product_id,
            "chunk_type": "attribute",
            "attribute_name": attr.name,
            "source_type": attr.source.source_type,
            "source_name": attr.source.source_name,
        }
        if attr.source.location:
            attr_meta["location"] = attr.source.location
        if attr.normalized_name:
            attr_meta["normalized_name"] = attr.normalized_name

        chunks.append((attr_text, attr_meta))

    return chunks


def index_product(product: Product) -> dict:
    """
    Index a structured product into ChromaDB.

    Creates text chunks from the product and stores them with embeddings
    and metadata.

    Returns:
        Dict with product_id and number of chunks indexed.
    """
    collection = _get_collection()

    chunks = _product_to_chunks(product)
    if not chunks:
        return {"product_id": product.product_id, "chunks_indexed": 0}

    texts = [c[0] for c in chunks]
    metadatas = [c[1] for c in chunks]

    # Generate embeddings
    embeddings = generate_embeddings(texts)

    # Generate unique IDs for each chunk
    ids = [f"{product.product_id}_chunk_{i}" for i in range(len(chunks))]

    # Upsert into ChromaDB
    collection.upsert(
        ids=ids,
        embeddings=embeddings,
        documents=texts,
        metadatas=metadatas,
    )

    logger.info(
        f"Indexed product {product.product_id}: {len(chunks)} chunks"
    )

    return {
        "product_id": product.product_id,
        "chunks_indexed": len(chunks),
    }


def search(query: str, top_k: int = 5) -> list[dict]:
    """
    Perform semantic search across indexed products.

    Args:
        query: Natural language search query.
        top_k: Number of results to return.

    Returns:
        List of search result dicts with text, distance, and metadata.
    """
    collection = _get_collection()

    if collection.count() == 0:
        return []

    query_embedding = generate_embedding(query)

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=min(top_k, collection.count()),
        include=["documents", "metadatas", "distances"],
    )

    search_results = []
    if results and results["documents"]:
        for i in range(len(results["documents"][0])):
            search_results.append({
                "text": results["documents"][0][i],
                "distance": results["distances"][0][i],
                "metadata": results["metadatas"][0][i],
            })

    return search_results


def delete_product(product_id: str) -> dict:
    """
    Delete all chunks for a product from ChromaDB.

    Args:
        product_id: The product ID to delete.

    Returns:
        Dict with product_id and status.
    """
    collection = _get_collection()

    # Find all chunks belonging to this product
    existing = collection.get(
        where={"product_id": product_id},
        include=[],
    )

    if existing and existing["ids"]:
        collection.delete(ids=existing["ids"])
        count = len(existing["ids"])
        logger.info(f"Deleted {count} chunks for product {product_id}")
        return {"product_id": product_id, "chunks_deleted": count}

    return {"product_id": product_id, "chunks_deleted": 0}


def get_collection_stats() -> dict:
    """Return stats about the ChromaDB collection."""
    try:
        collection = _get_collection()
        return {
            "collection_name": _COLLECTION_NAME,
            "total_documents": collection.count(),
            "storage_path": _CHROMA_PATH,
        }
    except Exception as e:
        return {"error": str(e)}
