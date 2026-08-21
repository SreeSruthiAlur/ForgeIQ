"""
Unit Normalization Service for ForgeIQ.

Deterministic unit conversion for common industrial units.
NO LLM calls — pure Python math.

Canonical units chosen:
    power       → kW
    voltage     → V
    current     → A
    weight      → kg
    length      → mm
    width       → mm
    height      → mm
    diameter    → mm
    frequency   → Hz
    pressure    → bar
    flow_rate   → L/min
    speed       → rpm
    temperature → °C

Both original and normalized values are preserved.
"""

from typing import Optional


# ── Conversion tables ────────────────────────────────────────────────────
# Each entry maps: from_unit → (to_unit, multiplier)
# Conversion: normalized_value = original_value * multiplier

_CONVERSIONS: dict[str, dict[str, tuple[str, float]]] = {
    # Power → kW
    "power": {
        "W":  ("kW", 0.001),
        "kW": ("kW", 1.0),
        "MW": ("kW", 1000.0),
        "HP": ("kW", 0.7457),
        "hp": ("kW", 0.7457),
    },
    # Voltage → V
    "voltage": {
        "mV": ("V", 0.001),
        "V":  ("V", 1.0),
        "kV": ("V", 1000.0),
    },
    # Current → A
    "current": {
        "mA": ("A", 0.001),
        "A":  ("A", 1.0),
    },
    # Weight → kg
    "weight": {
        "g":   ("kg", 0.001),
        "kg":  ("kg", 1.0),
        "lb":  ("kg", 0.4536),
        "lbs": ("kg", 0.4536),
    },
    # Length → mm
    "length": {
        "mm": ("mm", 1.0),
        "cm": ("mm", 10.0),
        "m":  ("mm", 1000.0),
        "in": ("mm", 25.4),
        "ft": ("mm", 304.8),
    },
    "width": {
        "mm": ("mm", 1.0),
        "cm": ("mm", 10.0),
        "m":  ("mm", 1000.0),
        "in": ("mm", 25.4),
        "ft": ("mm", 304.8),
    },
    "height": {
        "mm": ("mm", 1.0),
        "cm": ("mm", 10.0),
        "m":  ("mm", 1000.0),
        "in": ("mm", 25.4),
        "ft": ("mm", 304.8),
    },
    "diameter": {
        "mm": ("mm", 1.0),
        "cm": ("mm", 10.0),
        "m":  ("mm", 1000.0),
        "in": ("mm", 25.4),
        "ft": ("mm", 304.8),
    },
    # Frequency → Hz
    "frequency": {
        "Hz":  ("Hz", 1.0),
        "kHz": ("Hz", 1000.0),
        "MHz": ("Hz", 1_000_000.0),
    },
    # Pressure → bar
    "pressure": {
        "Pa":  ("bar", 0.00001),
        "kPa": ("bar", 0.01),
        "MPa": ("bar", 10.0),
        "bar": ("bar", 1.0),
        "psi": ("bar", 0.06895),
    },
    # Flow → L/min
    "flow_rate": {
        "L/min": ("L/min", 1.0),
        "L/s":   ("L/min", 60.0),
        "m3/h":  ("L/min", 16.6667),
        "GPM":   ("L/min", 3.7854),
    },
    # Speed → rpm
    "speed": {
        "rpm": ("rpm", 1.0),
        "RPM": ("rpm", 1.0),
    },
    # Temperature → °C  (special: not a simple multiplier)
    "temperature": {
        "°C": ("°C", None),
        "C":  ("°C", None),
        "°F": ("°C", None),
        "F":  ("°C", None),
        "K":  ("°C", None),
    },
}


def normalize_unit(
    value: str,
    unit: Optional[str],
    canonical_attr_name: Optional[str],
) -> tuple[Optional[float], Optional[str]]:
    """
    Convert a value+unit to the canonical unit for the given attribute.

    Args:
        value: The numeric value as a string.
        unit: The original unit string (may be None).
        canonical_attr_name: The canonical attribute name (e.g. "power").

    Returns:
        (normalized_value, normalized_unit) or (None, None) if conversion
        is not possible.
    """
    if not canonical_attr_name or not unit:
        return None, None

    try:
        numeric_value = float(value)
    except (ValueError, TypeError):
        return None, None

    conversion_table = _CONVERSIONS.get(canonical_attr_name)
    if not conversion_table:
        return None, None

    conversion = conversion_table.get(unit)
    if not conversion:
        return None, None

    target_unit, multiplier = conversion

    # Special handling for temperature
    if canonical_attr_name == "temperature":
        converted = _convert_temperature(numeric_value, unit)
        if converted is not None:
            return round(converted, 4), "°C"
        return None, None

    if multiplier is not None:
        normalized = round(numeric_value * multiplier, 4)
        return normalized, target_unit

    return None, None


def _convert_temperature(value: float, from_unit: str) -> Optional[float]:
    """Convert temperature to °C."""
    if from_unit in ("°C", "C"):
        return value
    elif from_unit in ("°F", "F"):
        return (value - 32) * 5 / 9
    elif from_unit == "K":
        return value - 273.15
    return None


def get_canonical_unit(canonical_attr_name: str) -> Optional[str]:
    """Return the canonical unit for a given attribute type."""
    _CANONICAL_UNITS = {
        "power": "kW",
        "voltage": "V",
        "current": "A",
        "weight": "kg",
        "length": "mm",
        "width": "mm",
        "height": "mm",
        "diameter": "mm",
        "frequency": "Hz",
        "pressure": "bar",
        "flow_rate": "L/min",
        "speed": "rpm",
        "temperature": "°C",
    }
    return _CANONICAL_UNITS.get(canonical_attr_name)


def get_supported_conversions() -> dict[str, list[str]]:
    """Return all supported attribute types and their convertible units."""
    return {
        attr: list(units.keys())
        for attr, units in _CONVERSIONS.items()
    }
