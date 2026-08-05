# Databricks notebook source
# MAGIC %md
# MAGIC # 05 - SHAP Explainability
# MAGIC
# MAGIC Runs SHAP on the champion model against the held-out test split and
# MAGIC surfaces the top 3 risk factors per student. Requires `shap` on the
# MAGIC cluster (`%pip install shap` if not already on the image).

# COMMAND ----------

# MAGIC %pip install shap xgboost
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
TOP_N_FACTORS = 3

# COMMAND ----------

import numpy as np
import pandas as pd
import shap

# Mirrors src/column_dictionary.py's FRIENDLY_LABELS so every feature has
# a human-readable name in the SHAP output, not just a snake_case column.
FRIENDLY_LABELS = {
    "marital_status": "Marital status",
    "application_mode": "Application mode",
    "application_order": "Application order preference",
    "course": "Degree course",
    "daytime_evening_attendance": "Daytime vs evening attendance",
    "previous_qualification": "Previous qualification level",
    "previous_qualification_grade": "Previous qualification grade",
    "nacionality": "Nationality",
    "mothers_qualification": "Mother's education level",
    "fathers_qualification": "Father's education level",
    "mothers_occupation": "Mother's occupation",
    "fathers_occupation": "Father's occupation",
    "admission_grade": "Admission grade",
    "displaced": "Displaced from home region",
    "educational_special_needs": "Educational special needs",
    "debtor": "Outstanding debt with institution",
    "tuition_fees_up_to_date": "Tuition payments up to date",
    "gender": "Gender",
    "scholarship_holder": "Scholarship holder status",
    "age_at_enrollment": "Age at enrollment",
    "international": "International student status",
    "curricular_units_1st_sem_credited": "1st-sem units credited",
    "curricular_units_1st_sem_enrolled": "1st-sem units enrolled",
    "curricular_units_1st_sem_evaluations": "1st-sem units evaluated",
    "curricular_units_1st_sem_approved": "1st-sem units passed",
    "curricular_units_1st_sem_grade": "1st-semester grade average",
    "curricular_units_1st_sem_without_evaluations": "1st-sem units missed evaluation",
    "curricular_units_2nd_sem_credited": "2nd-sem units credited",
    "curricular_units_2nd_sem_enrolled": "2nd-sem units enrolled",
    "curricular_units_2nd_sem_evaluations": "2nd-sem units evaluated",
    "curricular_units_2nd_sem_approved": "2nd-sem units passed",
    "curricular_units_2nd_sem_grade": "2nd-semester grade average",
    "curricular_units_2nd_sem_without_evaluations": "2nd-sem units missed evaluation",
    "unemployment_rate": "National unemployment rate",
    "inflation_rate": "National inflation rate",
    "gdp": "National GDP growth",
    "grade_delta_sem": "Semester-on-semester grade delta",
    "approval_rate_1st_sem": "1st-semester approval rate",
    "approval_rate_2nd_sem": "2nd-semester approval rate",
    "approval_rate_delta": "Approval-rate trend",
    "absenteeism_rate_1st_sem": "1st-semester absenteeism rate",
    "absenteeism_rate_2nd_sem": "2nd-semester absenteeism rate",
    "absenteeism_trend": "Absenteeism trend",
    "financial_stress_index": "Financial stress index",
}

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

champion_uri = f"models:/{REGISTERED_MODEL_NAME}@champion"
flavors = mlflow.models.get_model_info(champion_uri).flavors
if "xgboost" in flavors:
    native_model = mlflow.xgboost.load_model(champion_uri)
else:
    native_model = mlflow.sklearn.load_model(champion_uri)

test_pd = spark.table(f"{catalog}.{schema}.model_test_holdout").toPandas()
X = test_pd[FEATURE_COLS].reset_index(drop=True)

# COMMAND ----------

from xgboost import XGBClassifier
from sklearn.pipeline import Pipeline

if isinstance(native_model, XGBClassifier):
    explainer = shap.TreeExplainer(native_model)
    shap_values = explainer(X)
elif isinstance(native_model, Pipeline):
    background = shap.sample(X, min(100, len(X)), random_state=42)
    f = lambda data: native_model.predict_proba(pd.DataFrame(data, columns=X.columns))[:, 1]
    explainer = shap.Explainer(f, background, feature_names=list(X.columns))
    shap_values = explainer(X)
else:
    explainer = shap.Explainer(native_model, X)
    shap_values = explainer(X)

# COMMAND ----------

values = shap_values.values
rows = []
for i in range(len(X)):
    abs_vals = np.abs(values[i])
    top_idx = np.argsort(abs_vals)[::-1][:TOP_N_FACTORS]
    row = {"student_id": test_pd.loc[i, "student_id"]}
    for rank, idx in enumerate(top_idx, start=1):
        fname = X.columns[idx]
        sv = float(values[i, idx])
        raw_val = X.iloc[i][fname]
        direction = "increases risk" if sv > 0 else "decreases risk"
        label = FRIENDLY_LABELS.get(fname, fname)
        row[f"factor_{rank}_name"] = fname
        row[f"factor_{rank}_label"] = label
        row[f"factor_{rank}_shap_value"] = round(sv, 5)
        row[f"factor_{rank}_direction"] = direction
        row[f"factor_{rank}_summary"] = f"{label} ({direction}; value={raw_val:.2f})"
    rows.append(row)

factors_pd = pd.DataFrame(rows)
factors_df = spark.createDataFrame(factors_pd)
(
    factors_df.write.format("delta").mode("overwrite").option("overwriteSchema", "true")
    .saveAsTable(f"{catalog}.{schema}.shap_top_factors")
)
display(factors_df.limit(10))

# COMMAND ----------

# MAGIC %md
# MAGIC Global feature importance: `shap.summary_plot(shap_values, X, plot_type="bar")`
# MAGIC and `shap.summary_plot(shap_values, X)` render inline in a Databricks
# MAGIC notebook cell the same way they do locally (see `reports/shap_*.png`
# MAGIC for the reference plots from the local run).
