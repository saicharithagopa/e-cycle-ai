"""Device model catalog: look up a device's data from its model number.

The catalog is a curated, versioned starter set of well-known models, stored
in the database (see models.DeviceModel and seed.py) so a lookup is a plain
database query — no external API, no API key, and it works offline in class.
New models are added by appending one row to CATALOG below (and to the seed);
the lookup itself never changes.

Normalization: model numbers are compared after upper-casing and stripping
spaces, dashes and underscores, so "A 2442", "a2442" and "A-2442" all match.
"""

from __future__ import annotations

import re

CATALOG_VERSION = "1.0.0"

# (model_number as printed on the device, device_class, brand, display name, release year)
CATALOG: list[tuple[str, str, str, str, int]] = [
    ("A2337", "laptop", "Apple", "MacBook Air (M1, 2020)", 2020),
    ("A2338", "laptop", "Apple", 'MacBook Pro 13-inch (M1, 2020)', 2020),
    ("A2442", "laptop", "Apple", 'MacBook Pro 14-inch (2021)', 2021),
    ("XPS 13 9300", "laptop", "Dell", "Dell XPS 13 (9300, 2020)", 2020),
    ("A2172", "phone", "Apple", "iPhone 12", 2020),
    ("A2633", "phone", "Apple", "iPhone 13", 2021),
    ("SM-G991B", "phone", "Samsung", "Samsung Galaxy S21 5G", 2021),
    ("SM-G998B", "phone", "Samsung", "Samsung Galaxy S21 Ultra 5G", 2021),
    ("SM-A515F", "phone", "Samsung", "Samsung Galaxy A51", 2020),
    ("A2316", "tablet", "Apple", "iPad Air (4th generation)", 2020),
]


def normalize_model_number(raw: str) -> str:
    """Upper-case and strip spaces, dashes and underscores for matching."""
    return re.sub(r"[\s\-_]+", "", raw.strip().upper())

