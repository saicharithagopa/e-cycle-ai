"""Tests for the model-number device lookup feature.

Uses the shared ``client`` fixture (in-memory SQLite, freshly seeded per
test), exactly like the rest of the suite.
"""

from __future__ import annotations

import io

from PIL import Image


def _png_bytes() -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (64, 64), color="red").save(buf, format="PNG")
    return buf.getvalue()


def _analyze(client, **extra):
    data = {"age_years": 4, "powers_on": "true", "condition": "good", **extra}
    return client.post(
        "/api/v1/assessments/analyze",
        data=data,
        files={"image": ("laptop.png", io.BytesIO(_png_bytes()), "image/png")},
    )


def test_lookup_found_exact(client):
    r = client.get("/api/v1/device-models/A2442")
    assert r.status_code == 200
    body = r.json()
    assert body["display_name"] == "MacBook Pro 14-inch (2021)"
    assert body["brand"] == "Apple"
    assert body["device_class"] == "laptop"
    assert body["release_year"] == 2021


def test_lookup_forgiving_of_case_and_spacing(client):
    # "a 2442" and "A-2442" must find the same entry as "A2442".
    assert client.get("/api/v1/device-models/a%202442").json()["model_number"] == "A2442"
    assert client.get("/api/v1/device-models/A-2442").json()["brand"] == "Apple"
    assert client.get("/api/v1/device-models/xps%2013%209300").json()["brand"] == "Dell"


def test_lookup_unknown_model_is_404(client):
    r = client.get("/api/v1/device-models/NOPE123")
    assert r.status_code == 404


def test_analyze_with_model_number_persists_and_fills_brand(client):
    r = _analyze(client, model_number="A2442")
    assert r.status_code == 200
    body = r.json()
    assert body["matched_model"]["display_name"] == "MacBook Pro 14-inch (2021)"
    assert "Matched model: MacBook Pro 14-inch (2021) (Apple, 2021)." in body["explanation"]
    detail = client.get(f"/api/v1/assessments/{body['assessment_id']}").json()
    assert detail["model_number"] == "A2442"
    assert detail["brand"] == "Apple"  # auto-filled from the catalog


def test_analyze_explicit_brand_is_not_overwritten(client):
    r = _analyze(client, model_number="A2442", brand="Dell")
    assert r.status_code == 200
    detail = client.get(f"/api/v1/assessments/{r.json()['assessment_id']}").json()
    assert detail["brand"] == "Dell"


def test_analyze_with_unknown_model_still_works(client):
    r = _analyze(client, model_number="UNKNOWN-9")
    assert r.status_code == 200
    assert r.json()["matched_model"] is None
