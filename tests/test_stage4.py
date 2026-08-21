"""
Automated unit and integration tests for ForgeIQ Stage 4 (LangGraph Orchestrator).

Tests:
1. Orchestrator flow with PDF files
2. Orchestrator error handling for unsupported file extensions
3. API POST endpoint /api/v1/process-document behavior
4. Error propagation through API HTTP response codes
"""

import io
import pytest
from unittest.mock import MagicMock, patch
from fastapi.testclient import TestClient

from app.main import app
from app.models.product import Product, ProductAttribute, AttributeSource
from app.services.orchestrator import app_workflow

client = TestClient(app)


@pytest.fixture
def mock_extractors():
    """Fixture to mock Stage 1 extractors to avoid actual file parsing libraries calls."""
    with patch("app.services.orchestrator.extract_pdf") as mock_pdf, \
         patch("app.services.orchestrator.extract_excel") as mock_excel, \
         patch("app.services.orchestrator.extract_image") as mock_image:
         
        # Mock PDF extractor output
        mock_pdf.return_value = {
            "source_type": "pdf",
            "filename": "test.pdf",
            "total_pages": 1,
            "pages": [{"page": 1, "text": "voltage: 220 V\nmanufacturer: Acme"}]
        }
        
        # Mock Excel extractor output
        mock_excel.return_value = {
            "source_type": "excel",
            "filename": "test.xlsx",
            "total_sheets": 1,
            "sheets": [{
                "sheet_name": "Sheet1",
                "columns": ["Product", "Price"],
                "rows": [{"Product": "Widget A", "Price": "10"}]
            }]
        }
        
        # Mock Image extractor output
        mock_image.return_value = {
            "source_type": "image",
            "filename": "test.png",
            "text": "voltage: 220 V"
        }
        
        yield mock_pdf, mock_excel, mock_image


@pytest.fixture
def mock_enrichment_service():
    """Fixture to mock EnrichmentService so we don't query real Gemini/ChromaDB."""
    with patch("app.services.orchestrator.EnrichmentService") as mock_service_class:
        mock_instance = MagicMock()
        mock_service_class.return_value = mock_instance
        
        def side_effect(product, *args, **kwargs):
            # Simulate adding an enriched attribute
            product.attributes.append(ProductAttribute(
                name="Voltage",
                normalized_name="voltage",
                value="220",
                unit="V",
                normalized_value=220.0,
                normalized_unit="V",
                source=AttributeSource(
                    source_type="ai_enrichment",
                    source_name="gemini-2.5-flash"
                ),
                extraction_method="ai_enrichment",
                confidence_score=95.0
            ))
            product.manufacturer = "Acme Corp"
            return product
            
        mock_instance.enrich_product.side_effect = side_effect
        yield mock_instance


def test_orchestrator_pdf_flow(mock_extractors, mock_enrichment_service):
    """Test PDF extraction and enrichment workflow in the orchestrator state graph."""
    inputs = {
        "raw_file": b"pdf content",
        "filename": "test.pdf",
        "content_type": "application/pdf",
        "extracted_text": None,
        "extraction_raw": None,
        "raw_attributes": None,
        "product": None,
        "validation_status": "started",
        "error": None,
    }
    
    result = app_workflow.invoke(inputs)
    
    assert result.get("error") is None
    assert result["validation_status"] == "enriched"
    assert result["extracted_text"] == "voltage: 220 V\nmanufacturer: Acme"
    
    product = result["product"]
    assert product is not None
    assert product.manufacturer == "Acme Corp"
    
    # Assert correct normalized attributes exist
    attrs = {a.normalized_name: a for a in product.attributes}
    assert "voltage" in attrs
    assert attrs["voltage"].confidence_score == 95.0
    assert attrs["voltage"].normalized_value == 220.0


def test_orchestrator_unsupported_file():
    """Test that orchestrator returns a clean error for unsupported files."""
    inputs = {
        "raw_file": b"content",
        "filename": "test.txt",
        "content_type": "text/plain",
        "extracted_text": None,
        "extraction_raw": None,
        "raw_attributes": None,
        "product": None,
        "validation_status": "started",
        "error": None,
    }
    
    result = app_workflow.invoke(inputs)
    assert result.get("error") is not None
    assert "Unsupported file type" in result["error"]


def test_api_endpoint_pdf(mock_extractors, mock_enrichment_service):
    """Test API endpoint triggers orchestrator on PDF upload and returns Product JSON."""
    file_data = b"mock pdf bytes"
    
    response = client.post(
        "/api/v1/process-document",
        files={"file": ("test.pdf", io.BytesIO(file_data), "application/pdf")},
    )
    
    assert response.status_code == 200
    data = response.json()
    assert "product_id" in data
    assert data["manufacturer"] == "Acme Corp"
    
    attrs = {a["normalized_name"]: a for a in data["attributes"]}
    assert "voltage" in attrs
    assert attrs["voltage"]["confidence_score"] == 95.0
    assert attrs["voltage"]["normalized_value"] == 220.0
    assert attrs["voltage"]["normalized_unit"] == "V"


def test_api_endpoint_error_propagation(mock_extractors):
    """Test that endpoint returns HTTP 500 when orchestrator encounters an error."""
    mock_pdf, _, _ = mock_extractors
    mock_pdf.side_effect = Exception("Corrupt PDF file structure")
    
    response = client.post(
        "/api/v1/process-document",
        files={"file": ("test.pdf", io.BytesIO(b"corrupt"), "application/pdf")},
    )
    
    assert response.status_code == 500
    assert "Corrupt PDF file structure" in response.json()["detail"]
