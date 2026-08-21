"""
API routes for ForgeIQ Stage 1 — Multi-Source Data Extraction.

Each route delegates to an independent extractor service so extraction
logic is decoupled from the HTTP layer.
"""

from fastapi import APIRouter, UploadFile, File, HTTPException
from pydantic import BaseModel, HttpUrl

from app.extractors.pdf_extractor import extract_pdf
from app.extractors.excel_extractor import extract_excel
from app.extractors.web_extractor import extract_web
from app.extractors.image_extractor import extract_image

router = APIRouter(prefix="/extract", tags=["extraction"])


# ── Request models ───────────────────────────────────────────────────────

class WebExtractionRequest(BaseModel):
    """Payload for the website extraction endpoint."""
    url: HttpUrl


# ── PDF ──────────────────────────────────────────────────────────────────

@router.post("/pdf")
async def extract_pdf_endpoint(file: UploadFile = File(...)):
    """Upload a PDF and extract text, preserving page information."""
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are accepted.")

    contents = await file.read()
    if not contents:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    try:
        result = extract_pdf(contents, file.filename)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"PDF extraction failed: {e}")

    return result


# ── Excel ────────────────────────────────────────────────────────────────

@router.post("/excel")
async def extract_excel_endpoint(file: UploadFile = File(...)):
    """Upload an Excel (.xlsx) file and extract sheet/row data."""
    if not file.filename or not file.filename.lower().endswith(".xlsx"):
        raise HTTPException(status_code=400, detail="Only .xlsx files are accepted.")

    contents = await file.read()
    if not contents:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    try:
        result = extract_excel(contents, file.filename)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Excel extraction failed: {e}")

    return result


# ── Website ──────────────────────────────────────────────────────────────

@router.post("/web")
async def extract_web_endpoint(payload: WebExtractionRequest):
    """Accept a URL and extract visible page text."""
    try:
        result = extract_web(str(payload.url))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Web extraction failed: {e}")

    return result


# ── Image / OCR ──────────────────────────────────────────────────────────

ALLOWED_IMAGE_TYPES = {"image/png", "image/jpeg", "image/jpg"}

@router.post("/image")
async def extract_image_endpoint(file: UploadFile = File(...)):
    """Upload an image (PNG/JPG/JPEG) and extract text via OCR."""
    if file.content_type not in ALLOWED_IMAGE_TYPES:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported image type '{file.content_type}'. Accepted: PNG, JPG, JPEG.",
        )

    contents = await file.read()
    if not contents:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    try:
        result = extract_image(contents, file.filename or "unknown")
    except RuntimeError as e:
        # OCR engine not available — return a clear message, don't crash.
        raise HTTPException(status_code=501, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Image extraction failed: {e}")

    return result
