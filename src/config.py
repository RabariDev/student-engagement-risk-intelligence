"""
Shared paths and constants for The Dropout Signal pipeline.

Local run uses the `deltalake` (delta-rs) engine so the medallion
architecture (Bronze -> Silver -> Gold) is backed by real Delta Lake
tables without requiring a Spark cluster. The same logic is mirrored
in databricks_notebooks/ for execution on an actual Databricks cluster
with PySpark + Unity Catalog.
"""
from pathlib import Path
import os

ROOT = Path(__file__).resolve().parent.parent

DATA_DIR = ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
DELTA_DIR = DATA_DIR / "delta"

RAW_CSV = RAW_DIR / "uci_dropout.csv"

BRONZE_PATH = str(DELTA_DIR / "bronze" / "students")
SILVER_PATH = str(DELTA_DIR / "silver" / "students")
GOLD_AT_RISK_PATH = str(DELTA_DIR / "gold" / "at_risk_students")
FAIRNESS_METRICS_PATH = str(DELTA_DIR / "gold" / "fairness_metrics")

REPORTS_DIR = ROOT / "reports"
MODELS_DIR = ROOT / "models"

MLFLOW_DB = ROOT / "mlflow_store" / "mlflow.db"
MLFLOW_TRACKING_URI = os.getenv("MLFLOW_TRACKING_URI", f"sqlite:///{MLFLOW_DB.as_posix()}")
# Artifacts (model files, plots) land in ./mlruns -- MLflow's default local
# artifact root when using a sqlite backend store without an explicit
# --default-artifact-root.
MLFLOW_EXPERIMENT_NAME = "/dropout_signal"
REGISTERED_MODEL_NAME = "dropout_signal_risk_model"

TARGET_COL = "dropout"
UNITY_CATALOG_NAME = "dropout_signal"
UNITY_SCHEMA_NAME = "student_success"

RANDOM_STATE = 42

# Intervention tier thresholds on predicted dropout probability
RISK_TIER_THRESHOLDS = {
    "high": 0.66,
    "medium": 0.33,
}

# --- [Bonus] OULAD enrichment (separate cohort, see src/bonus_oulad.py) ---
OULAD_RAW_DIR = RAW_DIR / "oulad"
OULAD_BRONZE_DIR = str(DELTA_DIR / "bonus_oulad" / "bronze")
OULAD_SILVER_PATH = str(DELTA_DIR / "bonus_oulad" / "silver" / "students")
OULAD_MLFLOW_EXPERIMENT_NAME = "/dropout_signal_oulad_bonus"
OULAD_REGISTERED_MODEL_NAME = "dropout_signal_oulad_bonus_model"
OULAD_MODELS_DIR = MODELS_DIR / "oulad_bonus"

for _p in (RAW_DIR, DELTA_DIR, REPORTS_DIR, MODELS_DIR, MLFLOW_DB.parent, OULAD_MODELS_DIR):
    _p.mkdir(parents=True, exist_ok=True)
