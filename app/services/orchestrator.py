"""
LangGraph Orchestrator for ForgeIQ.

Sequentially uploads documents, extracts raw text/attributes, normalizes 
attributes into a canonical Product model, and enriches them via RAG + Gemini.
"""

import logging
from typing import TypedDict, Optional, List, Dict, Any

from langgraph.graph import StateGraph, END

from app.models.product import Product
from app.extractors.pdf_extractor import extract_pdf
from app.extractors.excel_extractor import extract_excel
from app.extractors.image_extractor import extract_image
from app.services.product_structurer import structure_from_extraction
from app.services.attribute_extractor import (
    extract_attributes_from_text,
    extract_attributes_from_excel_row,
)
from app.services.intelligence_agent import EnrichmentService

logger = logging.getLogger(__name__)


class OrchestratorState(TypedDict):
    """
    State definition for the LangGraph Orchestrator.
    """
    raw_file: bytes
    filename: str
    content_type: str
    extracted_text: Optional[str]
    extraction_raw: Optional[Dict[str, Any]]
    raw_attributes: Optional[List[Dict[str, Any]]]
    product: Optional[Product]
    validation_status: str
    error: Optional[str]


def extraction_node(state: OrchestratorState) -> Dict[str, Any]:
    """
    Node 1: Call the appropriate extractor based on the file type/extension.
    """
    filename = state.get("filename") or ""
    content_type = state.get("content_type") or ""
    raw_file = state.get("raw_file")

    if not raw_file:
        return {"error": "No raw file bytes provided for extraction."}

    filename_lower = filename.lower()
    logger.info(f"Orchestrator: Extraction node started for {filename} (type: {content_type})")

    try:
        if filename_lower.endswith(".pdf") or content_type == "application/pdf":
            result = extract_pdf(raw_file, filename)
            pages_text = [page.get("text", "") for page in result.get("pages", [])]
            extracted_text = "\n".join(pages_text)
            return {
                "extracted_text": extracted_text,
                "extraction_raw": result,
                "validation_status": "extracted",
            }
        elif filename_lower.endswith(".xlsx") or content_type in (
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            "application/vnd.ms-excel",
        ):
            result = extract_excel(raw_file, filename)
            # Create a simple preview string of rows for the state
            lines = []
            for sheet in result.get("sheets", []):
                lines.append(f"Sheet: {sheet.get('sheet_name')}")
                for row in sheet.get("rows", []):
                    lines.append(", ".join(f"{k}: {v}" for k, v in row.items() if v is not None))
            extracted_text = "\n".join(lines)
            return {
                "extracted_text": extracted_text,
                "extraction_raw": result,
                "validation_status": "extracted",
            }
        elif (
            filename_lower.endswith((".png", ".jpg", ".jpeg"))
            or content_type in ("image/png", "image/jpeg", "image/jpg")
        ):
            result = extract_image(raw_file, filename)
            return {
                "extracted_text": result.get("text", ""),
                "extraction_raw": result,
                "validation_status": "extracted",
            }
        else:
            return {"error": f"Unsupported file type/extension: '{filename}' ({content_type})"}
    except Exception as e:
        logger.error(f"Orchestrator Extraction failed: {e}", exc_info=True)
        return {"error": f"Extraction node failed: {str(e)}"}


def structuring_node(state: OrchestratorState) -> Dict[str, Any]:
    """
    Node 2: Convert extracted content into canonical Product using structurer and normalizers.
    """
    if state.get("error"):
        return {}

    extraction_raw = state.get("extraction_raw")
    if not extraction_raw:
        return {"error": "No extraction output found in state."}

    filename = state.get("filename", "unknown")
    logger.info(f"Orchestrator: Structuring node started for {filename}")

    try:
        # Structuring canonical Product(s)
        products = structure_from_extraction(extraction_raw)
        if not products:
            return {"error": "Structuring service returned empty product list."}

        # Pick the first product as our target canonical product
        product = products[0]

        # Gather raw attributes for provenance / state requirements
        source_type = extraction_raw.get("source_type")
        raw_attributes = []

        if source_type == "pdf":
            for page_info in extraction_raw.get("pages", []):
                page_num = page_info.get("page", 0)
                text = page_info.get("text", "")
                attrs = extract_attributes_from_text(text, "pdf", filename, f"Page {page_num}")
                raw_attributes.extend(attrs)
        elif source_type == "excel":
            for sheet in extraction_raw.get("sheets", []):
                sheet_name = sheet.get("sheet_name", "Sheet1")
                rows = sheet.get("rows", [])
                for i, row in enumerate(rows):
                    attrs = extract_attributes_from_excel_row(row, sheet_name, i, filename)
                    raw_attributes.extend(attrs)
                    break  # Match the first product only
        elif source_type == "image":
            text = extraction_raw.get("text", "")
            raw_attributes = extract_attributes_from_text(text, "image", filename)
        else:
            text = state.get("extracted_text") or ""
            raw_attributes = extract_attributes_from_text(text, source_type or "text", filename)

        return {
            "product": product,
            "raw_attributes": raw_attributes,
            "validation_status": "structured",
        }
    except Exception as e:
        logger.error(f"Orchestrator Structuring failed: {e}", exc_info=True)
        return {"error": f"Structuring node failed: {str(e)}"}


def enrichment_node(state: OrchestratorState) -> Dict[str, Any]:
    """
    Node 3: Run RAG + AI Enrichment using Gemini 2.5 Flash and vector search.
    """
    if state.get("error"):
        return {}

    product = state.get("product")
    if not product:
        return {"error": "No structured product found in state."}

    logger.info(f"Orchestrator: Enrichment node started for product {product.product_id}")

    try:
        enrichment_service = EnrichmentService()
        # enrich_product modifies product in-place and returns it
        enriched_product = enrichment_service.enrich_product(product)
        return {
            "product": enriched_product,
            "validation_status": "enriched",
        }
    except Exception as e:
        logger.error(f"Orchestrator Enrichment failed: {e}", exc_info=True)
        return {"error": f"Enrichment node failed: {str(e)}"}


# ── LangGraph Workflow Construction ──────────────────────────────────────────

def route_next(state: OrchestratorState) -> str:
    """Routing function to skip subsequent nodes if an error is present."""
    if state.get("error"):
        return "end"
    return "next"


# Initialize workflow state graph
workflow = StateGraph(OrchestratorState)

# Add node definitions
workflow.add_node("extraction", extraction_node)
workflow.add_node("structuring", structuring_node)
workflow.add_node("enrichment", enrichment_node)

# Set starting point
workflow.set_entry_point("extraction")

# Add conditional edges
workflow.add_conditional_edges(
    "extraction",
    route_next,
    {
        "end": END,
        "next": "structuring",
    }
)
workflow.add_conditional_edges(
    "structuring",
    route_next,
    {
        "end": END,
        "next": "enrichment",
    }
)
workflow.add_edge("enrichment", END)

# Compile into executable workflow
app_workflow = workflow.compile()
