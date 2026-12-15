"""Fair-value estimation for a used device.

Rule-based, not machine learning — and the product says so. Base prices are
typical private-sale prices (good condition, base configuration) from
December 2026 used-market data: Swappa average sale prices (iPhone 12
~$170, iPhone 13 ~$240), marketplace listings for the 2021 MacBook Pro 14
(~$600-$950, base config ~$700), and buyback guides for the rest. The
estimate then adjusts that base for THIS unit: its age relative to the
model's age, its condition, whether it powers on, battery health, water
damage, and reported symptoms. The result is rounded to the nearest $5
with a +/-15% fair range. It is an estimate, not a buy-back offer.
"""

from __future__ import annotations

MARKET_YEAR = 2026
MARKET_AS_OF = "December 2026"
VALUE_NOTE = (
    "Fair-value estimate only — typical private-sale price in good working "
    "order, based on December 2026 used-market data. Not a buy-back offer."
)

# Typical used-market price (USD) for the model in good condition, base
# configuration. Keys are normalized model numbers (see catalog.normalize).
BASE_PRICES: dict[str, float] = {
    "A2337": 400.0,    # MacBook Air (M1, 2020)
    "A2338": 500.0,    # MacBook Pro 13-inch (M1, 2020)
    "A2442": 700.0,    # MacBook Pro 14-inch (2021)
    "XPS139300": 350.0,  # Dell XPS 13 (9300, 2020)
    "A2172": 170.0,    # iPhone 12
    "A2633": 240.0,    # iPhone 13
    "SMG991B": 150.0,  # Samsung Galaxy S21 5G
    "SMG998B": 250.0,  # Samsung Galaxy S21 Ultra 5G
    "SMA515F": 80.0,   # Samsung Galaxy A51
    "A2316": 280.0,    # iPad Air (4th generation)
}

# Fallback for a model that is not in the catalog: typical used price for
# the device class in good condition.
CATEGORY_BASE: dict[str, float] = {
    "laptop": 400.0,
    "phone": 150.0,
    "tablet": 200.0,
    "charger": 10.0,
    "battery": 5.0,
}

CONDITION_FACTOR: dict[str, float] = {
    "good": 1.0,
    "minor cosmetic damage": 0.85,
    "major damage": 0.5,
}

SYMPTOM_FACTOR: dict[str, float] = {
    "cracked screen": 0.75,
    "won't charge": 0.9,
    "battery drains fast": 0.95,
    "slow performance": 0.95,
    "keyboard or buttons faulty": 0.9,
}

RANGE_FRACTION = 0.15


def _round5(amount: float) -> int:
    """Round to the nearest $5, never below $0."""
    return max(0, int(round(amount / 5.0) * 5))


def estimate_value(
    device_class: str,
    model_key: str | None = None,
    release_year: int | None = None,
    age_years: int = 0,
    powers_on: bool = True,
    condition: str = "good",
    battery_health: int | None = None,
    water_damage: bool = False,
    symptoms: list[str] | None = None,
) -> dict:
    """Estimate a fair resale value (USD) for one used device.

    The base price is the model's typical used price today; the age factor
    then adjusts for how old THIS unit is compared with the model's age
    (a newer unit than typical is worth a little more, an older one less).
    """
    base = BASE_PRICES.get(model_key) if model_key else None
    if base is None:
        base = CATEGORY_BASE.get(device_class, 100.0)

    model_age = (MARKET_YEAR - release_year) if release_year else 3
    age_factor = 0.92 ** (age_years - model_age)
    age_factor = min(1.25, max(0.2, age_factor))

    condition_factor = CONDITION_FACTOR.get(condition.strip().lower(), 1.0)
    power_factor = 1.0 if powers_on else 0.5
    if battery_health is None:
        battery_factor = 1.0
    elif battery_health < 50:
        battery_factor = 0.85
    elif battery_health < 80:
        battery_factor = 0.95
    else:
        battery_factor = 1.0
    water_factor = 0.6 if water_damage else 1.0
    symptom_factor = 1.0
    for symptom in symptoms or []:
        symptom_factor *= SYMPTOM_FACTOR.get(symptom.strip().lower(), 1.0)

    value = (
        base
        * age_factor
        * condition_factor
        * power_factor
        * battery_factor
        * water_factor
        * symptom_factor
    )
    value_usd = _round5(value)
    return {
        "value_usd": value_usd,
        "low_usd": _round5(value_usd * (1 - RANGE_FRACTION)),
        "high_usd": _round5(value_usd * (1 + RANGE_FRACTION)),
        "base_usd": base,
        "factors": {
            "age": round(age_factor, 3),
            "condition": condition_factor,
            "powers_on": power_factor,
            "battery": battery_factor,
            "water_damage": water_factor,
            "symptoms": round(symptom_factor, 3),
        },
        "note": VALUE_NOTE,
    }
