"""
ForgeIQ — Multi-Agent Product Intelligence Platform for Industrial Commerce.

Stage 1: Foundation + Multi-Source Data Extraction
Stage 2: Structuring + Normalization + Vector Retrieval
"""

from fastapi import FastAPI
from dotenv import load_dotenv

from app.api.routes import router as extraction_router
from app.api.product_routes import router as product_router
from app.api.vector_routes import router as vector_router
from app.api.workflow_routes import router as workflow_router

load_dotenv()

app = FastAPI(
    title="ForgeIQ",
    description=(
        "Multi-Agent Product Intelligence Platform for Industrial Commerce. "
        "Stage 1: Multi-source data extraction. "
        "Stage 2: Product structuring, normalization, and vector retrieval."
    ),
    version="0.2.0",
)

# Stage 1 routes
app.include_router(extraction_router)

# Stage 2 routes
app.include_router(product_router)
app.include_router(vector_router)

# Stage 4 routes
app.include_router(workflow_router)


@app.get("/", tags=["status"])
async def root():
    """API status endpoint."""
    return {
        "application": "ForgeIQ",
        "stage": 2,
        "status": "running",
        "description": "Multi-Agent Product Intelligence Platform — Stage 2: Structuring + Normalization + Vector Retrieval",
    }


@app.get("/health", tags=["status"])
async def health_check():
    """Simple health check."""
    return {"status": "healthy"}
