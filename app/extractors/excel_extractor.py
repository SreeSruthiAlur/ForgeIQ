"""
Excel extractor using Pandas.

Reads all sheets from an .xlsx file and returns sheet names,
column headers, and row data in a JSON-serializable format.
"""

import io
import math

import pandas as pd


def _sanitize_value(val):
    """Convert a single value to a JSON-safe representation."""
    if val is None:
        return None
    if isinstance(val, float) and (math.isnan(val) or math.isinf(val)):
        return None
    return val


def extract_excel(file_bytes: bytes, filename: str) -> dict:
    """
    Extract structured data from an Excel (.xlsx) byte stream.

    Args:
        file_bytes: Raw bytes of the uploaded Excel file.
        filename: Original filename for metadata.

    Returns:
        Dict with source_type, filename, sheet count, and per-sheet data
        including column names and rows.
    """
    excel_file = io.BytesIO(file_bytes)
    xls = pd.ExcelFile(excel_file, engine="openpyxl")

    sheets = []
    for sheet_name in xls.sheet_names:
        df = xls.parse(sheet_name)

        # Convert column names to strings for JSON safety
        columns = [str(c) for c in df.columns.tolist()]

        # Convert rows: each row is a dict keyed by column name
        rows = []
        for _, row in df.iterrows():
            rows.append({
                str(k): _sanitize_value(v) for k, v in row.to_dict().items()
            })

        sheets.append({
            "sheet_name": sheet_name,
            "columns": columns,
            "row_count": len(rows),
            "rows": rows,
        })

    return {
        "source_type": "excel",
        "filename": filename,
        "total_sheets": len(sheets),
        "sheets": sheets,
    }
