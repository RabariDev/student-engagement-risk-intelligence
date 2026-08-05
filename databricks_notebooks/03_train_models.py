# Databricks notebook source
# MAGIC %md
# MAGIC # 03 - Train Models: Logistic Regression + XGBoost
# MAGIC
# MAGIC Trains both candidates on the Silver table, logs everything to MLflow
# MAGIC (Databricks-managed tracking), and registers the better model to the
# MAGIC **Unity Catalog Model Registry** under a `champion` alias.
# MAGIC
# MAGIC At ~4.4k rows, training happens driver-side via pandas/sklearn/xgboost
# MAGIC rather than distributed Spark ML -- standard practice for a dataset
# MAGIC this size, and it keeps this notebook a direct mirror of `src/train.py`.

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

# Route the Model Registry to Unity Catalog (3-level model names).
import mlflow
mlflow.set_registry_uri("databricks-uc")

# COMMAND ----------

import mlflow.sklearn
import mlflow.xgboost
from mlflow import MlflowClient
from mlflow.models import infer_signature
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, average_precision_score, f1_score,
                              precision_score, recall_score, roc_auc_score)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from xgboost import XGBClassifier

RANDOM_STATE = 42
REGISTERED_MODEL_NAME = f"{catalog}.{schema}.dropout_signal_risk_model"

silver_pd = spark.table(f"{catalog}.{schema}.silver_students").toPandas()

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

# COMMAND ----------

train_df, test_df = train_test_split(
    silver_pd, test_size=0.2, random_state=RANDOM_STATE, stratify=silver_pd["dropout"]
)
X_train, y_train = train_df[FEATURE_COLS], train_df["dropout"]
X_test, y_test = test_df[FEATURE_COLS], test_df["dropout"]


def compute_metrics(y_true, y_pred, y_proba):
    return {
        "accuracy": accuracy_score(y_true, y_pred),
        "precision": precision_score(y_true, y_pred, zero_division=0),
        "recall": recall_score(y_true, y_pred, zero_division=0),
        "f1": f1_score(y_true, y_pred, zero_division=0),
        "roc_auc": roc_auc_score(y_true, y_proba),
        "pr_auc": average_precision_score(y_true, y_proba),
    }


mlflow.set_experiment(f"/Shared/dropout_signal_{catalog}_{schema}")

# COMMAND ----------

# MAGIC %md ## Candidate 1 -- Logistic Regression baseline

# COMMAND ----------

with mlflow.start_run(run_name="logistic_regression_baseline") as run_lr:
    params = dict(max_iter=2000, class_weight="balanced", C=1.0, solver="lbfgs")
    mlflow.log_params({**params, "model_family": "LogisticRegression", "n_features": len(FEATURE_COLS)})

    pipe = Pipeline([("scaler", StandardScaler()), ("clf", LogisticRegression(random_state=RANDOM_STATE, **params))])
    pipe.fit(X_train, y_train)
    y_pred, y_proba = pipe.predict(X_test), pipe.predict_proba(X_test)[:, 1]
    metrics_lr = compute_metrics(y_test, y_pred, y_proba)
    mlflow.log_metrics(metrics_lr)

    signature = infer_signature(X_train, pipe.predict_proba(X_train))
    mlflow.sklearn.log_model(pipe, name="model", signature=signature, input_example=X_train.head(3))
    run_id_lr = run_lr.info.run_id

print(metrics_lr)

# COMMAND ----------

# MAGIC %md ## Candidate 2 -- XGBoost tree model

# COMMAND ----------

with mlflow.start_run(run_name="xgboost_tree") as run_xgb:
    neg, pos = (y_train == 0).sum(), (y_train == 1).sum()
    params = dict(n_estimators=300, max_depth=4, learning_rate=0.05, subsample=0.8,
                  colsample_bytree=0.8, scale_pos_weight=neg / pos, eval_metric="logloss",
                  random_state=RANDOM_STATE)
    mlflow.log_params({**params, "model_family": "XGBoost", "n_features": len(FEATURE_COLS)})

    model = XGBClassifier(**params)
    model.fit(X_train, y_train)
    y_pred, y_proba = model.predict(X_test), model.predict_proba(X_test)[:, 1]
    metrics_xgb = compute_metrics(y_test, y_pred, y_proba)
    mlflow.log_metrics(metrics_xgb)

    signature = infer_signature(X_train, model.predict_proba(X_train))
    mlflow.xgboost.log_model(model, name="model", signature=signature, input_example=X_train.head(3))
    run_id_xgb = run_xgb.info.run_id

print(metrics_xgb)

# COMMAND ----------

# MAGIC %md ## Register the better model to Unity Catalog as `champion`

# COMMAND ----------

if metrics_xgb["roc_auc"] >= metrics_lr["roc_auc"]:
    best_run_id, best_name, best_metrics = run_id_xgb, "xgboost_tree", metrics_xgb
else:
    best_run_id, best_name, best_metrics = run_id_lr, "logistic_regression_baseline", metrics_lr

mv = mlflow.register_model(f"runs:/{best_run_id}/model", REGISTERED_MODEL_NAME)

client = MlflowClient()
client.set_registered_model_alias(REGISTERED_MODEL_NAME, "champion", mv.version)
client.update_model_version(
    name=REGISTERED_MODEL_NAME,
    version=mv.version,
    description=f"Champion for The Dropout Signal. Source run: {best_name} "
                f"(run_id={best_run_id}). Test ROC-AUC={best_metrics['roc_auc']:.4f}.",
)
print(f"Registered {REGISTERED_MODEL_NAME} v{mv.version} as champion (source: {best_name})")

# COMMAND ----------

# Persist the held-out test split as a Delta table so 04/05/06 score the
# exact same out-of-sample population (avoids optimistic in-sample bias).
test_out = spark.createDataFrame(test_df)
(
    test_out.write.format("delta").mode("overwrite").option("overwriteSchema", "true")
    .saveAsTable(f"{catalog}.{schema}.model_test_holdout")
)
print(f"Champion source: {best_name} | metrics: {best_metrics}")
