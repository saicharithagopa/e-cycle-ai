"""Pydantic schemas for API input validation and responses."""

from __future__ import annotations

from pydantic import BaseModel, Field


class DeviceClassOut(BaseModel):
    name: str
    label: str
    supported: bool

    model_config = {"from_attributes": True}


class DeviceModelOut(BaseModel):
    model_number: str
    device_class: str
    brand: str
    display_name: str
    release_year: int

    model_config = {"from_attributes": True}


class FactorBreakdown(BaseModel):
    repairability: float = Field(ge=0, le=1)
    reuse: float = Field(ge=0, le=1)
    recyclability: float = Field(ge=0, le=1)
    recovery: float = Field(ge=0, le=1)


class AnalyzeResponse(BaseModel):
    assessment_id: int
    predicted_class: str
    confidence: float
    pathway: str
    circularity_score: float
    factors: FactorBreakdown
    explanation: str
    model_version: str
    knowledge_version: str
    scoring_version: str
    matched_model: DeviceModelOut | None = None
    estimated_value_usd: float | None = None
    value_low_usd: float | None = None
    value_high_usd: float | None = None
    value_note: str | None = None


class AssessmentDetail(BaseModel):
    assessment_id: int
    device_class: str
    model_number: str | None = None
    age_years: int
    powers_on: bool
    condition: str
    battery_health: int | None = None
    brand: str | None = None
    storage_gb: int | None = None
    ram_gb: int | None = None
    water_damage: bool = False
    data_wiped: bool = False
    symptoms: list[str] = []
    accessories: list[str] = []
    predicted_class: str | None = None
    confidence: float | None = None
    pathway: str | None = None
    circularity_score: float | None = None
