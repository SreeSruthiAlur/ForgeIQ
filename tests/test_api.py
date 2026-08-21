"""
Automated tests for ForgeIQ Stage 1 API endpoints.

Uses FastAPI's TestClient (httpx-based) to test each endpoint
without needing a running server.
"""

import io
import json

import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


# ── Status endpoints ─────────────────────────────────────────────────────

class TestStatusEndpoints:
    def test_root(self):
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert data["application"] == "ForgeIQ"
        assert data["stage"] == 2
        assert data["status"] == "running"

    def test_health(self):
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json() == {"status": "healthy"}


# ── PDF extraction ───────────────────────────────────────────────────────

class TestPDFExtraction:
    def test_reject_non_pdf(self):
        """Should reject non-PDF files."""
        file = io.BytesIO(b"not a pdf")
        response = client.post(
            "/extract/pdf",
            files={"file": ("test.txt", file, "text/plain")},
        )
        assert response.status_code == 400

    def test_extract_valid_pdf(self):
        """Create a minimal valid PDF in memory and extract text."""
        import fitz

        doc = fitz.open()
        page = doc.new_page()
        page.insert_text((72, 72), "ForgeIQ Test Content — Page 1")
        pdf_bytes = doc.tobytes()
        doc.close()

        response = client.post(
            "/extract/pdf",
            files={"file": ("test.pdf", io.BytesIO(pdf_bytes), "application/pdf")},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["source_type"] == "pdf"
        assert data["filename"] == "test.pdf"
        assert data["total_pages"] == 1
        assert "ForgeIQ Test Content" in data["pages"][0]["text"]


# ── Excel extraction ─────────────────────────────────────────────────────

class TestExcelExtraction:
    def test_reject_non_xlsx(self):
        """Should reject non-.xlsx files."""
        file = io.BytesIO(b"not an excel file")
        response = client.post(
            "/extract/excel",
            files={"file": ("test.csv", file, "text/csv")},
        )
        assert response.status_code == 400

    def test_extract_valid_xlsx(self):
        """Create a minimal .xlsx in memory and extract data."""
        import pandas as pd

        df = pd.DataFrame({
            "Product": ["Widget A", "Widget B"],
            "Price": [9.99, 19.99],
            "Stock": [100, 50],
        })
        buf = io.BytesIO()
        df.to_excel(buf, index=False, engine="openpyxl")
        buf.seek(0)

        response = client.post(
            "/extract/excel",
            files={"file": ("products.xlsx", buf, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["source_type"] == "excel"
        assert data["total_sheets"] == 1
        sheet = data["sheets"][0]
        assert sheet["columns"] == ["Product", "Price", "Stock"]
        assert sheet["row_count"] == 2
        assert sheet["rows"][0]["Product"] == "Widget A"


# ── Web extraction ───────────────────────────────────────────────────────

class TestWebExtraction:
    def test_reject_invalid_url(self):
        """Should reject URLs with bad schemes."""
        response = client.post(
            "/extract/web",
            json={"url": "ftp://bad-scheme.com"},
        )
        # Pydantic HttpUrl will reject non-http(s) schemes
        assert response.status_code == 422

    def test_reject_malformed_url(self):
        """Should reject obviously malformed input."""
        response = client.post(
            "/extract/web",
            json={"url": "not-a-url"},
        )
        assert response.status_code == 422


# ── Image OCR ────────────────────────────────────────────────────────────

class TestImageExtraction:
    def test_reject_non_image(self):
        """Should reject non-image content types."""
        file = io.BytesIO(b"not an image")
        response = client.post(
            "/extract/image",
            files={"file": ("test.txt", file, "text/plain")},
        )
        assert response.status_code == 400

    def test_image_endpoint_accepts_png(self):
        """
        Send a minimal PNG. If Tesseract is installed, expect 200.
        If not, expect 501 (Not Implemented) with a helpful message.
        """
        from PIL import Image as PILImage

        img = PILImage.new("RGB", (100, 30), color="white")
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        buf.seek(0)

        response = client.post(
            "/extract/image",
            files={"file": ("test.png", buf, "image/png")},
        )
        # Either Tesseract is available (200) or it isn't (501) — both are valid
        assert response.status_code in (200, 501)
        if response.status_code == 501:
            assert "Tesseract" in response.json()["detail"]
