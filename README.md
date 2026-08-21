# ForgeIQ — Multi-Agent Product Intelligence Platform

> **Stage 5: Complete LangGraph Orchestration & Next.js Dashboard UI**

Industrial manufacturers have product information scattered across PDF catalogs, Excel sheets, company websites, technical manuals, and product images. **ForgeIQ** combines these sources into structured, commerce-ready product records using a LangGraph workflow, unit normalizers, and RAG + Gemini 2.5 Flash.

---

## Project Structure

```
forge/
├── app/
│   ├── __init__.py
│   ├── main.py                         # FastAPI entry point (v0.2.0)
│   ├── api/
│   │   ├── __init__.py
│   │   ├── routes.py                   # Stage 1: Extraction endpoints
│   │   ├── product_routes.py           # Stage 2: Product structuring
│   │   ├── vector_routes.py            # Stage 2: Vector index + search
│   │   └── workflow_routes.py          # Stage 4: LangGraph pipeline entrypoint API
│   ├── extractors/
│   │   ├── __init__.py
│   │   ├── pdf_extractor.py            # PDF → text (PyMuPDF)
│   │   ├── excel_extractor.py          # Excel → structured rows (Pandas)
│   │   ├── web_extractor.py            # URL → visible text (BeautifulSoup)
│   │   └── image_extractor.py          # Image → OCR text (Tesseract)
│   ├── models/
│   │   ├── __init__.py
│   │   └── product.py                  # Canonical Pydantic models
│   ├── services/
│   │   ├── __init__.py
│   │   ├── attribute_extractor.py      # Regex-based spec extraction
│   │   ├── schema_normalizer.py        # Attribute name normalization
│   │   ├── unit_normalizer.py          # Unit conversion (W→kW, lb→kg)
│   │   ├── product_structurer.py       # Deterministic structuring pipeline
│   │   ├── embedding_service.py        # Sentence Transformers wrapper
│   │   ├── intelligence_agent.py       # Stage 3: AI RAG & Gemini 2.5 Flash
│   │   ├── vector_store.py             # ChromaDB wrapper
│   │   └── orchestrator.py             # Stage 4: LangGraph Orchestrator state graph
│   └── utils/
│       └── __init__.py
├── data/
│   └── chroma/                         # ChromaDB persistent storage (gitignored)
├── frontend/                           # Stage 5: Next.js UI dashboard
│   ├── package.json
│   ├── next.config.ts                  # Configuration with API proxy rewrites
│   ├── postcss.config.mjs
│   └── src/
│       └── app/
│           ├── layout.tsx              # Base styling and layout
│           ├── globals.css             # Tailwind v4 directives
│           └── page.tsx                # Dashboard upload and result panels
├── uploads/                            # File upload directory
├── tests/
│   ├── __init__.py
│   ├── test_api.py                     # Stage 1: extraction endpoint tests
│   ├── test_stage2.py                  # Stage 2: unit normalization tests
│   ├── test_stage3.py                  # Stage 3: AI enrichment mock tests
│   ├── test_stage4.py                  # Stage 4: Orchestrator integration tests
│   └── test_live.py                    # Live integration test script
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

---

## Local Setup & Installation

Follow these instructions to set up the complete ForgeIQ environment (FastAPI Backend + Next.js Frontend) on your local machine.

### Prerequisites

* **Python 3.12** (Recommended stable version)
* **Node.js 18.0+** and **npm**
* **Tesseract OCR** (optional, for image extraction)
  * Download: [Tesseract GitHub](https://github.com/tesseract-ocr/tesseract)
  * Ensure the `tesseract` binary is added to your system's `PATH`.

### 1. Backend Setup

From the root project folder:

```powershell
# Create a virtual environment using Python 3.12
py -3.12 -m venv .venv

# Activate the virtual environment
# Windows (PowerShell):
.venv\Scripts\Activate.ps1
# Windows (CMD):
.venv\Scripts\activate.bat
# Linux/macOS:
source .venv/bin/activate

# Install dependencies (FastAPI, LangGraph, ChromaDB, Sentence-Transformers, PyMuPDF, Pandas)
pip install -r requirements.txt

# Copy the environment example to configure credentials
copy .env.example .env
```

Open the newly created `.env` file and enter your Gemini API credential:
```env
GEMINI_API_KEY=your-actual-api-key-here
```

### 2. Frontend Setup

In a new terminal window, navigate to the frontend folder:

```bash
# Navigate to frontend folder
cd frontend

# Install package dependencies (Next.js 16, React 19, Tailwind v4, Lucide Icons)
npm install
```

---

## Running the Application

### 1. Launch FastAPI Backend

With your `.venv` activated in the root directory:

```bash
uvicorn app.main:app --reload --port 8000
```
* **API base URL:** http://127.0.0.1:8000
* **Interactive swagger documentation:** http://127.0.0.1:8000/docs

### 2. Launch Next.js Frontend

In your frontend folder terminal:

```bash
npm run dev
```
* **Frontend Web Dashboard:** http://localhost:3050

---

## API Endpoints

### Status

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/` | API status and version |
| GET | `/health` | Health check |

### Document Processing Pipeline (Stage 4)

| Method | Endpoint | Input | Description |
|--------|----------|-------|-------------|
| POST | `/api/v1/process-document` | File (Multipart) | Upload document (PDF, Excel, Image) and run complete LangGraph workflow |

### Stage 1 & 2 Abstractions (Lower-level)

| Method | Endpoint | Input | Description |
|--------|----------|-------|-------------|
| POST | `/extract/pdf` | PDF file | Raw text extraction from pages |
| POST | `/extract/excel` | .xlsx file | Raw rows & sheets extraction |
| POST | `/extract/image` | Image file | OCR text extraction |
| POST | `/products/structure` | JSON `{text}` | Apply unit/schema normalizers |
| POST | `/vector/search` | JSON `{query}` | RAG retrieval from ChromaDB |

---

## Running Tests

All tests are mock-based or local in-memory, running offline without external model API charges.

```powershell
# Run the complete test suite (Stage 1, 2, 3, and 4)
.venv\Scripts\pytest

# Run Stage 4 Orchestrator tests only
.venv\Scripts\pytest tests/test_stage4.py -v
```

---

## Current Inconsistencies & Known Issues

During our Stage 5 codebase review and audit, we identified several architectural inconsistencies, gaps, and technical debt items that developers should note:

### 1. Missing Backend CORS Configuration
* **Issue:** The FastAPI server in `app/main.py` does not import or apply `CORSMiddleware`.
* **Implication:** Direct client-side requests from the browser (e.g. running on `localhost:3000`) to the backend at `localhost:8000` will be blocked by the browser CORS policy.
* **Mitigation:** We configured a reverse-proxy rewrite inside `frontend/next.config.ts`. All API calls are routed relatively to `/api/v1/*` through Next.js server-side Turbopack proxy, resolving CORS without modifying Python files. However, future client integrations (e.g., mobile apps) will require CORS middleware configuration on the FastAPI side.

### 2. Hardcoded Model Parameters
* **Issue:** Embedding and AI Generation model identifiers are hardcoded:
  * `all-MiniLM-L6-v2` is hardcoded inside `app/services/embedding_service.py`.
  * `gemini-2.5-flash` is hardcoded inside `app/services/intelligence_agent.py`.
* **Implication:** Changing the model provider, context window limits, or migrating to offline local LLMs requires inline code alterations rather than standard configuration variables in `.env`.

### 3. Hardcoded ChromaDB Path
* **Issue:** The ChromaDB database directory path (`data/chroma`) is hardcoded relative to file locations in `app/services/vector_store.py`.
* **Implication:** Relocating data indexes or running multiple testing/production instances sharing different vector volumes is difficult. This should be exposed as an environment variable in `.env`.

### 4. Stateless Ingestion Lifecycle
* **Issue:** The document ingestion pipeline does not write structured product profiles to a persistent relational SQL database (e.g., Oracle DB or SQLite). 
* **Implication:** Structured and enriched `Product` models are returned immediately to the frontend and lost from backend memory. Only text fragments indexed for retrieval remain in ChromaDB.

### 5. Synchronous / Blocking File Processing
* **Issue:** PDF text extraction (via `PyMuPDF`) and OCR rendering are executed synchronously.
* **Implication:** If a user uploads a large multi-page catalog, the FastAPI event loop blocks. Large files should be processed asynchronously using a queue manager (e.g., Celery, Redis) or event notifications.

### 6. Visual Timer Simulation on Frontend
* **Issue:** The Next.js dashboard uses simulated setTimeout delays (1.2s, 2.8s, 4.5s) to animate the stepper stages while the upload request is in-flight.
* **Implication:** While visually smooth, it does not reflect the exact progression status of the LangGraph orchestrator. Long-running document processes might finish before or after the timers complete.

---

## Roadmap

| Stage | Focus | Status |
|-------|-------|--------|
| 1 | Multi-source data extraction (PDF, Excel, Web, OCR) | ✅ Complete |
| 2 | Structuring + unit/schema normalization + ChromaDB | ✅ Complete |
| 3 | AI RAG Enrichment (Gemini 2.5 Flash + Vector Search) | ✅ Complete |
| 4 | LangGraph Orchestrator State Graph & endpoint | ✅ Complete |
| 5 | Interactive Next.js Dashboard UI | ✅ Complete |
| 6 | Database Persistence & Team Deployment | 🚀 Planned |

---

## License

Hackathon project — ForgeIQ
