# The Dropout Signal

![Python](https://img.shields.io/badge/python-3.11-blue)
![MLflow](https://img.shields.io/badge/MLflow-3.11-0194E2)
![XGBoost](https://img.shields.io/badge/XGBoost-3.2-brightgreen)
![Delta Lake](https://img.shields.io/badge/Delta%20Lake-1.5-00ADD4)
![FastAPI](https://img.shields.io/badge/FastAPI-backend-009688)
![React](https://img.shields.io/badge/React-frontend-61DAFB)
![License](https://img.shields.io/badge/license-MIT-lightgrey)

**The Dropout Signal** is an end-to-end machine learning pipeline that
predicts student dropout risk, explains each prediction with SHAP, audits the
model for fairness across gender and socioeconomic lines, and produces
intervention-ready outputs — built on a Bronze → Silver → Gold medallion
architecture with MLflow experiment tracking and a Model Registry.

**Dataset**: [UCI "Predict Students' Dropout and Academic Success"](https://doi.org/10.24432/C5MC89)
(4,424 students, CC BY 4.0).

For the full narrative write-up (methodology, results, fairness findings, bugs
found and fixed), see [`DOCUMENT.md`](DOCUMENT.md). Generated per-stage
reports live in [`reports/`](reports/).

## Architecture

```mermaid
flowchart LR
    A[Raw CSV] --> B[Bronze]
    B --> C[Silver]
    C --> D[Train + MLflow]
    D --> E[SHAP]
    D --> F[Fairness audit]
    E --> G[Gold]
    F --> G
    G --> H[Dashboard]
```

Two logic-identical implementations ship in this repo:

| | Location | Engine | Purpose |
|---|---|---|---|
| **Local pipeline** | `src/`, `run_pipeline.py` | `deltalake` + pandas/sklearn/xgboost + MLflow (SQLite backend) | Runs end-to-end with no cluster. Produced every number in `reports/`. |
| **Databricks notebooks** | `databricks_notebooks/` | PySpark + Delta Lake + MLflow (Databricks-managed) + Unity Catalog | Native mirror, validated on a live cluster — see [`docs/databricks_setup.md`](docs/databricks_setup.md). |

Both follow the same three layers:

1. **Bronze** — raw ingestion, column normalization only, no business logic.
2. **Silver** — null cleaning and feature engineering (grade delta, absenteeism
   trend, financial stress index).
3. **Gold** — one row per scored student: `risk_score`, `risk_tier`,
   `recommended_action`, and top-3 SHAP risk factors.

## Results at a glance

- **Champion model**: XGBoost, ROC-AUC 0.939 (vs. 0.928 for the Logistic
  Regression baseline). Registered in the MLflow Model Registry as
  `dropout_signal_risk_model`, alias `champion`.
- **Gold table**: 885 scored students — 251 high risk, 117 medium, 517 low.
  85.7% of the "high" tier actually dropped out, indicating strong separation
  between high- and low-risk students on the held-out test set.
- **Fairness audit**: demographic parity fails the four-fifths rule for both
  `gender` and `socioeconomic_group`, consistent with observed differences in
  dropout prevalence across groups, while still motivating the equal-
  opportunity and mitigation analysis that follows. A follow-up pass
  (`src/fairness_mitigation.py`) tests per-group threshold post-processing and
  reports both the successful and unsuccessful mitigation outcomes. Full
  write-up in `reports/fairness_audit.md`.
- **Extended validation (OULAD)**: a parallel pipeline on the Open University
  Learning Analytics clickstream dataset (10.6M-row VLE log → engagement
  features → XGBoost, ROC-AUC 0.943), confirming the approach generalizes to
  a second, independent dataset.
- **Interactive dashboard** (FastAPI + React): visualizes risk scores, SHAP
  explanations, fairness metrics, and intervention recommendations, computed
  live from the pipeline's own output files.

All reported metrics come from a single fixed, stratified train/test split
(`RANDOM_STATE = 42`) and are reproducible by rerunning the pipeline.

## Quick start

```bash
pip install -r requirements.txt
python run_pipeline.py            # core 7-step pipeline
python run_pipeline.py --bonus    # + OULAD extended-validation pipeline
```

Each stage can also be run individually:

```bash
python -m src.bronze
python -m src.silver
python -m src.train
python -m src.fairness
python -m src.fairness_mitigation
python -m src.explain
python -m src.gold
python -m src.bonus_oulad
```

Browse experiments and the Model Registry:

```bash
mlflow ui --backend-store-uri sqlite:///mlflow_store/mlflow.db
```

### Dashboard

Requires the local pipeline to have been run at least once.

```bash
# terminal 1 — from the repo root
pip install -r dashboard/backend/requirements.txt
uvicorn dashboard.backend.main:app --reload --port 8000

# terminal 2
cd dashboard/frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

### Databricks cluster

The `databricks_notebooks/` mirror runs the same pipeline on PySpark + Unity
Catalog and has been validated end-to-end on a live workspace. See
[`docs/databricks_setup.md`](docs/databricks_setup.md) for import and run
steps.

## Repository layout

```
src/                            Local pipeline (deltalake + pandas/sklearn/xgboost + MLflow)
databricks_notebooks/           Native PySpark + Delta + Unity Catalog mirror
dashboard/                      FastAPI backend + React frontend, reads live from pipeline outputs
docs/                           Setup guides beyond the Quick Start (Databricks cluster)
run_pipeline.py                 Orchestrator for the local pipeline
data/raw/                       Source CSVs (UCI dropout + OULAD)
data/delta/                     Bronze / Silver / Gold Delta tables (generated)
mlflow_store/                   MLflow SQLite tracking DB (generated)
mlruns/                         MLflow run artifacts -- models, plots (generated)
models/                         Serialized champion model + holdout split + SHAP outputs (generated)
reports/                        Generated markdown/SQL write-ups
reports/databricks_cluster_run/ Exported evidence from a live-cluster run
LICENSE                         MIT
```

## Evaluation criteria mapping

| Criterion | Weight | Where |
|---|---|---|
| Pipeline architecture (Bronze/Silver/Gold discipline) | 20% | `src/bronze.py`, `src/silver.py`, `src/gold.py`, `reports/schema.md` |
| Feature engineering depth & creativity | 20% | `src/silver.py`, `reports/feature_engineering.md` |
| Model performance & MLflow experiment hygiene | 20% | `src/train.py`, `reports/model_card.md`, MLflow registry |
| Fairness audit -- metrics, documentation, honest findings | 25% | `src/fairness.py`, `reports/fairness_audit.md` |
| Explainability & Gold table output quality | 15% | `src/explain.py`, `src/gold.py`, `reports/shap_explainability.md`, `reports/gold_table_summary.md` |
