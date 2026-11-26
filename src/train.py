"""
Model training -- The Dropout Signal
=====================================
Trains a Logistic Regression baseline and an XGBoost tree model, tuned
via cross-validated randomized search, and registers the better one in
the MLflow Model Registry as `champion`.

Held-out test predictions feed every downstream stage (fairness audit,
SHAP, Gold table) so none of them score the training population.

Run: python -m src.train
"""
import json
import os
import warnings

import joblib
import matplotlib

# sklearn 1.8 warns that `penalty` is deprecated in favor of `l1_ratio`, but
# liblinear only supports strict L1/L2 (no elasticnet) -- `penalty` is still
# correct here. Silenced to avoid flooding stdout across ~300 CV fold-fits.
warnings.filterwarnings("ignore", message=".*'penalty' was deprecated.*")
warnings.filterwarnings("ignore", message=".*Inconsistent values: penalty=.*")

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import mlflow
import mlflow.sklearn
import mlflow.xgboost
import numpy as np
import pandas as pd
from deltalake import DeltaTable
from mlflow import MlflowClient
from mlflow.models import infer_signature
from scipy.stats import loguniform, randint, uniform
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    ConfusionMatrixDisplay,
    RocCurveDisplay,
    accuracy_score,
    average_precision_score,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import RandomizedSearchCV, StratifiedKFold, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from xgboost import XGBClassifier

from src import config
from src.silver import ENGINEERED_FEATURE_COLS, RAW_FEATURE_COLS

N_SEARCH_ITER = int(os.getenv("ML_SEARCH_ITER", "30"))
CV_FOLDS = int(os.getenv("ML_CV_FOLDS", "5"))
ML_JOBS = int(os.getenv("ML_JOBS", "1"))

FEATURE_COLS = RAW_FEATURE_COLS + ENGINEERED_FEATURE_COLS
ID_COLS = ["student_id", "gender", "socioeconomic_group", "target"]


def load_silver() -> pd.DataFrame:
    return DeltaTable(config.SILVER_PATH).to_pandas()


def split_data(df: pd.DataFrame):
    train_df, test_df = train_test_split(
        df,
        test_size=0.2,
        random_state=config.RANDOM_STATE,
        stratify=df["dropout"],
    )
    X_train, y_train = train_df[FEATURE_COLS], train_df["dropout"]
    X_test, y_test = test_df[FEATURE_COLS], test_df["dropout"]
    return train_df, test_df, X_train, y_train, X_test, y_test


def compute_metrics(y_true, y_pred, y_proba) -> dict:
    return {
        "accuracy": accuracy_score(y_true, y_pred),
        "precision": precision_score(y_true, y_pred, zero_division=0),
        "recall": recall_score(y_true, y_pred, zero_division=0),
        "f1": f1_score(y_true, y_pred, zero_division=0),
        "roc_auc": roc_auc_score(y_true, y_proba),
        "pr_auc": average_precision_score(y_true, y_proba),
    }


def log_curves(y_true, y_pred, y_proba, tag: str):
    fig, ax = plt.subplots(figsize=(5, 5))
    RocCurveDisplay.from_predictions(y_true, y_proba, ax=ax)
    ax.set_title(f"ROC curve -- {tag}")
    roc_path = config.MODELS_DIR / f"roc_{tag}.png"
    fig.savefig(roc_path, bbox_inches="tight")
    plt.close(fig)
    mlflow.log_artifact(str(roc_path))

    fig, ax = plt.subplots(figsize=(5, 5))
    ConfusionMatrixDisplay.from_predictions(
        y_true, y_pred, display_labels=["No Dropout", "Dropout"], ax=ax
    )
    ax.set_title(f"Confusion matrix -- {tag}")
    cm_path = config.MODELS_DIR / f"confusion_{tag}.png"
    fig.savefig(cm_path, bbox_inches="tight")
    plt.close(fig)
    mlflow.log_artifact(str(cm_path))


def _log_cv_results(search: RandomizedSearchCV, tag: str):
    cv_df = pd.DataFrame(search.cv_results_).sort_values("rank_test_score")
    cv_path = config.MODELS_DIR / f"cv_results_{tag}.csv"
    cv_df.to_csv(cv_path, index=False)
    mlflow.log_artifact(str(cv_path))
    mlflow.log_metric("cv_best_roc_auc_mean", search.best_score_)
    mlflow.log_metric("cv_best_roc_auc_std", cv_df.iloc[0]["std_test_score"])
    mlflow.log_param("cv_folds", CV_FOLDS)
    mlflow.log_param("cv_search_iterations", N_SEARCH_ITER)
    for k, v in search.best_params_.items():
        mlflow.log_param(f"best_{k}", v)


def train_logistic_regression(X_train, y_train, X_test, y_test):
    with mlflow.start_run(run_name="logistic_regression_baseline") as run:
        mlflow.log_param("model_family", "LogisticRegression")
        mlflow.log_param("n_features", len(FEATURE_COLS))

        base_pipe = Pipeline([
            ("scaler", StandardScaler()),
            ("clf", LogisticRegression(
                random_state=config.RANDOM_STATE, max_iter=5000,
                class_weight="balanced", solver="liblinear",
            )),
        ])
        param_distributions = {
            "clf__C": loguniform(1e-3, 1e2),
            "clf__penalty": ["l1", "l2"],
        }
        cv = StratifiedKFold(n_splits=CV_FOLDS, shuffle=True, random_state=config.RANDOM_STATE)
        search = RandomizedSearchCV(
            base_pipe, param_distributions, n_iter=N_SEARCH_ITER, cv=cv,
            scoring="roc_auc", random_state=config.RANDOM_STATE, n_jobs=ML_JOBS, refit=True,
        )
        search.fit(X_train, y_train)
        _log_cv_results(search, "logreg")

        pipe = search.best_estimator_
        y_pred = pipe.predict(X_test)
        y_proba = pipe.predict_proba(X_test)[:, 1]
        metrics = compute_metrics(y_test, y_pred, y_proba)
        mlflow.log_metrics(metrics)
        log_curves(y_test, y_pred, y_proba, "logreg")

        signature = infer_signature(X_train, pipe.predict_proba(X_train))
        mlflow.sklearn.log_model(
            pipe, name="model", signature=signature, input_example=X_train.head(3)
        )

        print(f"[train] logistic_regression best_params={search.best_params_} metrics: {metrics}")
        return run.info.run_id, metrics, pipe


def train_xgboost(X_train, y_train, X_test, y_test):
    with mlflow.start_run(run_name="xgboost_tree") as run:
        neg, pos = (y_train == 0).sum(), (y_train == 1).sum()
        scale_pos_weight = neg / pos  # data-derived class-imbalance correction, not searched
        mlflow.log_param("model_family", "XGBoost")
        mlflow.log_param("n_features", len(FEATURE_COLS))
        mlflow.log_param("scale_pos_weight", scale_pos_weight)

        base_model = XGBClassifier(
            scale_pos_weight=scale_pos_weight, eval_metric="logloss", n_jobs=ML_JOBS,
            random_state=config.RANDOM_STATE,
        )
        param_distributions = {
            "n_estimators": randint(100, 500),
            "max_depth": randint(3, 8),
            "learning_rate": loguniform(0.01, 0.3),
            "subsample": uniform(0.6, 0.4),
            "colsample_bytree": uniform(0.6, 0.4),
            "min_child_weight": randint(1, 10),
            "gamma": uniform(0.0, 0.5),
        }
        cv = StratifiedKFold(n_splits=CV_FOLDS, shuffle=True, random_state=config.RANDOM_STATE)
        search = RandomizedSearchCV(
            base_model, param_distributions, n_iter=N_SEARCH_ITER, cv=cv,
            scoring="roc_auc", random_state=config.RANDOM_STATE, n_jobs=ML_JOBS, refit=True,
        )
        search.fit(X_train, y_train)
        _log_cv_results(search, "xgboost")

        model = search.best_estimator_
        y_pred = model.predict(X_test)
        y_proba = model.predict_proba(X_test)[:, 1]
        metrics = compute_metrics(y_test, y_pred, y_proba)
        mlflow.log_metrics(metrics)
        log_curves(y_test, y_pred, y_proba, "xgboost")

        signature = infer_signature(X_train, model.predict_proba(X_train))
        mlflow.xgboost.log_model(
            model, name="model", signature=signature, input_example=X_train.head(3)
        )

        print(f"[train] xgboost best_params={search.best_params_} metrics: {metrics}")
        return run.info.run_id, metrics, model


def register_best(run_id_lr, metrics_lr, run_id_xgb, metrics_xgb):
    client = MlflowClient()

    if metrics_xgb["roc_auc"] >= metrics_lr["roc_auc"]:
        best_run_id, best_name, best_metrics = run_id_xgb, "xgboost_tree", metrics_xgb
    else:
        best_run_id, best_name, best_metrics = run_id_lr, "logistic_regression_baseline", metrics_lr

    model_uri = f"runs:/{best_run_id}/model"
    mv = mlflow.register_model(model_uri, config.REGISTERED_MODEL_NAME)

    try:
        client.set_registered_model_alias(config.REGISTERED_MODEL_NAME, "champion", mv.version)
    except Exception as e:
        print(f"[train] could not set alias (older MLflow?): {e}")

    client.update_model_version(
        name=config.REGISTERED_MODEL_NAME,
        version=mv.version,
        description=(
            f"Champion model for The Dropout Signal. Source run: {best_name} "
            f"(run_id={best_run_id}). Test ROC-AUC={best_metrics['roc_auc']:.4f}, "
            f"F1={best_metrics['f1']:.4f}."
        ),
    )
    print(
        f"[train] registered '{config.REGISTERED_MODEL_NAME}' v{mv.version} "
        f"as champion (source: {best_name})"
    )
    return best_name, best_run_id, best_metrics, mv.version


def main():
    mlflow.set_tracking_uri(config.MLFLOW_TRACKING_URI)
    mlflow.set_experiment(config.MLFLOW_EXPERIMENT_NAME)

    df = load_silver()
    train_df, test_df, X_train, y_train, X_test, y_test = split_data(df)

    run_id_lr, metrics_lr, model_lr = train_logistic_regression(X_train, y_train, X_test, y_test)
    run_id_xgb, metrics_xgb, model_xgb = train_xgboost(X_train, y_train, X_test, y_test)

    best_name, best_run_id, best_metrics, version = register_best(
        run_id_lr, metrics_lr, run_id_xgb, metrics_xgb
    )
    best_model = model_xgb if best_name == "xgboost_tree" else model_lr

    # Persist artifacts consumed by downstream stages (fairness / SHAP / gold)
    # so they don't need to re-fit or depend on the MLflow server being up.
    joblib.dump(best_model, config.MODELS_DIR / "champion_model.joblib")
    test_df.to_parquet(config.MODELS_DIR / "test_holdout.parquet", index=False)

    meta = {
        "champion_source_run": best_name,
        "champion_run_id": best_run_id,
        "registered_model_name": config.REGISTERED_MODEL_NAME,
        "registered_model_version": version,
        "feature_cols": FEATURE_COLS,
        "metrics": {"logistic_regression_baseline": metrics_lr, "xgboost_tree": metrics_xgb},
        "champion_metrics": best_metrics,
    }
    (config.MODELS_DIR / "training_metadata.json").write_text(
        json.dumps(meta, indent=2), encoding="utf-8"
    )

    lines = [
        "# Model Card -- The Dropout Signal",
        "",
        f"MLflow tracking URI: `{config.MLFLOW_TRACKING_URI}`  ",
        f"MLflow experiment: `{config.MLFLOW_EXPERIMENT_NAME}`  ",
        f"Registered model: `{config.REGISTERED_MODEL_NAME}` (version {version}, alias `champion`)  ",
        "",
        "## Candidates",
        "",
        "| Model | Accuracy | Precision | Recall | F1 | ROC-AUC | PR-AUC |",
        "|---|---|---|---|---|---|---|",
        "| Logistic Regression (baseline) | "
        + " | ".join(f"{metrics_lr[k]:.4f}" for k in ["accuracy", "precision", "recall", "f1", "roc_auc", "pr_auc"])
        + " |",
        "| XGBoost (tree) | "
        + " | ".join(f"{metrics_xgb[k]:.4f}" for k in ["accuracy", "precision", "recall", "f1", "roc_auc", "pr_auc"])
        + " |",
        "",
        f"**Champion: {best_name}** (selected on held-out test ROC-AUC).",
        "",
        "## Notes",
        "- All metrics above are computed on a stratified 20% held-out test "
        "split (`random_state=42`) never seen during training *or* during "
        "hyperparameter search. Every downstream stage (fairness audit, SHAP, "
        "Gold table) scores this same held-out set, not the training "
        "population, to avoid optimistic bias.",
        f"- Both candidates are tuned with `RandomizedSearchCV` "
        f"({N_SEARCH_ITER} iterations, {CV_FOLDS}-fold stratified CV, scored on "
        "ROC-AUC) rather than fixed hyperparameters. Logistic Regression "
        "searches `C` (log-uniform) and `penalty` (L1/L2, `liblinear` solver); "
        "XGBoost searches `n_estimators`, `max_depth`, `learning_rate`, "
        "`subsample`, `colsample_bytree`, `min_child_weight`, and `gamma`. "
        "Full per-trial CV results are logged as an MLflow artifact "
        "(`cv_results_<model>.csv`) for each run.",
        "- Class imbalance (Dropout ~32% of rows) is handled via "
        "`class_weight='balanced'` for Logistic Regression and a fixed, "
        "data-derived `scale_pos_weight` for XGBoost -- both are corrections "
        "for the label distribution, not tuned hyperparameters.",
        f"- Feature set ({len(FEATURE_COLS)} columns): raw demographic / academic / "
        "macroeconomic fields plus the engineered Silver features "
        "(grade delta, absenteeism trend, financial stress index). "
        "`socioeconomic_group` is excluded from model inputs (it is a bucketed "
        "restatement of `financial_stress_index`, which is already a feature) "
        "and is reserved as the protected attribute for the fairness audit.",
    ]
    (config.REPORTS_DIR / "model_card.md").write_text("\n".join(lines), encoding="utf-8")
    print("[train] model card -> reports/model_card.md")


if __name__ == "__main__":
    main()
