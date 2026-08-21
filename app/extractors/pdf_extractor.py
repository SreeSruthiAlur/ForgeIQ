"""
PDF text extractor using PyMuPDF (fitz).

Extracts raw text from each page of a PDF, preserving page numbers
for downstream evidence and explainability.
"""

import fitz  # PyMuPDF


def extract_pdf(file_bytes: bytes, filename: str) -> dict:
    """
    Extract text from a PDF byte stream.

    Args:
        file_bytes: Raw bytes of the uploaded PDF.
        filename: Original filename for metadata.

    Returns:
        Dict with source_type, filename, total_pages, and per-page text.
    """
    doc = fitz.open(stream=file_bytes, filetype="pdf")

    pages = []
    for page_num in range(len(doc)):
        page = doc.load_page(page_num)
        text = page.get_text("text")
        pages.append({
            "page": page_num + 1,
            "text": text.strip(),
        })

    doc.close()

    return {
        "source_type": "pdf",
        "filename": filename,
        "total_pages": len(pages),
        "pages": pages,
    }
