"""RabariDev contribution: admission-time contract, isolated fit/selection/evaluation.

Uses the real Bronze CSV, never the globally imputed/normalized Silver features.
"""
import hashlib
import json
import platform
from datetime import datetime, timezone

import joblib
import numpy as np
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, average_precision_score, brier_score_loss,
                             confusion_matrix, f1_score, log_loss, precision_score,
                             recall_score, roc_auc_score)
from sklearn.model_selection import StratifiedKFold, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from src import config
from src.bronze import load_raw

CATEGORICAL = ["application_mode", "course", "previous_qualification"]
NUMERIC = ["application_order", "previous_qualification_grade", "admission_grade", "age_at_enrollment"]
BINARY = ["daytime_evening_attendance", "displaced", "international"]
FEATURES = CATEGORICAL + NUMERIC + BINARY
ARTIFACT_DIR = config.MODELS_DIR / "engagement"
MODEL_PATH = ARTIFACT_DIR / "model.joblib"
METADATA_PATH = ARTIFACT_DIR / "metadata.json"
LIMITATIONS = (
    "Research demonstration for supportive human review only. Admission-time static records "
    "are not live engagement measurements. No temporal or external validation; enrolled students "
    "are grouped with graduates. SHAP describes model associations, not causes. "
    "Risk tiers are illustrative and have not been validated as intervention policies."
)


def split_data(df):
    development, test = train_test_split(df, test_size=0.2, stratify=df.dropout, random_state=42)
    train, validation = train_test_split(development, test_size=0.25,
                                         stratify=development.dropout, random_state=43)
    return train.copy(), validation.copy(), test.copy()


def make_baseline():
    categorical = Pipeline([("impute", SimpleImputer(strategy="most_frequent")),
                            ("encode", OneHotEncoder(handle_unknown="ignore"))])
    numeric = Pipeline([("impute", SimpleImputer(strategy="median")), ("scale", StandardScaler())])
    prep = ColumnTransformer([("category", categorical, CATEGORICAL),
                              ("number", numeric, NUMERIC + BINARY)])
    return Pipeline([("prepare", prep), ("classifier", LogisticRegression(max_iter=3000, random_state=42))])


def evaluate(y, p):
    y, p = np.asarray(y), np.asarray(p)
    pred = (p >= 0.5).astype(int)
    bins, ece = [], 0.0
    # Fixed equal-width bins: empty bins omitted, counts retained.
    for i in range(10):
        mask = (p >= i / 10) & ((p < (i + 1) / 10) if i < 9 else (p <= 1))
        if mask.any():
            confidence, observed = float(p[mask].mean()), float(y[mask].mean())
            ece += mask.mean() * abs(confidence - observed)
            bins.append({"lower": i / 10, "upper": (i + 1) / 10, "n": int(mask.sum()),
                         "mean_probability": confidence, "observed_rate": observed})
    return {
        "n": len(y), "accuracy": float(accuracy_score(y, pred)),
        "precision": float(precision_score(y, pred, zero_division=0)),
        "recall": float(recall_score(y, pred, zero_division=0)),
        "f1": float(f1_score(y, pred, zero_division=0)),
        "roc_auc": float(roc_auc_score(y, p)) if len(np.unique(y)) == 2 else None,
        "pr_auc": float(average_precision_score(y, p)) if y.sum() else None,
        "brier": float(brier_score_loss(y, p)), "log_loss": float(log_loss(y, p, labels=[0, 1])),
        "ece_10_bins": float(ece), "calibration_bins": bins,
        "confusion_matrix": confusion_matrix(y, pred, labels=[0, 1]).tolist(),
        "actual_positive_rate": float(y.mean()), "predicted_positive_rate": float(pred.mean()),
        "false_positive_rate": float(pred[y == 0].mean()) if (y == 0).any() else None,
        "true_positive_rate": float(pred[y == 1].mean()) if (y == 1).any() else None,
    }


def subgroup_metrics(df, p):
    result = []
    for attribute in ["gender", "age_band", "scholarship_holder"]:
        values = pd.cut(df.age_at_enrollment, [0, 24, 100], labels=["24_or_younger", "over_24"]) if attribute == "age_band" else df[attribute]
        for group in values.dropna().unique():
            mask = np.asarray(values == group)
            result.append({"attribute": attribute, "group": str(group),
                           "small_group": int(mask.sum()) < 50,
                           **evaluate(df.dropout.to_numpy()[mask], p[mask])})
    return result


def load_bundle():
    # Only load trusted local pipeline artifacts. Never accept uploaded joblib files.
    metadata = json.loads(METADATA_PATH.read_text(encoding="utf-8"))
    if hashlib.sha256(MODEL_PATH.read_bytes()).hexdigest() != metadata["model_sha256"]:
        raise ValueError("Model and metadata checksum mismatch; rerun python -m src.admission")
    return joblib.load(MODEL_PATH), metadata


def explain_prediction(model, background, frame):
    import shap
    predict = lambda x: model.predict_proba(pd.DataFrame(x, columns=FEATURES))[:, 1]
    explainer = shap.PermutationExplainer(predict, background[FEATURES], seed=42)
    return explainer(frame[FEATURES], max_evals=2 * len(FEATURES) + 1)


def main():
    import mlflow
    import mlflow.sklearn
    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
    df = load_raw()
    df["dropout"] = (df.target == "Dropout").astype(int)
    train, validation, test = split_data(df)
    candidates = {"baseline_logistic": make_baseline(),
                  "calibrated_logistic": CalibratedClassifierCV(make_baseline(), method="sigmoid",
                      cv=StratifiedKFold(5, shuffle=True, random_state=44), n_jobs=1)}
    mlflow.set_tracking_uri(config.MLFLOW_TRACKING_URI)
    mlflow.set_experiment("student_engagement_admission_v1")
    validation_results, run_ids = {}, {}
    for name, model in candidates.items():
        with mlflow.start_run(run_name=name) as run:
            model.fit(train[FEATURES], train.dropout)
            metrics = evaluate(validation.dropout, model.predict_proba(validation[FEATURES])[:, 1])
            validation_results[name] = metrics
            run_ids[name] = run.info.run_id
            mlflow.log_params({"prediction_time": "admission", "features": len(FEATURES),
                               "train_n": len(train), "validation_n": len(validation), "seed": 42})
            mlflow.log_metrics({f"validation_{k}": v for k, v in metrics.items() if isinstance(v, (int, float))})
            mlflow.sklearn.log_model(model, name="model", input_example=train[FEATURES].head(2))
    # This choice is fixed before inspecting either candidate's test predictions.
    selected = min(validation_results, key=lambda n: validation_results[n]["brier"])
    model = candidates[selected]
    test_results = {name: evaluate(test.dropout, candidate.predict_proba(test[FEATURES])[:, 1])
                    for name, candidate in candidates.items()}
    p = model.predict_proba(test[FEATURES])[:, 1]
    joblib.dump(model, MODEL_PATH)
    background = train[FEATURES].sample(32, random_state=42)
    background.to_parquet(ARTIFACT_DIR / "background.parquet", index=False)
    test.to_parquet(ARTIFACT_DIR / "test.parquet", index=False)
    explanation = explain_prediction(model, background, test[FEATURES].head(16))
    prediction = model.predict_proba(test[FEATURES].head(16))[:, 1]
    residual = float(np.max(np.abs(explanation.base_values + explanation.values.sum(axis=1) - prediction)))
    metadata = {
        "schema_version": "1.0", "trained_at": datetime.now(timezone.utc).isoformat(),
        "selected_model": selected, "selection_metric": "validation_brier_minimum",
        "run_id": run_ids[selected], "run_ids": run_ids, "features": FEATURES,
        "prediction_time": "admission", "threshold": 0.5,
        "dataset_sha256": hashlib.sha256(config.RAW_CSV.read_bytes()).hexdigest(),
        "model_sha256": hashlib.sha256(MODEL_PATH.read_bytes()).hexdigest(),
        "split_sizes": {"train": len(train), "validation": len(validation), "test": len(test)},
        "split_indices": {"train": train.index.tolist(), "validation": validation.index.tolist(), "test": test.index.tolist()},
        "categorical_values": {c: sorted(int(v) for v in train[c].dropna().unique()) for c in CATEGORICAL},
        "validation": validation_results, "test": test_results,
        "subgroups": subgroup_metrics(test, p), "limitations": LIMITATIONS,
        "shap": {"method": "permutation", "output_units": "probability", "background_n": 32,
                 "explained_n": 16, "max_additivity_residual": residual,
                 "global_importance": dict(zip(FEATURES, np.abs(explanation.values).mean(axis=0).tolist()))},
        "python": platform.python_version(),
    }
    METADATA_PATH.write_text(json.dumps(metadata, indent=2, allow_nan=False), encoding="utf-8")
    # Publish aggregate evidence only; split indices and student records stay local.
    report = {k: v for k, v in metadata.items() if k not in ["split_indices", "categorical_values"]}
    (config.REPORTS_DIR / "admission_evaluation.json").write_text(json.dumps(report, indent=2, allow_nan=False), encoding="utf-8")
    with mlflow.start_run(run_id=run_ids[selected]):
        mlflow.log_metrics({f"test_{k}": v for k, v in test_results[selected].items() if isinstance(v, (int, float))})
        mlflow.log_artifact(str(config.REPORTS_DIR / "admission_evaluation.json"))
    print(json.dumps({"selected": selected, "test": test_results[selected], "shap_residual": residual}, indent=2))


if __name__ == "__main__":
    main()
