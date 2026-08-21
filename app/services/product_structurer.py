"""
Product Structurer Service for ForgeIQ.

Orchestrates the pipeline:
    Raw extraction output → Attribute extraction → Schema normalization
    → Unit normalization → Canonical Product JSON

Accepts output from any Stage 1 extractor and produces normalized Product(s).
"""

from typing import Optional

from app.models.product import (
    Product,
    ProductAttribute,
    AttributeSource,
    SourceDocument,
)
from app.services.attribute_extractor import (
    extract_attributes_from_text,
    extract_attributes_from_excel_row,
)
from app.services.schema_normalizer import normalize_attribute_name
from app.services.unit_normalizer import normalize_unit


def structure_from_text(
    text: str,
    source_type: str = "text",
    source_name: str = "unknown",
    location: Optional[str] = None,
) -> Product:
    """
    Convert raw extracted text into a canonical Product.

    Works for PDF page text, web page text, and OCR text.
    """
    # Extract attributes using rule-based patterns
    raw_attrs = extract_attributes_from_text(
        text, source_type, source_name, location
    )

    # Build normalized ProductAttribute list
    attributes = [_build_attribute(r) for r in raw_attrs]

    # Build source document record
    source_doc = SourceDocument(
        source_type=source_type,
        source_name=source_name,
        content_preview=text[:200].strip() if text else None,
    )

    return Product(
        attributes=attributes,
        source_documents=[source_doc],
    )


def structure_from_extraction(extraction_result: dict) -> list[Product]:
    """
    Convert a Stage 1 extraction result dict into Product(s).

    Supports all Stage 1 output formats:
        - pdf:   {source_type, filename, pages: [{page, text}]}
        - web:   {source_type, url, title, text}
        - image: {source_type, filename, text}
        - excel: {source_type, filename, sheets: [{sheet_name, columns, rows}]}
    """
    source_type = extraction_result.get("source_type", "unknown")

    if source_type == "pdf":
        return _structure_pdf(extraction_result)
    elif source_type == "excel":
        return _structure_excel(extraction_result)
    elif source_type == "web":
        return _structure_web(extraction_result)
    elif source_type == "image":
        return _structure_image(extraction_result)
    else:
        # Fallback: try text field
        text = extraction_result.get("text", "")
        return [structure_from_text(text, source_type)]


def _structure_pdf(data: dict) -> list[Product]:
    """Structure PDF extraction output. Combines all pages into one product."""
    filename = data.get("filename", "unknown.pdf")
    all_attrs = []

    for page_info in data.get("pages", []):
        page_num = page_info.get("page", 0)
        text = page_info.get("text", "")
        raw_attrs = extract_attributes_from_text(
            text, "pdf", filename, f"Page {page_num}"
        )
        all_attrs.extend(raw_attrs)

    attributes = [_build_attribute(r) for r in all_attrs]

    # Combine all page texts for content preview
    all_text = "\n".join(p.get("text", "") for p in data.get("pages", []))
    source_doc = SourceDocument(
        source_type="pdf",
        source_name=filename,
        content_preview=all_text[:200].strip() if all_text else None,
    )

    return [Product(attributes=attributes, source_documents=[source_doc])]


def _structure_web(data: dict) -> list[Product]:
    """Structure web extraction output."""
    url = data.get("url", "unknown")
    title = data.get("title")
    text = data.get("text", "")

    product = structure_from_text(text, "web", url)

    # Use page title as product name if available
    if title and not product.product_name:
        product.product_name = title

    return [product]


def _structure_image(data: dict) -> list[Product]:
    """Structure image/OCR extraction output."""
    filename = data.get("filename", "unknown")
    text = data.get("text", "")

    product = structure_from_text(text, "image", filename)
    return [product]


def _structure_excel(data: dict) -> list[Product]:
    """Structure Excel extraction output. Each row becomes a product."""
    filename = data.get("filename", "unknown.xlsx")
    products = []

    for sheet in data.get("sheets", []):
        sheet_name = sheet.get("sheet_name", "Sheet1")
        rows = sheet.get("rows", [])

        for i, row in enumerate(rows):
            raw_attrs = extract_attributes_from_excel_row(
                row, sheet_name, i, filename
            )
            attributes = [_build_attribute(r) for r in raw_attrs]

            source_doc = SourceDocument(
                source_type="excel",
                source_name=filename,
                content_preview=str(row)[:200],
            )

            product = Product(
                attributes=attributes,
                source_documents=[source_doc],
            )

            # Try to use common column names for product fields
            _infer_product_fields(product, row)

            products.append(product)

    return products


def _build_attribute(raw: dict) -> ProductAttribute:
    """Build a ProductAttribute from a raw extraction dict, with normalization."""
    name = raw["name"]
    value = raw["value"]
    unit = raw.get("unit")
    source_data = raw.get("source", {})

    # Schema normalization
    normalized_name = normalize_attribute_name(name)

    # Unit normalization
    normalized_value, normalized_unit = normalize_unit(
        value, unit, normalized_name
    )

    return ProductAttribute(
        name=name,
        normalized_name=normalized_name,
        value=value,
        unit=unit,
        normalized_value=normalized_value,
        normalized_unit=normalized_unit,
        source=AttributeSource(**source_data),
        extraction_method=raw.get("extraction_method", "text"),
        raw_text=raw.get("raw_text"),
    )


def _infer_product_fields(product: Product, row: dict) -> None:
    """Try to populate product_name, manufacturer, model from Excel columns."""
    name_keys = {"product", "product_name", "product name", "name",
                 "description", "item"}
    mfr_keys = {"manufacturer", "brand", "make", "vendor", "company"}
    model_keys = {"model", "model number", "model no", "part number",
                  "part no", "sku"}

    for key, val in row.items():
        if val is None:
            continue
        key_lower = str(key).strip().lower()
        str_val = str(val).strip()
        if not str_val:
            continue

        if key_lower in name_keys and not product.product_name:
            product.product_name = str_val
        elif key_lower in mfr_keys and not product.manufacturer:
            product.manufacturer = str_val
        elif key_lower in model_keys and not product.model:
            product.model = str_val
