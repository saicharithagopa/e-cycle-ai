"""REST API routes.

Routes:
    GET  /health
    GET  /api/v1/device-classes
    POST /api/v1/assessments/analyze   (multipart: image + condition fields)
    GET  /api/v1/assessments/{assessment_id}

The full pipeline per request:
    validate -> classify -> confirm class -> enrich (knowledge) ->
    score (decision engine) -> explain -> persist -> respond.
The uploaded image is never persisted (privacy by design).
"""

from __future__ import annotations

import json
import logging
from dataclasses import replace as dc_replace

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..catalog import normalize_model_number
from ..classifier.base import InvalidImageError
from ..classifier.stub import get_classifier
from ..config import settings
from ..db import get_db
from ..decision.engine import recommend
from ..knowledge.service import ProfileNotFoundError, get_profile
from ..models import Assessment, DeviceClass, DeviceModel, Prediction, Recommendation
from ..schemas import AnalyzeResponse, AssessmentDetail, DeviceClassOut, DeviceModelOut
from ..valuation import estimate_value

logger = logging.getLogger("e_cycle_ai.api")

router = APIRouter(prefix="/api/v1")


@router.get("/device-models/{model_number}", response_model=DeviceModelOut)
def lookup_device_model(model_number: str, db: Session = Depends(get_db)):
    """Fetch a device's catalog data from its model number.

    Matching is case- and punctuation-insensitive ("a2442", "A 2442" and
    "A-2442" all find the same entry). Unknown numbers return 404 and the
    caller continues with manual entry — a missing catalog row never blocks
    an assessment.
    """
    entry = db.execute(
        select(DeviceModel).where(
            DeviceModel.model_key == normalize_model_number(model_number)
        )
    ).scalar_one_or_none()
    if entry is None:
        raise HTTPException(
            status_code=404,
            detail=f"Model number '{model_number}' is not in the device catalog yet.",
        )
    return entry


@router.get("/device-classes", response_model=list[DeviceClassOut])
def list_device_classes(db: Session = Depends(get_db)):
    """List supported device classes (Milestone 1 taxonomy)."""
    classes = db.execute(
        select(DeviceClass).where(DeviceClass.supported.is_(True))
    ).scalars().all()
    return classes


@router.post("/assessments/analyze", response_model=AnalyzeResponse)
def analyze_assessment(
    image: UploadFile = File(..., description="Device photo (JPEG, PNG, WebP)"),
    age_years: int = Form(..., ge=0, le=50),
    powers_on: bool = Form(...),
    condition: str = Form(..., min_length=1, max_length=64),
    model_number: str | None = Form(None, max_length=64),
    battery_health: int | None = Form(None, ge=0, le=100),
    brand: str | None = Form(None, max_length=64),
    storage_gb: int | None = Form(None, ge=1, le=8192),
    ram_gb: int | None = Form(None, ge=1, le=256),
    water_damage: bool = Form(False),
    data_wiped: bool = Form(False),
    symptoms: list[str] = Form([]),
    accessories: list[str] = Form([]),
    db: Session = Depends(get_db),
):
    """Run the full assessment pipeline for one uploaded device image."""
    if image.content_type not in settings.allowed_image_types:
        logger.warning("analyze rejected: unsupported file type %s", image.content_type)
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '{image.content_type}'. "
            "Upload a JPEG, PNG, or WebP image.",
        )
    image_bytes = image.file.read()
    max_bytes = settings.upload_max_mb * 1024 * 1024
    if len(image_bytes) > max_bytes:
        raise HTTPException(
            status_code=400,
            detail=f"Image exceeds the {settings.upload_max_mb} MB size limit.",
        )
    if not image_bytes:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    # 0. Model-number lookup: fetch the device's catalog data, if supplied.
    # A known model fills in the brand when the user did not pick one; an
    # unknown model number never blocks the assessment.
    matched_model = None
    if model_number and model_number.strip():
        matched_model = db.execute(
            select(DeviceModel).where(
                DeviceModel.model_key == normalize_model_number(model_number)
            )
        ).scalar_one_or_none()
        if matched_model is not None and not brand:
            brand = matched_model.brand

    # 1. Classify
    try:
        ranked = get_classifier().analyze(image_bytes)
    except InvalidImageError as exc:
        logger.warning("analyze rejected: invalid image (%s)", exc)
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    top = ranked[0]

    # 2. Enrich from the curated knowledge base
    try:
        profile = get_profile(db, top.device_class)
    except ProfileNotFoundError as exc:
        logger.warning("analyze rejected: %s", exc)
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    # 3. Score + explain
    condition_facts = {
        "age_years": age_years,
        "powers_on": powers_on,
        "condition": condition,
        "battery_health": battery_health,
        "brand": brand,
        "storage_gb": storage_gb,
        "ram_gb": ram_gb,
        "water_damage": water_damage,
        "data_wiped": data_wiped,
        "symptoms": symptoms,
        "accessories": accessories,
    }
    result = recommend(profile, condition_facts)
    if matched_model is not None:
        result = dc_replace(
            result,
            explanation=result.explanation
            + f" Matched model: {matched_model.display_name} "
            f"({matched_model.brand}, {matched_model.release_year}).",
        )

    # 3b. Fair-value estimate (market-grounded rules, not a quote).
    valuation = estimate_value(
        device_class=top.device_class,
        model_key=normalize_model_number(model_number)
        if model_number and model_number.strip()
        else None,
        release_year=matched_model.release_year if matched_model is not None else None,
        age_years=age_years,
        powers_on=powers_on,
        condition=condition,
        battery_health=battery_health,
        water_damage=water_damage,
        symptoms=symptoms,
    )

    # 4. Persist the assessment (image bytes are discarded immediately)
    assessment = Assessment(
        device_class=top.device_class,
        model_number=model_number.strip() if model_number and model_number.strip() else None,
        age_years=age_years,
        powers_on=powers_on,
        condition=condition,
        battery_health=battery_health,
        brand=brand,
        storage_gb=storage_gb,
        ram_gb=ram_gb,
        water_damage=water_damage,
        data_wiped=data_wiped,
        symptoms_json=json.dumps(symptoms) if symptoms else None,
        accessories_json=json.dumps(accessories) if accessories else None,
        image_deleted=True,
    )
    db.add(assessment)
    db.flush()
    db.add(
        Prediction(
            assessment_id=assessment.id,
            device_class=top.device_class,
            confidence=top.confidence,
            model_version=top.model_version,
        )
    )
    db.add(
        Recommendation(
            assessment_id=assessment.id,
            pathway=result.pathway,
            score=result.score,
            factors_json=json.dumps(result.factors),
            explanation_version=result.scoring_version,
            explanation=result.explanation,
        )
    )
    db.commit()
    logger.info(
        "assessment %s: %s %.1f (model %s) value $%s",
        assessment.id, result.pathway, result.score, top.model_version,
        valuation["value_usd"],
    )

    return AnalyzeResponse(
        assessment_id=assessment.id,
        predicted_class=top.device_class,
        confidence=top.confidence,
        pathway=result.pathway,
        circularity_score=result.score,
        factors=result.factors,
        explanation=result.explanation,
        model_version=top.model_version,
        knowledge_version=profile.version,
        scoring_version=result.scoring_version,
        matched_model=matched_model,
        estimated_value_usd=valuation["value_usd"],
        value_low_usd=valuation["low_usd"],
        value_high_usd=valuation["high_usd"],
        value_note=valuation["note"],
    )


@router.get("/assessments/{assessment_id}", response_model=AssessmentDetail)
def get_assessment(assessment_id: int, db: Session = Depends(get_db)):
    """Retrieve a previously completed assessment."""
    assessment = db.get(Assessment, assessment_id)
    if assessment is None:
        raise HTTPException(status_code=404, detail="Assessment not found.")
    return AssessmentDetail(
        assessment_id=assessment.id,
        device_class=assessment.device_class,
        model_number=assessment.model_number,
        age_years=assessment.age_years,
        powers_on=assessment.powers_on,
        condition=assessment.condition,
        battery_health=assessment.battery_health,
        brand=assessment.brand,
        storage_gb=assessment.storage_gb,
        ram_gb=assessment.ram_gb,
        water_damage=bool(assessment.water_damage),
        data_wiped=bool(assessment.data_wiped),
        symptoms=json.loads(assessment.symptoms_json) if assessment.symptoms_json else [],
        accessories=json.loads(assessment.accessories_json)
        if assessment.accessories_json
        else [],
        predicted_class=assessment.prediction.device_class if assessment.prediction else None,
        confidence=assessment.prediction.confidence if assessment.prediction else None,
        pathway=assessment.recommendation.pathway if assessment.recommendation else None,
        circularity_score=assessment.recommendation.score if assessment.recommendation else None,
    )
