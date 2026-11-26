import json

import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from dashboard.backend.main import app
from src import admission
from src.bronze import load_raw
from src.silver import clean_nulls

client = TestClient(app)


def test_pandas_string_null_cleaning():
    frame = pd.DataFrame({"target": ["Dropout", "Graduate"],
                          "category": pd.Series(["known", None], dtype="string"),
                          "number": [1.0, np.nan]})
    cleaned = clean_nulls(frame)
    assert cleaned.category.tolist() == ["known", "known"]
    assert cleaned.number.tolist() == [1.0, 1.0]


def example():
    # Public, real UCI example. No generated student records used for evaluation.
    row = load_raw().iloc[0]
    return {c: int(row[c]) if c not in ["previous_qualification_grade", "admission_grade"] else float(row[c])
            for c in admission.FEATURES}


def test_time_contract():
    assert not set(admission.FEATURES) & {"dropout", "target", "gender", "debtor", "tuition_fees_up_to_date"}
    assert not any("sem" in c or "stress" in c for c in admission.FEATURES)


def test_split_is_disjoint_and_reproducible():
    df = load_raw()
    df["dropout"] = (df.target == "Dropout").astype(int)
    a, b, c = admission.split_data(df)
    assert len(a) + len(b) + len(c) == len(df)
    assert not (set(a.index) & set(b.index) or set(a.index) & set(c.index) or set(b.index) & set(c.index))
    assert a.index.equals(admission.split_data(df)[0].index)


def test_preprocessing_fit_does_not_use_test_statistics():
    df = load_raw()
    df["dropout"] = (df.target == "Dropout").astype(int)
    train, _, test = admission.split_data(df)
    model = admission.make_baseline().fit(train[admission.FEATURES], train.dropout)
    before = model.named_steps["prepare"].named_transformers_["number"].named_steps["scale"].mean_.copy()
    test["age_at_enrollment"] = 999
    model.predict_proba(test[admission.FEATURES])
    np.testing.assert_allclose(before, model.named_steps["prepare"].named_transformers_["number"].named_steps["scale"].mean_)
    np.testing.assert_allclose(before, train[admission.NUMERIC + admission.BINARY].mean())


def test_metric_definitions_and_single_class_groups():
    metrics = admission.evaluate([0, 0, 1, 1], np.array([0.1, 0.8, 0.4, 0.9]))
    assert metrics["confusion_matrix"] == [[1, 1], [1, 1]]
    assert metrics["precision"] == metrics["recall"] == metrics["f1"] == 0.5
    assert sum(b["n"] for b in metrics["calibration_bins"]) == 4
    assert admission.evaluate([0, 0], np.array([0.1, 0.2]))["roc_auc"] is None


@pytest.mark.parametrize("change", [
    {"target": "Dropout"}, {"curricular_units_2nd_sem_grade": 15},
    {"age_at_enrollment": -1}, {"international": 2}, {"course": "33"},
    {"admission_grade": "nan"}, {"previous_qualification_grade": 201},
])
def test_invalid_input(change):
    assert client.post("/api/v1/predict", json={"features": {**example(), **change}}).status_code == 422


def test_missing_field():
    row = example()
    row.pop("course")
    assert client.post("/api/v1/predict", json={"features": row}).status_code == 422


def test_liveness_and_missing_model(monkeypatch, tmp_path):
    assert client.get("/health").json() == {"status": "ok"}
    monkeypatch.setattr(admission, "METADATA_PATH", tmp_path / "missing.json")
    assert client.get("/api/v1/health").status_code == 503
    assert client.post("/api/v1/predict", json={"features": example()}).status_code == 503


@pytest.mark.integration
def test_real_artifacts_and_explanation():
    assert admission.MODEL_PATH.exists(), "Run python -m src.admission before integration tests"
    response = client.post("/api/v1/predict", json={"features": example(), "explain": True})
    assert response.status_code == 200, response.text
    body = response.json()
    assert 0 <= body["dropout_probability"] <= 1
    assert len(body["explanations"]) == 3
    assert body["prediction_time"] == "admission"
    model, meta = admission.load_bundle()
    assert body["dropout_probability"] == pytest.approx(model.predict_proba(pd.DataFrame([example()])[admission.FEATURES])[0, 1])
    assert meta["shap"]["max_additivity_residual"] < 1e-6
    assert client.get("/api/v1/health").status_code == 200
    assert client.get("/api/v1/evaluation").json()["split_sizes"]["test"] == 885
    assert client.post("/api/v1/predict", json={"features": {**example(), "course": 9999}}).status_code == 422


@pytest.mark.integration
def test_checksum_failure(monkeypatch, tmp_path):
    metadata = json.loads(admission.METADATA_PATH.read_text(encoding="utf-8"))
    metadata["model_sha256"] = "bad"
    altered = tmp_path / "metadata.json"
    altered.write_text(json.dumps(metadata), encoding="utf-8")
    monkeypatch.setattr(admission, "METADATA_PATH", altered)
    assert client.get("/api/v1/health").status_code == 503


@pytest.mark.integration
def test_preserved_dashboard_routes():
    for route in ["summary", "model-performance", "risk-distribution", "at-risk-students?limit=3",
                  "shap-factors", "fairness-audit", "fairness-mitigation", "oulad-summary"]:
        response = client.get("/api/" + route)
        assert response.status_code == 200, (route, response.text)
    assert client.get("/api/summary").json()["scored_population"] == 885
