"""
Product structuring API routes for ForgeIQ Stage 2.

Provides endpoints to convert raw extracted content into canonical
structured product JSON with schema and unit normalization.
"""

from fastapi import APIRouter, HTTPException

from app.models.product import StructureFromTextRequest
from app.services.product_structurer import (
    structure_from_text,
    structure_from_extraction,
)

router = APIRouter(prefix="/products", tags=["products"])


@router.post("/structure")
async def structure_product(request: StructureFromTextRequest):
    """
    Convert raw text into a canonical structured product.

    Applies rule-based attribute extraction, schema normalization,
    and unit normalization.
    """
    if not request.text or not request.text.strip():
        raise HTTPException(status_code=400, detail="Text content is required.")

    try:
        product = structure_from_text(
            text=request.text,
            source_type=request.source_type,
            source_name=request.source_name,
            location=request.location,
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Product structuring failed: {e}",
        )

    return product.model_dump()


@router.post("/structure-extraction")
async def structure_from_extraction_endpoint(extraction_result: dict):
    """
    Convert a Stage 1 extraction result dict into structured product(s).

    Accepts the raw JSON output from any Stage 1 extractor:
    POST /extract/pdf, /extract/excel, /extract/web, /extract/image

    Returns a list of canonical product JSON objects.
    """
    if not extraction_result:
        raise HTTPException(status_code=400, detail="Extraction result is required.")

    try:
        products = structure_from_extraction(extraction_result)
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Structuring from extraction failed: {e}",
        )

    return [p.model_dump() for p in products]
