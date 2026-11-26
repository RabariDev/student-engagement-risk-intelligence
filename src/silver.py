"""
Silver layer -- The Dropout Signal
===================================
Reads the Bronze Delta table, cleans nulls, and engineers: semester-on-
semester grade delta, absenteeism trend, and a financial stress index.
Writes a cleaned, feature-rich Silver Delta table.

Run: python -m src.silver
"""
import numpy as np
import pandas as pd
from deltalake import DeltaTable, write_deltalake

from src import config
from src.column_dictionary import SILVER_FEATURE_DOCS

RAW_FEATURE_COLS = [
    "marital_status", "application_mode", "application_order", "course",
    "daytime_evening_attendance", "previous_qualification",
    "previous_qualification_grade", "nacionality", "mothers_qualification",
    "fathers_qualification", "mothers_occupation", "fathers_occupation",
    "admission_grade", "displaced", "educational_special_needs", "debtor",
    "tuition_fees_up_to_date", "gender", "scholarship_holder",
    "age_at_enrollment", "international",
    "curricular_units_1st_sem_credited", "curricular_units_1st_sem_enrolled",
    "curricular_units_1st_sem_evaluations", "curricular_units_1st_sem_approved",
    "curricular_units_1st_sem_grade", "curricular_units_1st_sem_without_evaluations",
    "curricular_units_2nd_sem_credited", "curricular_units_2nd_sem_enrolled",
    "curricular_units_2nd_sem_evaluations", "curricular_units_2nd_sem_approved",
    "curricular_units_2nd_sem_grade", "curricular_units_2nd_sem_without_evaluations",
    "unemployment_rate", "inflation_rate", "gdp",
]

ENGINEERED_FEATURE_COLS = [
    "grade_delta_sem",
    "approval_rate_1st_sem", "approval_rate_2nd_sem", "approval_rate_delta",
    "absenteeism_rate_1st_sem", "absenteeism_rate_2nd_sem", "absenteeism_trend",
    "financial_stress_index",
]

# Financial stress index weights -- each component is normalized to [0, 1]
# before weighting, so the resulting index is bounded to [0, 1] by construction.
FSI_WEIGHTS = {
    "debtor": 0.25,
    "late_tuition": 0.25,
    "no_scholarship": 0.20,
    "displaced": 0.10,
    "unemployment_norm": 0.10,
    "inflation_norm": 0.10,
}


def _safe_ratio(numer: pd.Series, denom: pd.Series) -> pd.Series:
    return np.where(denom > 0, numer / denom.replace(0, np.nan), 0.0)


def _minmax(s: pd.Series) -> pd.Series:
    lo, hi = s.min(), s.max()
    if hi == lo:
        return pd.Series(0.0, index=s.index)
    return (s - lo) / (hi - lo)


def clean_nulls(df: pd.DataFrame) -> pd.DataFrame:
    before = len(df)
    df = df.dropna(subset=["target"]).copy()
    dropped = before - len(df)
    if dropped:
        print(f"[silver] dropped {dropped} rows with null target")

    numeric_cols = df.select_dtypes(include=[np.number]).columns
    for col in numeric_cols:
        n_null = df[col].isnull().sum()
        if n_null:
            median = df[col].median()
            df[col] = df[col].fillna(median)
            print(f"[silver] filled {n_null} nulls in `{col}` with median={median}")

    categorical_cols = df.select_dtypes(include=["object", "string"]).columns
    for col in categorical_cols:
        n_null = df[col].isnull().sum()
        if n_null:
            mode = df[col].mode().iloc[0]
            df[col] = df[col].fillna(mode)
            print(f"[silver] filled {n_null} nulls in `{col}` with mode={mode!r}")

    return df


def engineer_features(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    # Binary target: Dropout = 1, Enrolled/Graduate = 0.
    df["dropout"] = (df["target"].str.strip().str.lower() == "dropout").astype(int)

    # --- Semester-on-semester grade delta ---
    df["grade_delta_sem"] = (
        df["curricular_units_2nd_sem_grade"] - df["curricular_units_1st_sem_grade"]
    )

    # --- Approval-rate delta (supporting context for the grade delta) ---
    df["approval_rate_1st_sem"] = _safe_ratio(
        df["curricular_units_1st_sem_approved"], df["curricular_units_1st_sem_enrolled"]
    )
    df["approval_rate_2nd_sem"] = _safe_ratio(
        df["curricular_units_2nd_sem_approved"], df["curricular_units_2nd_sem_enrolled"]
    )
    df["approval_rate_delta"] = df["approval_rate_2nd_sem"] - df["approval_rate_1st_sem"]

    # --- Absenteeism trend ---
    # "without evaluations" = enrolled units the student never showed up to
    # be assessed for -- the closest available proxy for absenteeism.
    df["absenteeism_rate_1st_sem"] = _safe_ratio(
        df["curricular_units_1st_sem_without_evaluations"],
        df["curricular_units_1st_sem_enrolled"],
    )
    df["absenteeism_rate_2nd_sem"] = _safe_ratio(
        df["curricular_units_2nd_sem_without_evaluations"],
        df["curricular_units_2nd_sem_enrolled"],
    )
    df["absenteeism_trend"] = df["absenteeism_rate_2nd_sem"] - df["absenteeism_rate_1st_sem"]

    # --- Financial stress index (0-1 composite) ---
    unemployment_norm = _minmax(df["unemployment_rate"])
    inflation_norm = _minmax(df["inflation_rate"])
    df["financial_stress_index"] = (
        FSI_WEIGHTS["debtor"] * df["debtor"]
        + FSI_WEIGHTS["late_tuition"] * (1 - df["tuition_fees_up_to_date"])
        + FSI_WEIGHTS["no_scholarship"] * (1 - df["scholarship_holder"])
        + FSI_WEIGHTS["displaced"] * df["displaced"]
        + FSI_WEIGHTS["unemployment_norm"] * unemployment_norm
        + FSI_WEIGHTS["inflation_norm"] * inflation_norm
    )

    # --- Socioeconomic group (protected attribute for fairness audit) ---
    median_fsi = df["financial_stress_index"].median()
    df["socioeconomic_group"] = np.where(
        df["financial_stress_index"] >= median_fsi, "higher_stress", "lower_stress"
    )

    return df


def build_silver() -> pd.DataFrame:
    dt = DeltaTable(config.BRONZE_PATH)
    df = dt.to_pandas()

    df = clean_nulls(df)
    df = engineer_features(df)

    keep_cols = (
        ["student_id"]
        + RAW_FEATURE_COLS
        + ENGINEERED_FEATURE_COLS
        + ["socioeconomic_group", "target", "dropout"]
    )
    df = df[keep_cols]

    write_deltalake(config.SILVER_PATH, df, mode="overwrite", schema_mode="overwrite")
    print(f"[silver] wrote {len(df)} rows x {df.shape[1]} cols -> {config.SILVER_PATH}")
    return df


def write_feature_doc(df: pd.DataFrame) -> None:
    lines = [
        "# Silver Layer -- Feature Engineering",
        "",
        f"Delta path: `{config.SILVER_PATH}`  ",
        f"Row count: {len(df)}  ",
        "",
        "## Cleaning",
        "- Rows with a null `target` are dropped (no label to train on).",
        "- Remaining numeric nulls are median-imputed per column; categorical "
        "nulls are mode-imputed. The source UCI extract ships with zero nulls, "
        "so this logic is defensive (it activates on noisier real-world or "
        "OULAD-joined extensions of the pipeline).",
        "",
        "## Engineered features",
        "",
        "| Feature | Description |",
        "|---|---|",
    ]
    for col in ["dropout"] + ENGINEERED_FEATURE_COLS + ["socioeconomic_group"]:
        desc = SILVER_FEATURE_DOCS.get(col, "").replace("|", "\\|")
        lines.append(f"| `{col}` | {desc} |")

    lines += [
        "",
        "## Financial stress index weights",
        "",
        "| Component | Weight |",
        "|---|---|",
    ]
    for k, v in FSI_WEIGHTS.items():
        lines.append(f"| {k} | {v} |")

    lines += [
        "",
        f"Socioeconomic group split point: median financial_stress_index "
        f"= {df['financial_stress_index'].median():.4f} "
        f"(>= median -> `higher_stress`, else `lower_stress`).",
        "",
        "## Class balance",
        "",
        f"- Dropout=1: {int(df['dropout'].sum())} ({df['dropout'].mean():.1%})",
        f"- Dropout=0: {int((df['dropout']==0).sum())} ({(1-df['dropout'].mean()):.1%})",
    ]

    out_path = config.REPORTS_DIR / "feature_engineering.md"
    out_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"[silver] feature doc -> {out_path}")


def main():
    df = build_silver()
    write_feature_doc(df)


if __name__ == "__main__":
    main()
