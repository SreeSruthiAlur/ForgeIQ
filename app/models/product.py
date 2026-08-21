"""
Canonical product models for ForgeIQ.

These Pydantic models define ForgeIQ's internal product representation.
All extractors produce data that flows into this schema, preserving both
raw and normalized values for explainability.
"""

import uuid
from datetime import datetime, timezone
from typing import Optional

from pydantic import BaseModel, Field


class AttributeSource(BaseModel):
    """Provenance information for an extracted attribute."""
    source_type: str  # "pdf", "excel", "web", "image"
    source_name: str  # filename or URL
    location: Optional[str] = None  # "Page 3", "Sheet1/Row2", etc.


class ProductAttribute(BaseModel):
    """A single product attribute with raw and normalized values."""
    name: str  # Original attribute name as extracted
    normalized_name: Optional[str] = None  # Canonical name after normalization

    value: str  # Original extracted value
    unit: Optional[str] = None  # Original unit

    normalized_value: Optional[float] = None  # Converted value
    normalized_unit: Optional[str] = None  # Canonical unit

    source: AttributeSource
    extraction_method: str = "text"  # "text", "column_mapping", "ocr"
    raw_text: Optional[str] = None  # Original text snippet for evidence
    confidence_score: Optional[float] = None  # Confidence score (0-100) for enriched attributes


class SourceDocument(BaseModel):
    """Reference to a source document used in extraction."""
    source_type: str
    source_name: str
    extracted_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    content_preview: Optional[str] = None  # First ~200 chars for context


class Product(BaseModel):
    """Canonical product representation."""
    product_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    product_name: Optional[str] = None
    manufacturer: Optional[str] = None
    model: Optional[str] = None
    category: Optional[str] = None

    attributes: list[ProductAttribute] = Field(default_factory=list)
    source_documents: list[SourceDocument] = Field(default_factory=list)

    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


# ── Request/Response models for API ──────────────────────────────────────

class StructureFromTextRequest(BaseModel):
    """Request to structure raw text into a product."""
    text: str
    source_type: str = "text"  # "pdf", "web", "image", "text"
    source_name: str = "unknown"
    location: Optional[str] = None


class StructureFromExcelRequest(BaseModel):
    """Request to structure Excel extraction output into products."""
    source_name: str = "unknown"
    sheets: list[dict]  # Direct pass-through of Stage 1 Excel output sheets


class VectorSearchRequest(BaseModel):
    """Request for semantic search."""
    query: str
    top_k: int = Field(default=5, ge=1, le=50)


class VectorSearchResult(BaseModel):
    """A single search result with metadata."""
    text: str
    distance: float
    metadata: dict
