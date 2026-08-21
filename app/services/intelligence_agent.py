"""
Intelligence Agent Service for ForgeIQ Stage 3.

Uses RAG (retrieval-augmented generation) and Gemini 2.5 Flash
to detect missing product attributes, search the vector store for evidence,
and deduce missing values with confidence scores.
"""

import logging
import os
from typing import Optional, List

from google import genai
from pydantic import BaseModel, Field

from app.models.product import Product, ProductAttribute, AttributeSource
from app.services.schema_normalizer import get_all_canonical_names
from app.services.unit_normalizer import normalize_unit
from app.services.vector_store import search

logger = logging.getLogger(__name__)


class EnrichmentResponse(BaseModel):
    """Structured response schema from Gemini for product attribute enrichment."""
    value: str = Field(
        description="The deduced value for the attribute (e.g. '220', 'Centrifugal Pump', 'Steel'). Return 'N/A' if not found."
    )
    unit: Optional[str] = Field(
        default=None,
        description="The unit of measurement associated with the value (e.g. 'V', 'kW', 'kg'), or None if not applicable."
    )
    confidence_score: float = Field(
        description="Confidence score (0.0 to 100.0) for the deduction."
    )
    evidence_quote: str = Field(
        description="Exact quote of evidence from the context, or empty string if not found."
    )


class EnrichmentService:
    """Service to enrich product profiles with missing attributes using Gemini 2.5 Flash."""

    def __init__(self, api_key: Optional[str] = None):
        self._api_key = api_key
        self._client = None

    def _get_client(self) -> genai.Client:
        """Lazily initialize and return the google-genai Client."""
        if self._client is None:
            # Ensure environment variables are loaded
            from dotenv import load_dotenv
            load_dotenv()
            
            api_key = self._api_key or os.getenv("GEMINI_API_KEY")
            if not api_key:
                logger.warning("GEMINI_API_KEY not found in environment. Gemini calls may fail.")
            
            # genai.Client picks up GEMINI_API_KEY from env automatically if api_key is None
            self._client = genai.Client(api_key=api_key)
        return self._client

    def detect_missing_attributes(self, product: Product) -> List[str]:
        """
        Identify which canonical attributes are missing from the product.
        
        An attribute is missing if it is not present in product.attributes with a non-empty value.
        """
        canonical_names = get_all_canonical_names()
        
        # Build set of canonical attributes that are already present
        present_canonical = set()
        for attr in product.attributes:
            if attr.normalized_name and attr.value and attr.value.strip():
                present_canonical.add(attr.normalized_name)
        
        # If manufacturer or model top-level fields are set, treat them as present
        if product.manufacturer and product.manufacturer.strip():
            present_canonical.add("manufacturer")
        if product.model and product.model.strip():
            present_canonical.add("model")
            
        missing = [name for name in canonical_names if name not in present_canonical]
        return missing

    def enrich_product(self, product: Product, confidence_threshold: float = 50.0) -> Product:
        """
        Perform RAG + AI enrichment workflow on a product.
        
        1. Detect missing attributes.
        2. Query ChromaDB vector store for evidence.
        3. Use Gemini 2.5 Flash with structured schema to deduce values.
        4. Append valid deductions to product.attributes and update top-level fields.
        """
        missing_attrs = self.detect_missing_attributes(product)
        if not missing_attrs:
            logger.info(f"Product {product.product_id} has no missing canonical attributes.")
            return product

        client = self._get_client()
        
        # Base product details for search and prompt context
        product_identifiers = [product.manufacturer, product.model, product.product_name]
        product_context_str = " ".join([ident for ident in product_identifiers if ident])

        for attr_name in missing_attrs:
            friendly_name = attr_name.replace("_", " ")
            
            # Step 2: Context Retrieval
            # Search with product details + attribute name
            query = f"{product_context_str} {friendly_name}".strip()
            results = search(query, top_k=5)
            
            # Fallback search with just product name/model if query returned nothing
            if not results and product_context_str:
                results = search(product_context_str, top_k=5)
                
            if not results:
                logger.debug(f"No context found in vector store for attribute '{attr_name}'")
                continue

            # Format chunks for model context
            context_text = "\n---\n".join([r["text"] for r in results])

            # Step 3: AI Generation Prompt
            prompt = f"""You are an expert product intelligence system.
Your task is to deduce the value for the missing product attribute '{friendly_name}' based on the provided document context.

Product Information:
- Name: {product.product_name or 'Unknown'}
- Model: {product.model or 'Unknown'}
- Manufacturer: {product.manufacturer or 'Unknown'}

Document Context:
{context_text}

Please extract or deduce the value for '{friendly_name}'.
- The value must be factual and directly supported by the context.
- Provide a confidence score (0.0 to 100.0) indicating how certain you are of this deduction.
- Include the exact quote of the evidence used from the context.
- If the attribute cannot be found or deduced from the context, return 'N/A' for the value, a confidence_score of 0.0, and an empty string for the evidence_quote.
"""

            try:
                # Step 4: Call Gemini 2.5 Flash with Structured Output
                response = client.models.generate_content(
                    model="gemini-2.5-flash",
                    contents=prompt,
                    config={
                        "response_mime_type": "application/json",
                        "response_schema": EnrichmentResponse,
                    }
                )
                
                res: EnrichmentResponse = response.parsed
                if not res or res.value == "N/A" or res.confidence_score < confidence_threshold:
                    continue

                # Step 5: Product Update
                # Run unit normalization on deduced value & unit
                normalized_value, normalized_unit = normalize_unit(res.value, res.unit, attr_name)

                new_attr = ProductAttribute(
                    name=friendly_name.title(),
                    normalized_name=attr_name,
                    value=res.value,
                    unit=res.unit,
                    normalized_value=normalized_value,
                    normalized_unit=normalized_unit,
                    source=AttributeSource(
                        source_type="ai_enrichment",
                        source_name="gemini-2.5-flash",
                        location=None
                    ),
                    extraction_method="ai_enrichment",
                    raw_text=res.evidence_quote,
                    confidence_score=res.confidence_score
                )
                
                product.attributes.append(new_attr)
                logger.info(
                    f"Successfully enriched attribute '{attr_name}' for product {product.product_id} "
                    f"(value: {res.value}, confidence: {res.confidence_score}%)"
                )

                # Update top-level fields if appropriate
                if attr_name == "manufacturer" and (not product.manufacturer):
                    product.manufacturer = res.value
                elif attr_name == "model" and (not product.model):
                    product.model = res.value

            except Exception as e:
                logger.error(f"Failed to enrich attribute '{attr_name}' for product {product.product_id}: {e}")

        # Also check top-level fields not covered by canonical attributes (e.g. product_name, category)
        # Note: product_name isn't canonical. Let's do product_name and category separately.
        other_missing = []
        if not product.product_name or not product.product_name.strip():
            other_missing.append("product_name")
        if not product.category or not product.category.strip():
            other_missing.append("category")

        for field_name in other_missing:
            friendly_name = field_name.replace("_", " ")
            query = f"{product_context_str} {friendly_name}".strip() if product_context_str else friendly_name
            results = search(query, top_k=5)
            
            if not results and product_context_str:
                results = search(product_context_str, top_k=5)
                
            if not results:
                continue

            context_text = "\n---\n".join([r["text"] for r in results])
            prompt = f"""You are an expert product intelligence system.
Your task is to deduce the value for the missing product field '{friendly_name}' based on the provided document context.

Product Information:
- Model: {product.model or 'Unknown'}
- Manufacturer: {product.manufacturer or 'Unknown'}

Document Context:
{context_text}

Please extract or deduce the value for '{friendly_name}'.
- The value must be factual and directly supported by the context.
- Provide a confidence score (0.0 to 100.0) indicating how certain you are of this deduction.
- Include the exact quote of the evidence used from the context.
- If the field cannot be found or deduced from the context, return 'N/A' for the value, a confidence_score of 0.0, and an empty string for the evidence_quote.
"""
            try:
                response = client.models.generate_content(
                    model="gemini-2.5-flash",
                    contents=prompt,
                    config={
                        "response_mime_type": "application/json",
                        "response_schema": EnrichmentResponse,
                    }
                )
                res: EnrichmentResponse = response.parsed
                if res and res.value != "N/A" and res.confidence_score >= confidence_threshold:
                    if field_name == "product_name":
                        product.product_name = res.value
                    elif field_name == "category":
                        product.category = res.value
                    logger.info(
                        f"Successfully enriched top-level field '{field_name}' for product {product.product_id} "
                        f"(value: {res.value}, confidence: {res.confidence_score}%)"
                    )
            except Exception as e:
                logger.error(f"Failed to enrich field '{field_name}' for product {product.product_id}: {e}")

        return product
