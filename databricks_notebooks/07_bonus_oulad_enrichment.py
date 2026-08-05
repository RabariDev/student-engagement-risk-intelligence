# Databricks notebook source
# MAGIC %md
# MAGIC # 07 - [Bonus] OULAD Enrichment: VLE Clickstream Engagement
# MAGIC
# MAGIC Stretch goal: join VLE (Virtual Learning Environment) clickstream
# MAGIC logs to add engagement-based features to the dropout signal.
# MAGIC
# MAGIC **Scope note**: OULAD is a separate dataset (~26k Open University
# MAGIC students) with its own identifier space -- it is *not* joined onto the
# MAGIC core UCI-dataset pipeline's students (notebooks 01-06). This notebook
# MAGIC stands up a parallel Bronze -> Silver -> model pipeline applying the
# MAGIC same engagement-signal methodology to OULAD's own 10.6M-row
# MAGIC `studentVle` clickstream log, which is exactly the kind of workload
# MAGIC Spark (rather than local pandas) is built for.

# COMMAND ----------

# MAGIC %pip install xgboost
# MAGIC dbutils.library.restartPython()

# COMMAND ----------

dbutils.widgets.text("catalog", "dropout_signal", "Unity Catalog name")
dbutils.widgets.text("schema", "student_success", "Schema name")
dbutils.widgets.text("oulad_path", "/Volumes/dropout_signal/raw_data/oulad", "Path to extracted OULAD CSVs")
catalog = dbutils.widgets.get("catalog")
schema = dbutils.widgets.get("schema")
oulad_path = dbutils.widgets.get("oulad_path")

spark.sql(f"USE CATALOG {catalog}")
spark.sql(f"USE SCHEMA {schema}")

# COMMAND ----------

# MAGIC %md ## Bronze: ingest the 7 raw OULAD tables

# COMMAND ----------

RAW_TABLES = ["courses", "vle", "studentInfo", "studentRegistration",
              "assessments", "studentAssessment", "studentVle"]

frames = {}
for name in RAW_TABLES:
    df = spark.read.option("header", True).option("inferSchema", True).csv(f"{oulad_path}/{name}.csv")
    (
        df.write.format("delta").mode("overwrite").option("overwriteSchema", "true")
        .saveAsTable(f"{catalog}.{schema}.oulad_bronze_{name}")
    )
    frames[name] = df
    print(f"[oulad-bronze] {name}: {df.count()} rows -> {catalog}.{schema}.oulad_bronze_{name}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Silver: clickstream engagement features
# MAGIC
# MAGIC This is the 10.6M-row aggregation that makes OULAD a stretch goal
# MAGIC rather than the core pipeline (a naive multi-table join takes hours on
# MAGIC a single machine) -- on a Spark cluster it is a groupBy over an
# MAGIC already-partitioned DataFrame and runs in a couple of minutes.

# COMMAND ----------

from pyspark.sql import functions as F

ENROLL_KEYS = ["code_module", "code_presentation", "id_student"]
student_vle = frames["studentVle"]

agg = student_vle.groupBy(*ENROLL_KEYS).agg(
    F.sum("sum_click").alias("total_clicks"),
    F.countDistinct("date").alias("n_active_days"),
    F.countDistinct("id_site").alias("n_materials_accessed"),
    F.min("date").alias("first_active_date"),
    F.max("date").alias("last_active_date"),
).withColumn("avg_clicks_per_active_day", F.col("total_clicks") / F.col("n_active_days"))

# Early-vs-late engagement trend: split each enrollment's own active date
# range in half and compare click volume before/after the midpoint -- the
# OULAD analogue of the core pipeline's absenteeism_trend.
with_mid = student_vle.join(agg.select(*ENROLL_KEYS, "first_active_date", "last_active_date"), on=ENROLL_KEYS)
with_mid = with_mid.withColumn("mid_date", (F.col("first_active_date") + F.col("last_active_date")) / 2)
with_mid = with_mid.withColumn("period", F.when(F.col("date") < F.col("mid_date"), "early").otherwise("late"))

period_clicks = (
    with_mid.groupBy(*ENROLL_KEYS, "period").agg(F.sum("sum_click").alias("clicks"))
    .groupBy(*ENROLL_KEYS)
    .pivot("period", ["early", "late"])
    .agg(F.first("clicks"))
    .na.fill(0, subset=["early", "late"])
    .withColumn("engagement_trend", F.col("late") - F.col("early"))
    .select(*ENROLL_KEYS, "engagement_trend")
)

engagement = agg.join(period_clicks, on=ENROLL_KEYS, how="left")

# COMMAND ----------

# MAGIC %md ## Silver: assessment + registration features, then join to demographics

# COMMAND ----------

assessments = frames["assessments"]
student_assessment = frames["studentAssessment"]

required = assessments.groupBy("code_module", "code_presentation").count().withColumnRenamed("count", "n_required")
sa = student_assessment.join(assessments, on="id_assessment", how="left")
submitted = sa.groupBy(*ENROLL_KEYS).agg(
    F.count("id_assessment").alias("n_submitted"),
    F.avg("score").alias("avg_score"),
    F.sum(F.when(F.col("date_submitted") > F.col("date"), 1).otherwise(0)).alias("late_submissions"),
).join(required, on=["code_module", "code_presentation"], how="left")
submitted = submitted.withColumn(
    "submission_rate", F.least(F.col("n_submitted") / F.col("n_required"), F.lit(1.0))
)

reg = frames["studentRegistration"]
reg = (
    reg.withColumn("registered_late", (F.coalesce(F.col("date_registration"), F.lit(0)) > 0).cast("int"))
    .withColumn("withdrew_before_end", F.col("date_unregistration").isNotNull().cast("int"))
)

info = frames["studentInfo"].withColumn("dropout", (F.col("final_result") == "Withdrawn").cast("int"))

silver = (
    info
    .join(reg.select(*ENROLL_KEYS, "date_registration", "registered_late", "withdrew_before_end"), on=ENROLL_KEYS, how="left")
    .join(engagement, on=ENROLL_KEYS, how="left")
    .join(submitted.select(*ENROLL_KEYS, "n_submitted", "n_required", "submission_rate", "avg_score", "late_submissions"), on=ENROLL_KEYS, how="left")
)

fill_cols = ["total_clicks", "n_active_days", "n_materials_accessed", "avg_clicks_per_active_day",
             "engagement_trend", "n_submitted", "n_required", "submission_rate", "avg_score",
             "late_submissions", "date_registration"]
silver = silver.na.fill(0, subset=fill_cols)
silver = silver.withColumn(
    "enrollment_id",
    F.concat_ws("_", F.col("code_module"), F.col("code_presentation"), F.col("id_student")),
)

(
    silver.write.format("delta").mode("overwrite").option("overwriteSchema", "true")
    .saveAsTable(f"{catalog}.{schema}.oulad_silver_students")
)
print(f"[oulad-silver] wrote {silver.count()} rows -> {catalog}.{schema}.oulad_silver_students")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Bonus model: proves the engagement features carry real signal
# MAGIC
# MAGIC `withdrew_before_end` is deliberately excluded from features -- OULAD
# MAGIC sets `final_result='Withdrawn'` precisely when a withdrawal date is
# MAGIC recorded, so it is a restatement of the target, not a predictor.

# COMMAND ----------

import mlflow
import mlflow.xgboost
mlflow.set_registry_uri("databricks-uc")

import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, average_precision_score, f1_score, precision_score, recall_score, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from xgboost import XGBClassifier

silver_pd = silver.toPandas()

CATEGORICAL_COLS = ["gender", "region", "highest_education", "imd_band", "age_band", "disability", "code_module"]
NUMERIC_FEATURE_COLS = ["num_of_prev_attempts", "studied_credits", "registered_late",
                         "total_clicks", "n_active_days", "n_materials_accessed", "avg_clicks_per_active_day",
                         "engagement_trend", "n_submitted", "n_required", "submission_rate", "avg_score", "late_submissions"]

encoded = pd.get_dummies(silver_pd[CATEGORICAL_COLS], dummy_na=True)
X = pd.concat([silver_pd[NUMERIC_FEATURE_COLS].reset_index(drop=True), encoded.reset_index(drop=True)], axis=1)
import re
X.columns = [re.sub(r"[\[\]<]", "_", str(c)) for c in X.columns]  # XGBoost rejects [, ], <
y = silver_pd["dropout"].reset_index(drop=True)

X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)

mlflow.set_experiment(f"/Shared/dropout_signal_{catalog}_{schema}_oulad_bonus")

with mlflow.start_run(run_name="oulad_xgboost_tree"):
    neg, pos = (y_train == 0).sum(), (y_train == 1).sum()
    model = XGBClassifier(n_estimators=300, max_depth=4, learning_rate=0.05, subsample=0.8,
                           colsample_bytree=0.8, scale_pos_weight=neg / pos, eval_metric="logloss", random_state=42)
    model.fit(X_train, y_train)
    y_pred, y_proba = model.predict(X_test), model.predict_proba(X_test)[:, 1]
    metrics = {
        "accuracy": accuracy_score(y_test, y_pred), "precision": precision_score(y_test, y_pred, zero_division=0),
        "recall": recall_score(y_test, y_pred, zero_division=0), "f1": f1_score(y_test, y_pred, zero_division=0),
        "roc_auc": roc_auc_score(y_test, y_proba), "pr_auc": average_precision_score(y_test, y_proba),
    }
    mlflow.log_params({"model_family": "XGBoost", "n_features": X.shape[1]})
    mlflow.log_metrics(metrics)
    mlflow.xgboost.log_model(model, name="model", input_example=X_train.head(3))

print(metrics)
