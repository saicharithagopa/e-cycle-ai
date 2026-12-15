"""Tests for the Milestone 3 optional user-detail fields.

The core three-fact flow must stay byte-identical when no details are
given (backward compatibility); details refine factors, are echoed in
the explanation, and persist on the assessment record.
"""

from __future__ import annotations

import io

from PIL import Image


def _png_bytes() -> bytes:
    img = Image.new("RGB", (64, 64), color="red")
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


def test_baseline_without_details_is_unchanged(client):
    body = _analyze(client).json()
    assert body["pathway"] == "reuse"
    assert body["circularity_score"] == 74.0
    assert body["factors"]["reuse"] == 0.9


def test_low_battery_health_reduces_reuse(client):
    baseline = _analyze(client).json()
    weak = _analyze(client, battery_health="20").json()
    assert weak["factors"]["reuse"] < baseline["factors"]["reuse"]
    assert weak["circularity_score"] < baseline["circularity_score"]
    assert "battery health 20%" in weak["explanation"]


def test_water_damage_pushes_recycle_pathway(client):
    body = _analyze(client, water_damage="true").json()
    assert body["pathway"] == "recycle"
    assert "water damage reported" in body["explanation"]


def test_symptoms_and_accessories_refine_score(client):
    body = _analyze(
        client,
        symptoms=["won't charge"],
        accessories=["charger"],
    ).json()
    # "won't charge" hurts reuse by 0.15; the included charger adds 0.05 back.
    assert body["factors"]["reuse"] == 0.8
    assert "symptoms: won't charge" in body["explanation"]


def test_details_persist_on_assessment_record(client):
    created = _analyze(
        client,
        brand="Dell",
        storage_gb="512",
        ram_gb="16",
        battery_health="85",
        data_wiped="true",
        symptoms=["slow performance"],
        accessories=["charger", "cable"],
    ).json()
    detail = client.get(f"/api/v1/assessments/{created['assessment_id']}").json()
    assert detail["brand"] == "Dell"
    assert detail["storage_gb"] == 512
    assert detail["ram_gb"] == 16
    assert detail["battery_health"] == 85
    assert detail["data_wiped"] is True
    assert detail["water_damage"] is False
    assert detail["symptoms"] == ["slow performance"]
    assert detail["accessories"] == ["charger", "cable"]


def test_battery_health_out_of_range_rejected(client):
    resp = _analyze(client, battery_health="150")
    assert resp.status_code == 422
