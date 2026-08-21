"""
Automated unit tests for ForgeIQ Stage 3 (RAG + AI Enrichment).

Tests:
1. Missing attribute detection
2. RAG retrieval query and context integration
3. Mock Gemini structured response parsing
4. Canonical attribute updates (unit normalization + confidence scores)
5. Top-level Product field updates (manufacturer, model, product_name, category)
"""

import pytest
from unittest.mock import MagicMock, patch

from app.models.product import Product, ProductAttribute, AttributeSource
from app.services.intelligence_agent import EnrichmentService, EnrichmentResponse


@pytest.fixture
def mock_genai_client():
    """Fixture to mock genai.Client."""
    with patch("app.services.intelligence_agent.genai.Client") as mock_client_class:
        mock_client = MagicMock()
        mock_client_class.return_value = mock_client
        
        # Setup generate_content mock with custom logic depending on prompt contents
        def side_effect(model, contents, config):
            import re
            match = re.search(r"deduce the value for the missing product (?:attribute|field) '([^']+)'", contents)
            attr_being_requested = match.group(1) if match else ""

            if attr_being_requested == "power":
                val, unit = "5.0", "kW"
                quote = "Motor Power is 5.0 kW"
                conf = 95.0
            elif attr_being_requested == "voltage":
                val, unit = "220", "V"
                quote = "supply voltage: 220 V"
                conf = 90.0
            elif attr_being_requested == "manufacturer":
                val, unit = "Acme Corp", None
                quote = "Manufactured by Acme Corp"
                conf = 85.0
            elif attr_being_requested == "product name":
                val, unit = "Super Pump X1", None
                quote = "This document describes Super Pump X1"
                conf = 88.0
            elif attr_being_requested == "category":
                val, unit = "Industrial Pumps", None
                quote = "Category: Industrial Pumps"
                conf = 75.0
            else:
                val, unit = "N/A", None
                quote = ""
                conf = 0.0

            mock_response = MagicMock()
            mock_response.parsed = EnrichmentResponse(
                value=val,
                unit=unit,
                confidence_score=conf,
                evidence_quote=quote
            )
            return mock_response

        mock_client.models.generate_content.side_effect = side_effect
        yield mock_client


@pytest.fixture
def mock_vector_search():
    """Fixture to mock VectorStore.search."""
    with patch("app.services.intelligence_agent.search") as mock_search_func:
        def side_effect(query, top_k=5):
            query_lower = query.lower()
            if "power" in query_lower:
                return [{"text": "Motor Power is 5.0 kW", "distance": 0.15, "metadata": {}}]
            elif "voltage" in query_lower:
                return [{"text": "supply voltage: 220 V", "distance": 0.1, "metadata": {}}]
            elif "manufacturer" in query_lower:
                return [{"text": "Manufactured by Acme Corp", "distance": 0.05, "metadata": {}}]
            elif "product name" in query_lower or "product_name" in query_lower:
                return [{"text": "This document describes Super Pump X1", "distance": 0.2, "metadata": {}}]
            elif "category" in query_lower:
                return [{"text": "Category: Industrial Pumps", "distance": 0.12, "metadata": {}}]
            return []
            
        mock_search_func.side_effect = side_effect
        yield mock_search_func


def test_detect_missing_attributes():
    """Test that EnrichmentService correctly identifies missing canonical attributes."""
    service = EnrichmentService(api_key="mock_key")
    
    # Create product with some existing attributes
    product = Product(
        product_name="Test Product",
        manufacturer="Test Corp",
        model="Model A",
        attributes=[
            ProductAttribute(
                name="Voltage",
                normalized_name="voltage",
                value="220",
                unit="V",
                source=AttributeSource(source_type="pdf", source_name="catalog.pdf")
            )
        ]
    )
    
    missing = service.detect_missing_attributes(product)
    
    # "voltage", "manufacturer", and "model" should not be missing.
    # "power", "weight", "flow_rate", etc. should be missing.
    assert "voltage" not in missing
    assert "manufacturer" not in missing
    assert "model" not in missing
    assert "power" in missing
    assert "weight" in missing


def test_enrich_canonical_attributes(mock_genai_client, mock_vector_search):
    """Test that missing canonical attributes are fetched and appended correctly."""
    service = EnrichmentService(api_key="mock_key")
    
    # Product with no attributes
    product = Product(
        product_name="Pump X",
        manufacturer="Acme Corp",
        model="XYZ"
    )
    
    # Force enrichment
    enriched_product = service.enrich_product(product, confidence_threshold=50.0)
    
    # Check that power and voltage attributes were added
    attributes_by_name = {attr.normalized_name: attr for attr in enriched_product.attributes}
    
    assert "power" in attributes_by_name
    power_attr = attributes_by_name["power"]
    assert power_attr.value == "5.0"
    assert power_attr.unit == "kW"
    assert power_attr.normalized_value == 5.0  # Normalized kW -> kW is 5.0
    assert power_attr.normalized_unit == "kW"
    assert power_attr.confidence_score == 95.0
    assert power_attr.raw_text == "Motor Power is 5.0 kW"
    assert power_attr.source.source_type == "ai_enrichment"
    
    assert "voltage" in attributes_by_name
    voltage_attr = attributes_by_name["voltage"]
    assert voltage_attr.value == "220"
    assert voltage_attr.unit == "V"
    assert voltage_attr.normalized_value == 220.0
    assert voltage_attr.normalized_unit == "V"
    assert voltage_attr.confidence_score == 90.0


def test_enrich_top_level_fields(mock_genai_client, mock_vector_search):
    """Test that missing top-level Product fields are enriched successfully."""
    service = EnrichmentService(api_key="mock_key")
    
    # Product missing manufacturer, product_name, and category
    product = Product(
        model="Model-XYZ"
    )
    
    enriched_product = service.enrich_product(product, confidence_threshold=50.0)
    
    assert enriched_product.manufacturer == "Acme Corp"
    assert enriched_product.product_name == "Super Pump X1"
    assert enriched_product.category == "Industrial Pumps"


def test_enrichment_skips_low_confidence(mock_genai_client, mock_vector_search):
    """Test that attributes with confidence below the threshold are ignored."""
    service = EnrichmentService(api_key="mock_key")
    
    # We will query something not in our mock dict, returning 0.0 confidence
    product = Product(
        product_name="Product Alpha"
    )
    
    # Run enrichment with confidence threshold higher than 0
    enriched_product = service.enrich_product(product, confidence_threshold=50.0)
    
    # Ensure no low-confidence or N/A attributes got appended
    for attr in enriched_product.attributes:
        assert attr.confidence_score >= 50.0
