"""
Vector store API routes for ForgeIQ Stage 2.

Provides endpoints for indexing products into ChromaDB,
performing semantic search, and deleting products.
"""

from fastapi import APIRouter, HTTPException

from app.models.product import VectorSearchRequest, Product
from app.services.vector_store import (
    index_product,
    search,
    delete_product,
    get_collection_stats,
)
from app.services.product_structurer import structure_from_text

router = APIRouter(prefix="/vector", tags=["vector"])


@router.post("/index")
async def index_product_endpoint(product: dict):
    """
    Index a structured product into ChromaDB.

    Accepts a canonical product JSON (output of /products/structure).
    Generates embeddings and stores in the vector store.
    """
    try:
        product_obj = Product(**product)
    except Exception as e:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid product data: {e}",
        )

    try:
        result = index_product(product_obj)
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Indexing failed: {e}",
        )

    return result


@router.post("/search")
async def search_endpoint(request: VectorSearchRequest):
    """
    Perform semantic search across indexed products.

    Returns the top-k most relevant chunks with text, distance, and metadata.
    """
    if not request.query or not request.query.strip():
        raise HTTPException(status_code=400, detail="Search query is required.")

    try:
        results = search(request.query, request.top_k)
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Search failed: {e}",
        )

    return {
        "query": request.query,
        "top_k": request.top_k,
        "results_count": len(results),
        "results": results,
    }


@router.delete("/product/{product_id}")
async def delete_product_endpoint(product_id: str):
    """Delete all indexed chunks for a product."""
    try:
        result = delete_product(product_id)
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Deletion failed: {e}",
        )

    return result


@router.get("/stats")
async def vector_stats():
    """Return ChromaDB collection statistics."""
    return get_collection_stats()
