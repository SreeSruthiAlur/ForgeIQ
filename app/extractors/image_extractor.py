"""
Image OCR extractor.

Provides a clean interface for OCR extraction from images.
Uses pytesseract (Tesseract OCR) as the engine.

If Tesseract is not installed on the system, the extractor raises a
clear RuntimeError rather than crashing the rest of the application.
"""

import io
from PIL import Image

# Try to import pytesseract — it may not be usable if Tesseract is not installed.
try:
    import pytesseract

    def _tesseract_available() -> bool:
        """Check if the Tesseract binary is reachable."""
        try:
            pytesseract.get_tesseract_version()
            return True
        except Exception:
            return False

except ImportError:
    pytesseract = None  # type: ignore[assignment]

    def _tesseract_available() -> bool:
        return False


def extract_image(file_bytes: bytes, filename: str) -> dict:
    """
    Extract text from an image using OCR.

    Args:
        file_bytes: Raw bytes of the uploaded image.
        filename: Original filename for metadata.

    Returns:
        Dict with source_type, filename, extracted text, and OCR metadata.

    Raises:
        RuntimeError: If no OCR engine is available on this system.
    """
    if pytesseract is None or not _tesseract_available():
        raise RuntimeError(
            "OCR is not available. Please install Tesseract OCR on your system. "
            "Download: https://github.com/tesseract-ocr/tesseract — "
            "then ensure the 'tesseract' binary is on your PATH."
        )

    image = Image.open(io.BytesIO(file_bytes))

    # Run OCR
    text = pytesseract.image_to_string(image)

    # Get additional OCR data (bounding-box level confidence)
    ocr_data = pytesseract.image_to_data(image, output_type=pytesseract.Output.DICT)

    # Compute an average word-level confidence (ignoring -1 = no text)
    confidences = [c for c in ocr_data.get("conf", []) if isinstance(c, (int, float)) and c >= 0]
    avg_confidence = round(sum(confidences) / len(confidences), 2) if confidences else 0.0

    return {
        "source_type": "image",
        "filename": filename,
        "image_size": {"width": image.width, "height": image.height},
        "ocr_engine": "tesseract",
        "text": text.strip(),
        "word_count": len(text.split()),
        "average_confidence": avg_confidence,
    }
