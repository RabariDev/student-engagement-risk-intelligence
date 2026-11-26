"""Versioned admission-time prediction API for Student Risk Intelligence."""
import json
import math
from typing import Annotated

import pandas as pd
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from src import admission

router = APIRouter(prefix="/api/v1", tags=["admission risk v1"])
Code = Annotated[int, Field(strict=True, ge=0, le=10000)]
Binary = Annotated[int, Field(strict=True, ge=0, le=1)]
Grade = Annotated[float, Field(strict=True, ge=0, le=200, allow_inf_nan=False)]


class StudentFeatures(BaseModel):
    model_config = ConfigDict(extra="forbid")
    application_mode: Code
    course: Code
    previous_qualification: Code
    application_order: Annotated[int, Field(strict=True, ge=0, le=9)]
    previous_qualification_grade: Grade
    admission_grade: Grade
    age_at_enrollment: Annotated[int, Field(strict=True, ge=15, le=100)]
    daytime_evening_attendance: Binary
    displaced: Binary
    international: Binary


class PredictionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    features: StudentFeatures
    explain: bool = False


def bundle():
    try:
        return admission.load_bundle()
    except (OSError, ValueError, KeyError, json.JSONDecodeError) as exc:
        raise HTTPException(503, "Admission model unavailable or inconsistent. Run python -m src.admission.") from exc


@router.get("/health")
def readiness():
    _, metadata = bundle()
    return {"status": "ready", "schema_version": "1.0", "model": metadata["selected_model"],
            "model_id": metadata["model_sha256"], "prediction_time": "admission"}


@router.get("/evaluation")
def evaluation():
    _, metadata = bundle()
    return {k: v for k, v in metadata.items() if k not in ["split_indices", "categorical_values"]}


@router.post("/predict")
def predict(request: PredictionRequest):
    model, metadata = bundle()
    values = request.features.model_dump()
    for key in admission.CATEGORICAL:
        if values[key] not in metadata["categorical_values"][key]:
            raise HTTPException(422, f"Unsupported {key} code {values[key]}; use a code in the training vocabulary.")
    frame = pd.DataFrame([values], columns=admission.FEATURES)
    probability = float(model.predict_proba(frame)[0, 1])
    if not math.isfinite(probability) or not 0 <= probability <= 1:
        raise HTTPException(503, "Model returned an invalid probability.")
    factors = []
    if request.explain:
        try:
            background = pd.read_parquet(admission.ARTIFACT_DIR / "background.parquet")
            exp = admission.explain_prediction(model, background, frame)
            factors = sorted([{"feature": name, "contribution": float(value),
                               "direction": "increases risk" if value > 0 else "decreases risk"}
                              for name, value in zip(admission.FEATURES, exp.values[0])],
                             key=lambda f: abs(f["contribution"]), reverse=True)[:3]
        except (OSError, ValueError) as exc:
            raise HTTPException(503, "Explanation artifacts unavailable. Rerun python -m src.admission.") from exc
    return {"schema_version": "1.0", "model": metadata["selected_model"],
            "model_id": metadata["model_sha256"], "prediction_time": "admission",
            "dropout_probability": probability, "predicted_dropout": probability >= 0.5,
            "risk_tier": "high" if probability >= 0.66 else "medium" if probability >= 0.33 else "low",
            "decision_threshold": 0.5, "explanations": factors,
            "explanation_units": "probability", "limitations": admission.LIMITATIONS}
