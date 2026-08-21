"""
Rule-based attribute extractor for industrial product specifications.

Extracts key-value pairs from raw text using conservative regex patterns.
Designed for common industrial spec formats like:
    Motor Power: 5000 W
    Voltage = 220 V
    Weight: 18 kg

Does NOT use LLM. Deterministic only.
"""

import re
from typing import Optional


# Common industrial units (used to validate extracted units)
_KNOWN_UNITS = {
    # Power
    "W", "kW", "MW", "HP", "hp",
    # Voltage
    "mV", "V", "kV",
    # Current
    "mA", "A",
    # Mass
    "g", "kg", "lb", "lbs",
    # Length
    "mm", "cm", "m", "in", "ft",
    # Frequency
    "Hz", "kHz", "MHz",
    # Pressure
    "Pa", "kPa", "MPa", "bar", "psi",
    # Flow
    "L/min", "L/s", "m3/h", "GPM",
    # Speed
    "rpm", "RPM",
    # Temperature
    "°C", "C", "°F", "F", "K",
    # Misc
    "dB", "dBA", "Nm", "%",
    # Force
    "N", "kN",
}

# Units that contain special chars — need to be tried first in regex
_COMPOUND_UNITS = sorted(
    [u for u in _KNOWN_UNITS if "/" in u or "°" in u or len(u) > 2],
    key=len, reverse=True
)

# Build a regex pattern that matches known units
_unit_alts = "|".join(re.escape(u) for u in _COMPOUND_UNITS)
_unit_alts += "|" + "|".join(
    re.escape(u) for u in sorted(
        _KNOWN_UNITS - set(_COMPOUND_UNITS), key=len, reverse=True
    )
)

# Pattern: "Attribute Name" : / = "numeric value" "unit"
# Captures: (attr_name, value, unit)
_SPEC_PATTERN = re.compile(
    r'^\s*'
    r'([A-Za-z][A-Za-z0-9 /()_-]{1,50}?)'
    r'\s*[:=]\s*'
    r'([+-]?\d+(?:\.\d+)?)'
    r'\s*'
    r'(' + _unit_alts + r')?'
    r'\s*$',
    re.MULTILINE
)


def extract_attributes_from_text(
    text: str,
    source_type: str = "text",
    source_name: str = "unknown",
    location: Optional[str] = None,
) -> list[dict]:
    """
    Extract product attributes from raw text using regex patterns.

    Returns a list of dicts with keys:
        name, value, unit, source_type, source_name, location,
        extraction_method, raw_text
    """
    if not text or not text.strip():
        return []

    attributes = []
    for match in _SPEC_PATTERN.finditer(text):
        attr_name = match.group(1).strip()
        value = match.group(2)
        unit = match.group(3) if match.group(3) else None

        # Skip very generic single-word matches that are unlikely to be attrs
        if len(attr_name) < 2:
            continue

        attributes.append({
            "name": attr_name,
            "value": value,
            "unit": unit,
            "source": {
                "source_type": source_type,
                "source_name": source_name,
                "location": location,
            },
            "extraction_method": "text",
            "raw_text": match.group(0).strip(),
        })

    return attributes


def extract_attributes_from_excel_row(
    row: dict,
    sheet_name: str,
    row_index: int,
    source_name: str = "unknown",
) -> list[dict]:
    """
    Convert an Excel row (dict of column->value) into product attributes.

    Uses column names as attribute names.
    Attempts to separate numeric values from units if present.
    """
    attributes = []
    for col_name, cell_value in row.items():
        if cell_value is None:
            continue

        str_val = str(cell_value).strip()
        if not str_val:
            continue

        # Try to parse "123.45 kW" style cell values
        value, unit = _parse_value_unit(str_val)

        attributes.append({
            "name": col_name,
            "value": value,
            "unit": unit,
            "source": {
                "source_type": "excel",
                "source_name": source_name,
                "location": f"{sheet_name}/Row{row_index + 1}",
            },
            "extraction_method": "column_mapping",
            "raw_text": f"{col_name}: {str_val}",
        })

    return attributes


def _parse_value_unit(text: str) -> tuple[str, Optional[str]]:
    """Attempt to split a cell value into (value, unit). Returns (original, None) if not numeric."""
    pattern = re.compile(
        r'^([+-]?\d+(?:\.\d+)?)\s*(' + _unit_alts + r')$'
    )
    m = pattern.match(text.strip())
    if m:
        return m.group(1), m.group(2)
    return text, None
