"""Live integration test — hits the running FastAPI server at localhost:8000."""
import io, json, sys
import requests as req
import fitz
import pandas as pd
from PIL import Image

BASE = "http://127.0.0.1:8000"
results = []

def report(name, ok, detail=""):
    status = "PASS" if ok else "FAIL"
    results.append((name, status))
    print(f"[{status}] {name}" + (f" — {detail}" if detail else ""))

# ── 1. PDF endpoint ──────────────────────────────────────────────────────
print("\n=== PDF Extraction ===")
doc = fitz.open()
page = doc.new_page()
page.insert_text((72, 72), "Industrial Bearing Catalog\nModel: XJ-500\nTorque: 120 Nm")
pdf_bytes = doc.tobytes()
doc.close()

r = req.post(f"{BASE}/extract/pdf", files={"file": ("catalog.pdf", io.BytesIO(pdf_bytes), "application/pdf")})
report("POST /extract/pdf", r.status_code == 200, f"status={r.status_code}")
if r.status_code == 200:
    d = r.json()
    report("  source_type=pdf", d["source_type"] == "pdf")
    report("  has pages", len(d["pages"]) > 0)
    report("  text contains 'XJ-500'", "XJ-500" in d["pages"][0]["text"])
    print(f"  Response preview: {json.dumps(d, indent=2)[:500]}")

# ── 2. Excel endpoint ───────────────────────────────────────────────────
print("\n=== Excel Extraction ===")
df = pd.DataFrame({
    "PartNumber": ["XJ-500", "XJ-600", "XJ-700"],
    "Material": ["Steel", "Titanium", "Aluminum"],
    "Price_USD": [125.50, 340.00, 89.99],
})
buf = io.BytesIO()
df.to_excel(buf, index=False, engine="openpyxl")
buf.seek(0)

r = req.post(f"{BASE}/extract/excel", files={"file": ("parts.xlsx", buf, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")})
report("POST /extract/excel", r.status_code == 200, f"status={r.status_code}")
if r.status_code == 200:
    d = r.json()
    report("  source_type=excel", d["source_type"] == "excel")
    report("  has 3 rows", d["sheets"][0]["row_count"] == 3)
    report("  columns correct", d["sheets"][0]["columns"] == ["PartNumber", "Material", "Price_USD"])
    print(f"  Response preview: {json.dumps(d, indent=2)[:500]}")

# ── 3. Web endpoint ─────────────────────────────────────────────────────
print("\n=== Web Extraction ===")
r = req.post(f"{BASE}/extract/web", json={"url": "https://httpbin.org/html"})
report("POST /extract/web", r.status_code == 200, f"status={r.status_code}")
if r.status_code == 200:
    d = r.json()
    report("  source_type=web", d["source_type"] == "web")
    report("  has text", len(d["text"]) > 0)
    print(f"  Title: {d.get('title')}")
    print(f"  Text length: {d['content_length']} chars")

# ── 4. Image endpoint ───────────────────────────────────────────────────
print("\n=== Image OCR ===")
img = Image.new("RGB", (200, 50), color="white")
buf = io.BytesIO()
img.save(buf, format="PNG")
buf.seek(0)

r = req.post(f"{BASE}/extract/image", files={"file": ("test.png", buf, "image/png")})
if r.status_code == 200:
    d = r.json()
    report("POST /extract/image", True, "Tesseract available")
    report("  source_type=image", d["source_type"] == "image")
    report("  has ocr_engine", d["ocr_engine"] == "tesseract")
elif r.status_code == 501:
    report("POST /extract/image", True, "501 — Tesseract not installed (expected on this system)")
else:
    report("POST /extract/image", False, f"Unexpected status={r.status_code}")

# ── Summary ──────────────────────────────────────────────────────────────
print("\n" + "=" * 50)
passed = sum(1 for _, s in results if s == "PASS")
failed = sum(1 for _, s in results if s == "FAIL")
print(f"RESULTS: {passed} passed, {failed} failed out of {len(results)} checks")
if failed:
    sys.exit(1)
