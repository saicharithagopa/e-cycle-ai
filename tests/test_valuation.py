"""Tests for the fair-value estimator (unit tests + API integration)."""

from __future__ import annotations

import io

from PIL import Image

from e_cycle_ai.valuation import estimate_value


def _png_bytes(color: str = "red") -> bytes:
    img = Image.new("RGB", (64, 64), color=color)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def _analyze(client, **overrides):
    data = {
        "age_years": "4",
        "powers_on": "true",
        "condition": "good",
        **overrides,
    }
    files = {"image": ("photo.png", _png_bytes(), "image/png")}
    return client.post("/api/v1/assessments/analyze", files=files, data=data)


def test_known_model_good_condition():
    # A2442 base $700; model age 5, unit age 4 -> 0.92^-1 = 1.087 -> $761 -> $760
    v = estimate_value(
        device_class="laptop", model_key="A2442", release_year=2021,
        age_years=4, powers_on=True, condition="good",
    )
    assert v["base_usd"] == 700
    assert v["value_usd"] == 760
    assert v["low_usd"] == 645
    assert v["high_usd"] == 875


def test_unknown_model_uses_category_base():
    v = estimate_value(device_class="laptop", age_years=3, powers_on=True, condition="good")
    assert v["base_usd"] == 400
    assert v["value_usd"] == 400


def test_major_damage_halves_value():
    v = estimate_value(
        device_class="phone", model_key="A2633", release_year=2021,
        age_years=5, powers_on=True, condition="major damage",
    )
    assert v["value_usd"] == 120


def test_dead_device_halves_value():
    v = estimate_value(
        device_class="phone", model_key="A2633", release_year=2021,
        age_years=5, powers_on=False, condition="good",
    )
    assert v["value_usd"] == 120


def test_water_damage_and_weak_battery():
    # $761 x 0.85 (battery < 50) x 0.6 (water) = $388 -> $390
    v = estimate_value(
        device_class="laptop", model_key="A2442", release_year=2021,
        age_years=4, powers_on=True, condition="good",
        battery_health=25, water_damage=True,
    )
    assert v["value_usd"] == 390


def test_cracked_screen_symptom():
    # iPhone 12 base $170, age factor 1.0, cracked screen x 0.75 -> $127.50 -> $130
    v = estimate_value(
        device_class="phone", model_key="A2172", release_year=2020,
        age_years=6, powers_on=True, condition="good",
        symptoms=["cracked screen"],
    )
    assert v["value_usd"] == 130


def test_value_never_negative():
    v = estimate_value(
        device_class="phone", model_key="A2172", release_year=2020,
        age_years=50, powers_on=False, condition="major damage", water_damage=True,
    )
    assert v["value_usd"] >= 0


def test_analyze_returns_value_estimate(client):
    resp = _analyze(client, model_number="A2442")
    assert resp.status_code == 200
    body = resp.json()
    assert body["estimated_value_usd"] == 760
    assert body["value_low_usd"] == 645
    assert body["value_high_usd"] == 875
    assert "estimate only" in body["value_note"].lower()


def test_analyze_returns_value_without_model(client):
    # Category fallback: laptop base $400, age 4 vs typical 3 -> x0.92 -> $368 -> $370
    resp = _analyze(client)
    assert resp.status_code == 200
    assert resp.json()["estimated_value_usd"] == 370
