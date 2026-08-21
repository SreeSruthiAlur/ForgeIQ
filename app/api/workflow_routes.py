"""
Workflow API routes for ForgeIQ Stage 4.

Exposes a single endpoint to orchestrate document processing:
upload → extraction → structuring/normalization → RAG AI enrichment → final Product JSON.
"""

from fastapi import APIRouter, UploadFile, File, HTTPException
import logging

from app.services.orchestrator import app_workflow
from app.models.product import Product

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1", tags=["workflow"])


@router.post("/process-document", response_model=Product)
async def process_document(file: UploadFile = File(...)):
    """
    Orchestrate document processing using LangGraph.
    
    Accepts any supported file type (PDF, Excel, Image), runs it through the
    complete extraction, structuring, and enrichment pipeline, and returns the
    final enriched Product.
    """
    if not file.filename:
        raise HTTPException(
            status_code=400,
            detail="Filename is missing from the uploaded file."
        )

    # Read file content into memory
    contents = await file.read()
    if not contents:
        raise HTTPException(
            status_code=400,
            detail="Uploaded file is empty."
        )

    logger.info(f"Received file for workflow execution: {file.filename} (size: {len(contents)} bytes)")

    # Prepare LangGraph state inputs
    inputs = {
        "raw_file": contents,
        "filename": file.filename,
        "content_type": file.content_type or "",
        "extracted_text": None,
        "extraction_raw": None,
        "raw_attributes": None,
        "product": None,
        "validation_status": "started",
        "error": None,
    }

    try:
        # Invoke workflow synchronously
        result = app_workflow.invoke(inputs)

        # Check for pipeline errors propagated in State
        if result.get("error"):
            logger.error(f"Workflow execution reported error: {result['error']}")
            raise HTTPException(
                status_code=500,
                detail=result["error"]
            )

        product = result.get("product")
        if not product:
            logger.error("Workflow completed without creating a product object.")
            raise HTTPException(
                status_code=500,
                detail="Workflow finished successfully but did not produce a product."
            )

        logger.info(f"Workflow completed successfully. Produced product ID: {product.product_id}")
        return product

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Workflow invocation failed: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Workflow failed to run: {str(e)}"
        )
