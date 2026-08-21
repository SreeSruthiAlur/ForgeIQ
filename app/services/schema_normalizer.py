"""
Schema Normalization Service for ForgeIQ.

Maps variant attribute names to canonical names.
Example: "Motor Power", "Rated Power", "Power Rating" → "power"

The mapping is configurable and extensible.
Original names are NEVER destroyed — both are preserved.
"""

import re
from typing import Optional


# ── Canonical attribute name mappings ────────────────────────────────────
# Key: canonical name
# Value: set of known aliases (all lowercase for matching)

_CANONICAL_MAPPINGS: dict[str, set[str]] = {
    "power": {
        "power", "motor power", "rated power", "power rating",
        "horsepower", "output power", "input power", "shaft power",
        "nominal power", "max power", "maximum power",
    },
    "voltage": {
        "voltage", "operating voltage", "rated voltage", "supply voltage",
        "input voltage", "output voltage", "nominal voltage", "line voltage",
        "mains voltage",
    },
    "current": {
        "current", "rated current", "operating current", "input current",
        "output current", "nominal current", "full load current",
    },
    "frequency": {
        "frequency", "rated frequency", "operating frequency",
        "supply frequency", "nominal frequency",
    },
    "weight": {
        "weight", "mass", "net weight", "gross weight",
        "unit weight", "dry weight", "shipping weight",
    },
    "flow_rate": {
        "flow rate", "flow", "rated flow", "nominal flow",
        "max flow", "maximum flow", "discharge rate",
        "capacity", "pump capacity",
    },
    "pressure": {
        "pressure", "rated pressure", "operating pressure",
        "max pressure", "maximum pressure", "working pressure",
        "discharge pressure", "suction pressure",
    },
    "speed": {
        "speed", "rated speed", "motor speed", "rotational speed",
        "operating speed", "nominal speed", "shaft speed", "rpm",
    },
    "diameter": {
        "diameter", "bore diameter", "shaft diameter",
        "pipe diameter", "outer diameter", "inner diameter",
        "od", "id", "nominal diameter",
    },
    "length": {
        "length", "overall length", "total length",
    },
    "width": {
        "width", "overall width", "total width",
    },
    "height": {
        "height", "overall height", "total height",
    },
    "temperature": {
        "temperature", "operating temperature", "max temperature",
        "maximum temperature", "ambient temperature",
        "rated temperature", "working temperature",
    },
    "material": {
        "material", "body material", "casing material",
        "housing material", "impeller material", "construction material",
    },
    "model": {
        "model", "model number", "model no", "type", "part number",
        "part no", "catalog number", "item number",
    },
    "manufacturer": {
        "manufacturer", "brand", "make", "vendor", "supplier",
        "company", "produced by", "made by",
    },
}

# Build reverse lookup: alias → canonical name
_ALIAS_TO_CANONICAL: dict[str, str] = {}
for _canonical, _aliases in _CANONICAL_MAPPINGS.items():
    for _alias in _aliases:
        _ALIAS_TO_CANONICAL[_alias] = _canonical


def normalize_attribute_name(name: str) -> Optional[str]:
    """
    Map an attribute name to its canonical form.

    Args:
        name: The original attribute name (e.g. "Motor Power").

    Returns:
        The canonical name (e.g. "power"), or None if no mapping exists.
    """
    if not name:
        return None

    # Normalize: lowercase, strip extra whitespace
    cleaned = re.sub(r'\s+', ' ', name.strip().lower())
    return _ALIAS_TO_CANONICAL.get(cleaned)


def get_all_canonical_names() -> list[str]:
    """Return all supported canonical attribute names."""
    return sorted(_CANONICAL_MAPPINGS.keys())


def get_aliases_for(canonical_name: str) -> set[str]:
    """Return all known aliases for a canonical attribute name."""
    return _CANONICAL_MAPPINGS.get(canonical_name, set())
