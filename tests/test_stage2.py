"""
Automated tests for ForgeIQ Stage 2.

Tests:
1. Attribute name normalization (schema_normalizer)
2. Unit conversion (unit_normalizer)
3. Product structuring from text
4. Product structuring from Excel
5. Source/provenance preservation
6. ChromaDB indexing
7. Semantic search retrieval
"""

import pytest

from app.services.schema_normalizer import (
    normalize_attribute_name,
    get_all_canonical_names,
)
from app.services.unit_normalizer import (
    normalize_unit,
    get_canonical_unit,
    get_supported_conversions,
)
from app.services.attribute_extractor import (
    extract_attributes_from_text,
    extract_attributes_from_excel_row,
)
from app.services.product_structurer import (
    structure_from_text,
    structure_from_extraction,
)


# ═══════════════════════════════════════════════════════════════════════════
# 1. SCHEMA NORMALIZATION TESTS
# ═══════════════════════════════════════════════════════════════════════════

class TestSchemaNormalization:
    def test_motor_power(self):
        assert normalize_attribute_name("Motor Power") == "power"

    def test_rated_power(self):
        assert normalize_attribute_name("Rated Power") == "power"

    def test_power_rating(self):
        assert normalize_attribute_name("Power Rating") == "power"

    def test_rated_voltage(self):
        assert normalize_attribute_name("Rated Voltage") == "voltage"

    def test_supply_voltage(self):
        assert normalize_attribute_name("Supply Voltage") == "voltage"

    def test_operating_voltage(self):
        assert normalize_attribute_name("Operating Voltage") == "voltage"

    def test_weight(self):
        assert normalize_attribute_name("Weight") == "weight"

    def test_net_weight(self):
        assert normalize_attribute_name("Net Weight") == "weight"

    def test_flow_rate(self):
        assert normalize_attribute_name("Flow Rate") == "flow_rate"

    def test_speed(self):
        assert normalize_attribute_name("Speed") == "speed"

    def test_rotational_speed(self):
        assert normalize_attribute_name("Rotational Speed") == "speed"

    def test_diameter(self):
        assert normalize_attribute_name("Diameter") == "diameter"

    def test_material(self):
        assert normalize_attribute_name("Material") == "material"

    def test_manufacturer(self):
        assert normalize_attribute_name("Manufacturer") == "manufacturer"

    def test_model(self):
        assert normalize_attribute_name("Model") == "model"

    def test_unknown_attribute_returns_none(self):
        assert normalize_attribute_name("Bearing Dynamic Load Rating") is None

    def test_case_insensitive(self):
        assert normalize_attribute_name("motor power") == "power"
        assert normalize_attribute_name("MOTOR POWER") == "power"

    def test_extra_whitespace(self):
        assert normalize_attribute_name("  Motor   Power  ") == "power"

    def test_empty_string(self):
        assert normalize_attribute_name("") is None

    def test_canonical_names_exist(self):
        names = get_all_canonical_names()
        assert "power" in names
        assert "voltage" in names
        assert len(names) >= 16


# ═══════════════════════════════════════════════════════════════════════════
# 2. UNIT CONVERSION TESTS
# ═══════════════════════════════════════════════════════════════════════════

class TestUnitNormalization:
    def test_watts_to_kw(self):
        value, unit = normalize_unit("5000", "W", "power")
        assert value == 5.0
        assert unit == "kW"

    def test_kw_stays_kw(self):
        value, unit = normalize_unit("5", "kW", "power")
        assert value == 5.0
        assert unit == "kW"

    def test_mw_to_kw(self):
        value, unit = normalize_unit("2", "MW", "power")
        assert value == 2000.0
        assert unit == "kW"

    def test_hp_to_kw(self):
        value, unit = normalize_unit("10", "HP", "power")
        assert value == pytest.approx(7.457, abs=0.001)
        assert unit == "kW"

    def test_grams_to_kg(self):
        value, unit = normalize_unit("2500", "g", "weight")
        assert value == 2.5
        assert unit == "kg"

    def test_kg_stays_kg(self):
        value, unit = normalize_unit("18", "kg", "weight")
        assert value == 18.0
        assert unit == "kg"

    def test_kv_to_v(self):
        value, unit = normalize_unit("0.5", "kV", "voltage")
        assert value == 500.0
        assert unit == "V"

    def test_mv_to_v(self):
        value, unit = normalize_unit("3300", "mV", "voltage")
        assert value == pytest.approx(3.3, abs=0.001)
        assert unit == "V"

    def test_mm_stays_mm(self):
        value, unit = normalize_unit("25", "mm", "length")
        assert value == 25.0
        assert unit == "mm"

    def test_m_to_mm(self):
        value, unit = normalize_unit("1", "m", "length")
        assert value == 1000.0
        assert unit == "mm"

    def test_cm_to_mm(self):
        value, unit = normalize_unit("100", "cm", "diameter")
        assert value == 1000.0
        assert unit == "mm"

    def test_hz_stays_hz(self):
        value, unit = normalize_unit("50", "Hz", "frequency")
        assert value == 50.0
        assert unit == "Hz"

    def test_khz_to_hz(self):
        value, unit = normalize_unit("2.5", "kHz", "frequency")
        assert value == 2500.0
        assert unit == "Hz"

    def test_bar_stays_bar(self):
        value, unit = normalize_unit("10", "bar", "pressure")
        assert value == 10.0
        assert unit == "bar"

    def test_kpa_to_bar(self):
        value, unit = normalize_unit("500", "kPa", "pressure")
        assert value == 5.0
        assert unit == "bar"

    def test_mpa_to_bar(self):
        value, unit = normalize_unit("1", "MPa", "pressure")
        assert value == 10.0
        assert unit == "bar"

    def test_rpm_stays_rpm(self):
        value, unit = normalize_unit("1450", "rpm", "speed")
        assert value == 1450.0
        assert unit == "rpm"

    def test_lmin_stays(self):
        value, unit = normalize_unit("250", "L/min", "flow_rate")
        assert value == 250.0
        assert unit == "L/min"

    def test_celsius_stays(self):
        value, unit = normalize_unit("80", "°C", "temperature")
        assert value == 80.0
        assert unit == "°C"

    def test_fahrenheit_to_celsius(self):
        value, unit = normalize_unit("212", "°F", "temperature")
        assert value == pytest.approx(100.0, abs=0.01)
        assert unit == "°C"

    def test_no_unit_returns_none(self):
        value, unit = normalize_unit("100", None, "power")
        assert value is None
        assert unit is None

    def test_no_canonical_name_returns_none(self):
        value, unit = normalize_unit("100", "W", None)
        assert value is None
        assert unit is None

    def test_unsupported_unit_returns_none(self):
        value, unit = normalize_unit("100", "furlongs", "length")
        assert value is None
        assert unit is None

    def test_non_numeric_returns_none(self):
        value, unit = normalize_unit("abc", "W", "power")
        assert value is None
        assert unit is None

    def test_canonical_units(self):
        assert get_canonical_unit("power") == "kW"
        assert get_canonical_unit("voltage") == "V"
        assert get_canonical_unit("weight") == "kg"
        assert get_canonical_unit("length") == "mm"

    def test_supported_conversions(self):
        convs = get_supported_conversions()
        assert "power" in convs
        assert "W" in convs["power"]


# ═══════════════════════════════════════════════════════════════════════════
# 3. ATTRIBUTE EXTRACTION TESTS
# ═══════════════════════════════════════════════════════════════════════════

class TestAttributeExtraction:
    def test_basic_colon_format(self):
        text = "Motor Power: 5000 W"
        attrs = extract_attributes_from_text(text)
        assert len(attrs) >= 1
        attr = attrs[0]
        assert attr["name"] == "Motor Power"
        assert attr["value"] == "5000"
        assert attr["unit"] == "W"

    def test_equals_format(self):
        text = "Voltage = 220 V"
        attrs = extract_attributes_from_text(text)
        assert len(attrs) >= 1
        assert attrs[0]["value"] == "220"
        assert attrs[0]["unit"] == "V"

    def test_multiple_attributes(self):
        text = """Motor Power: 5000 W
Voltage: 220 V
Weight: 18 kg
Speed: 1450 rpm"""
        attrs = extract_attributes_from_text(text)
        assert len(attrs) == 4
        names = [a["name"] for a in attrs]
        assert "Motor Power" in names
        assert "Voltage" in names
        assert "Weight" in names
        assert "Speed" in names

    def test_decimal_values(self):
        text = "Flow Rate: 250.5 L/min"
        attrs = extract_attributes_from_text(text)
        assert len(attrs) >= 1
        assert attrs[0]["value"] == "250.5"

    def test_empty_text(self):
        assert extract_attributes_from_text("") == []
        assert extract_attributes_from_text("   ") == []

    def test_no_specs_in_text(self):
        text = "This is a description of a very nice product."
        attrs = extract_attributes_from_text(text)
        assert len(attrs) == 0

    def test_source_metadata(self):
        text = "Power: 100 W"
        attrs = extract_attributes_from_text(
            text, source_type="pdf", source_name="catalog.pdf", location="Page 3"
        )
        assert attrs[0]["source"]["source_type"] == "pdf"
        assert attrs[0]["source"]["source_name"] == "catalog.pdf"
        assert attrs[0]["source"]["location"] == "Page 3"

    def test_excel_row_extraction(self):
        row = {"Motor Power": "5000 W", "Voltage": "220", "Material": "Steel"}
        attrs = extract_attributes_from_excel_row(row, "Sheet1", 0, "test.xlsx")
        assert len(attrs) == 3

        # Motor Power should have value+unit separated
        power_attr = next(a for a in attrs if a["name"] == "Motor Power")
        assert power_attr["value"] == "5000"
        assert power_attr["unit"] == "W"

        # Material has no unit
        mat_attr = next(a for a in attrs if a["name"] == "Material")
        assert mat_attr["value"] == "Steel"
        assert mat_attr["unit"] is None


# ═══════════════════════════════════════════════════════════════════════════
# 4. PRODUCT STRUCTURING TESTS
# ═══════════════════════════════════════════════════════════════════════════

class TestProductStructuring:
    def test_structure_from_text(self):
        text = """Motor Power: 5000 W
Voltage: 220 V
Weight: 18 kg"""
        product = structure_from_text(text, "pdf", "catalog.pdf", "Page 3")

        assert product.product_id  # Should be auto-generated
        assert len(product.attributes) == 3
        assert len(product.source_documents) == 1
        assert product.source_documents[0].source_type == "pdf"

    def test_normalization_applied(self):
        text = "Motor Power: 5000 W"
        product = structure_from_text(text)

        attr = product.attributes[0]
        assert attr.name == "Motor Power"
        assert attr.normalized_name == "power"
        assert attr.value == "5000"
        assert attr.unit == "W"
        assert attr.normalized_value == 5.0
        assert attr.normalized_unit == "kW"

    def test_unknown_attribute_preserved(self):
        text = "Bearing Load: 5000 N"
        product = structure_from_text(text)

        # Should still create the attribute even without normalization
        assert len(product.attributes) >= 1
        attr = product.attributes[0]
        assert attr.normalized_name is None  # Unknown attribute

    def test_source_preservation(self):
        text = "Voltage: 380 V"
        product = structure_from_text(text, "web", "https://example.com")

        attr = product.attributes[0]
        assert attr.source.source_type == "web"
        assert attr.source.source_name == "https://example.com"
        assert attr.raw_text is not None

    def test_structure_from_pdf_extraction(self):
        extraction = {
            "source_type": "pdf",
            "filename": "catalog.pdf",
            "total_pages": 1,
            "pages": [
                {"page": 1, "text": "Power: 5 kW\nVoltage: 380 V"}
            ]
        }
        products = structure_from_extraction(extraction)
        assert len(products) == 1
        assert len(products[0].attributes) == 2

    def test_structure_from_excel_extraction(self):
        extraction = {
            "source_type": "excel",
            "filename": "products.xlsx",
            "total_sheets": 1,
            "sheets": [{
                "sheet_name": "Sheet1",
                "columns": ["Product", "Power", "Voltage"],
                "row_count": 2,
                "rows": [
                    {"Product": "Pump A", "Power": "5 kW", "Voltage": "380 V"},
                    {"Product": "Pump B", "Power": "10 kW", "Voltage": "220 V"},
                ]
            }]
        }
        products = structure_from_extraction(extraction)
        assert len(products) == 2
        assert products[0].product_name == "Pump A"
        assert products[1].product_name == "Pump B"

    def test_structure_from_web_extraction(self):
        extraction = {
            "source_type": "web",
            "url": "https://example.com",
            "title": "Industrial Pump",
            "text": "Power: 5 kW\nWeight: 25 kg",
            "content_length": 100,
        }
        products = structure_from_extraction(extraction)
        assert len(products) == 1
        assert products[0].product_name == "Industrial Pump"

    def test_empty_text(self):
        product = structure_from_text("")
        assert len(product.attributes) == 0


# ═══════════════════════════════════════════════════════════════════════════
# 5. CHROMADB + VECTOR TESTS
# ═══════════════════════════════════════════════════════════════════════════

import unittest.mock

class MockChromaCollection:
    def __init__(self, name, metadata=None):
        self.name = name
        self.metadata = metadata
        self.data = {}

    def count(self):
        return len(self.data)

    def upsert(self, ids, embeddings, documents, metadatas):
        for i, id_ in enumerate(ids):
            self.data[id_] = {
                "embedding": embeddings[i],
                "document": documents[i],
                "metadata": metadatas[i],
            }

    def query(self, query_embeddings, n_results, include):
        ids = list(self.data.keys())[:n_results]
        docs = [self.data[id_]["document"] for id_ in ids]
        metas = [self.data[id_]["metadata"] for id_ in ids]
        dists = [0.0] * len(ids)
        return {
            "ids": [ids],
            "documents": [docs],
            "metadatas": [metas],
            "distances": [dists],
        }

    def get(self, where, include=None):
        target_product_id = where.get("product_id")
        matching_ids = []
        for id_, item in self.data.items():
            if item["metadata"].get("product_id") == target_product_id:
                matching_ids.append(id_)
        return {"ids": matching_ids}

    def delete(self, ids):
        for id_ in ids:
            if id_ in self.data:
                del self.data[id_]


class MockChromaClient:
    def __init__(self, path):
        self.path = path
        self.collections = {}

    def get_or_create_collection(self, name, metadata=None):
        if name not in self.collections:
            self.collections[name] = MockChromaCollection(name, metadata)
        return self.collections[name]


class MockSentenceTransformer:
    def __init__(self, model_name):
        self.model_name = model_name

    def encode(self, sentences, convert_to_numpy=True, show_progress_bar=False):
        import numpy as np
        if isinstance(sentences, str):
            return np.zeros(384)
        else:
            return np.zeros((len(sentences), 384))


class TestVectorStore:
    """
    These tests use mocked sentence-transformers and chromadb.
    They test embedding integration and vector storage logic.
    """

    @pytest.fixture(autouse=True)
    def _setup(self):
        """Reset vector store state and apply mocks before each test."""
        # Import here to defer model loading
        from app.services import vector_store
        
        # Clear any singleton state for clean tests
        vector_store._client = None
        vector_store._collection = None

        # Setup patches
        self.chroma_patcher = unittest.mock.patch("chromadb.PersistentClient", side_effect=MockChromaClient)
        self.model_patcher = unittest.mock.patch("app.services.embedding_service._get_model", return_value=MockSentenceTransformer("all-MiniLM-L6-v2"))
        
        self.chroma_patcher.start()
        self.model_patcher.start()
        
        yield
        
        self.chroma_patcher.stop()
        self.model_patcher.stop()

    def test_index_product(self):
        from app.services.vector_store import index_product, delete_product
        product = structure_from_text(
            "Motor Power: 5000 W\nVoltage: 220 V\nWeight: 18 kg",
            "pdf", "test_catalog.pdf", "Page 1"
        )

        result = index_product(product)
        assert result["product_id"] == product.product_id
        assert result["chunks_indexed"] > 0

        # Cleanup
        delete_product(product.product_id)

    def test_semantic_search(self):
        from app.services.vector_store import index_product, search, delete_product

        # Index two different products
        pump = structure_from_text(
            "Motor Power: 5000 W\nFlow Rate: 250 L/min\nPressure: 10 bar",
            "pdf", "pump_catalog.pdf"
        )
        pump.product_name = "Centrifugal Water Pump"

        motor = structure_from_text(
            "Motor Power: 3000 W\nVoltage: 380 V\nSpeed: 1450 rpm",
            "pdf", "motor_catalog.pdf"
        )
        motor.product_name = "Industrial Electric Motor"

        index_product(pump)
        index_product(motor)

        # Search for pump-related content
        results = search("high pressure water pump", top_k=5)
        assert len(results) > 0

        # At least one result should mention pump/flow/pressure
        all_text = " ".join(r["text"].lower() for r in results)
        assert any(
            term in all_text
            for term in ["pump", "flow", "pressure", "water"]
        )

        # Cleanup
        delete_product(pump.product_id)
        delete_product(motor.product_id)

    def test_delete_product(self):
        from app.services.vector_store import index_product, delete_product, search

        product = structure_from_text(
            "Voltage: 500 V\nCurrent: 100 A",
            "pdf", "test.pdf"
        )
        product.product_name = "Test Deletion Product XYZ999"

        index_product(product)
        result = delete_product(product.product_id)
        assert result["chunks_deleted"] > 0

    def test_collection_stats(self):
        from app.services.vector_store import get_collection_stats

        stats = get_collection_stats()
        assert "collection_name" in stats
        assert "total_documents" in stats
