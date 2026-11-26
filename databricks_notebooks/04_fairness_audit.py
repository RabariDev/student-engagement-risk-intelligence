# Databricks notebook source
# MAGIC %md
# MAGIC # 04 - Fairness Audit: Demographic Parity + Equal Opportunity
# MAGIC
# MAGIC Loads the `champion` model from the Unity Catalog Model Registry,
# MAGIC scores the held-out test split, and computes demographic parity and
# MAGIC equal opportunity across `gender` and `socioeconomic_group`. Every
# MAGIC disparity found is logged and documented -- nothing is hidden.

# COMMAND ----------

# MAGIC %pip install xgboost
# MAGIC dbutils.library.restartPython()

# COMMAND ----------

dbutils.widgets.text("catalog", "dropout_signal", "Unity Catalog name")
dbutils.widgets.text("schema", "student_success", "Schema name")
catalog = dbutils.widgets.get("catalog")
schema = dbutils.widgets.get("schema")
spark.sql(f"USE CATALOG {catalog}")
spark.sql(f"USE SCHEMA {schema}")

import mlflow
import mlflow.sklearn
import mlflow.xgboost
mlflow.set_registry_uri("databricks-uc")

REGISTERED_MODEL_NAME = f"{catalog}.{schema}.dropout_signal_risk_model"
FOUR_FIFTHS_THRESHOLD = 0.8

# COMMAND ----------

import pandas as pd

# Load the native model rather than the pyfunc flavor: pyfunc's default
# .predict() returns hard class labels here, not probabilities.
champion_uri = f"models:/{REGISTERED_MODEL_NAME}@champion"
flavors = mlflow.models.get_model_info(champion_uri).flavors
if "xgboost" in flavors:
    native_model = mlflow.xgboost.load_model(champion_uri)
else:
    native_model = mlflow.sklearn.load_model(champion_uri)

test_pd = spark.table(f"{catalog}.{schema}.model_test_holdout").toPandas()

RAW_FEATURE_COLS = [
    "marital_status", "application_mode", "application_order", "course",
    "daytime_evening_attendance", "previous_qualification", "previous_qualification_grade",
    "nacionality", "mothers_qualification", "fathers_qualification", "mothers_occupation",
    "fathers_occupation", "admission_grade", "displaced", "educational_special_needs",
    "debtor", "tuition_fees_up_to_date", "gender", "scholarship_holder", "age_at_enrollment",
    "international", "curricular_units_1st_sem_credited", "curricular_units_1st_sem_enrolled",
    "curricular_units_1st_sem_evaluations", "curricular_units_1st_sem_approved",
    "curricular_units_1st_sem_grade", "curricular_units_1st_sem_without_evaluations",
    "curricular_units_2nd_sem_credited", "curricular_units_2nd_sem_enrolled",
    "curricular_units_2nd_sem_evaluations", "curricular_units_2nd_sem_approved",
    "curricular_units_2nd_sem_grade", "curricular_units_2nd_sem_without_evaluations",
    "unemployment_rate", "inflation_rate", "gdp",
]
ENGINEERED_FEATURE_COLS = [
    "grade_delta_sem", "approval_rate_1st_sem", "approval_rate_2nd_sem", "approval_rate_delta",
    "absenteeism_rate_1st_sem", "absenteeism_rate_2nd_sem", "absenteeism_trend", "financial_stress_index",
]
FEATURE_COLS = RAW_FEATURE_COLS + ENGINEERED_FEATURE_COLS

X = test_pd[FEATURE_COLS]
y_proba = native_model.predict_proba(X)[:, 1]

test_pd["y_true"] = test_pd["dropout"]
test_pd["y_pred"] = (y_proba >= 0.5).astype(int)
test_pd["y_proba"] = y_proba
test_pd["gender_label"] = test_pd["gender"].map({0: "female", 1: "male"})

# COMMAND ----------

def group_metrics(df: pd.DataFrame, group_col: str) -> pd.DataFrame:
    rows = []
    for group_val, g in df.groupby(group_col):
        n = len(g)
        base_rate = g["y_true"].mean()
        positive_rate = g["y_pred"].mean()
        pos_actual = g[g["y_true"] == 1]
        tpr = pos_actual["y_pred"].mean() if len(pos_actual) else float("nan")
        neg_actual = g[g["y_true"] == 0]
        fpr = neg_actual["y_pred"].mean() if len(neg_actual) else float("nan")
        flagged = g[g["y_pred"] == 1]
        precision = flagged["y_true"].mean() if len(flagged) else float("nan")
        rows.append({
            "attribute": group_col, "group": str(group_val), "n": n,
            "actual_dropout_rate": round(base_rate, 4),
            "predicted_positive_rate": round(positive_rate, 4),
            "true_positive_rate": round(tpr, 4),
            "false_positive_rate": round(fpr, 4),
            "precision": round(precision, 4),
        })
    return pd.DataFrame(rows)


gender_metrics = group_metrics(test_pd, "gender_label")
gender_metrics["attribute"] = "gender"
ses_metrics = group_metrics(test_pd, "socioeconomic_group")
metrics_pd = pd.concat([gender_metrics, ses_metrics], ignore_index=True)

for attribute, g in metrics_pd.groupby("attribute"):
    pr_max, pr_min = g["predicted_positive_rate"].max(), g["predicted_positive_rate"].min()
    tpr_max, tpr_min = g["true_positive_rate"].max(), g["true_positive_rate"].min()
    idx = metrics_pd["attribute"] == attribute
    metrics_pd.loc[idx, "demographic_parity_gap"] = round(pr_max - pr_min, 4)
    metrics_pd.loc[idx, "demographic_parity_ratio"] = round(pr_min / pr_max, 4) if pr_max > 0 else float("nan")
    metrics_pd.loc[idx, "equal_opportunity_gap"] = round(tpr_max - tpr_min, 4)
    metrics_pd.loc[idx, "equal_opportunity_ratio"] = round(tpr_min / tpr_max, 4) if tpr_max > 0 else float("nan")
    metrics_pd.loc[idx, "passes_four_fifths_rule_dp"] = (pr_min / pr_max if pr_max > 0 else 0) >= FOUR_FIFTHS_THRESHOLD

# COMMAND ----------

fairness_df = spark.createDataFrame(metrics_pd)
(
    fairness_df.write.format("delta").mode("overwrite").option("overwriteSchema", "true")
    .saveAsTable(f"{catalog}.{schema}.fairness_metrics")
)
display(fairness_df)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Honest findings
# MAGIC Any group with `passes_four_fifths_rule_dp = false` or a materially
# MAGIC nonzero `equal_opportunity_gap` should be written up in prose here,
# MAGIC exactly as `reports/fairness_audit.md` does for the local run --
# MAGIC do not hide a disparity because the table technically has the numbers.
# MAGIC See that report for the full narrative template (base-rate context,
# MAGIC which group is under-protected, and recommended mitigation).
