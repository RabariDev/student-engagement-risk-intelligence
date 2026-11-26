# Databricks notebook source
# MAGIC %md
# MAGIC # 06 - Gold Layer: At-Risk Students
# MAGIC
# MAGIC Assembles the final Gold table: one row per scored student with a
# MAGIC risk score, intervention tier, recommended action, and top-3 SHAP
# MAGIC risk factors. Registered in Unity Catalog.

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

RISK_TIER_THRESHOLDS = {"high": 0.66, "medium": 0.33}
RECOMMENDED_ACTIONS = {
    "high": "Immediate advisor outreach + financial aid / academic support review within 1 week.",
    "medium": "Proactive check-in with academic advisor within 2-3 weeks; monitor next assessment cycle.",
    "low": "Continue routine monitoring; no immediate intervention required.",
}

# COMMAND ----------

from pyspark.sql import functions as F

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

# Score via pandas with the native model rather than mlflow.pyfunc.spark_udf:
# pyfunc's default .predict() returns hard class labels here, not
# probabilities, which would collapse every risk_score to 0.0 or 1.0 and
# erase the tier thresholds. ~885 rows is small enough to collect to pandas.
champion_uri = f"models:/{REGISTERED_MODEL_NAME}@champion"
flavors = mlflow.models.get_model_info(champion_uri).flavors
if "xgboost" in flavors:
    native_model = mlflow.xgboost.load_model(champion_uri)
else:
    native_model = mlflow.sklearn.load_model(champion_uri)

test_pd = spark.table(f"{catalog}.{schema}.model_test_holdout").toPandas()
test_pd["risk_score"] = native_model.predict_proba(test_pd[FEATURE_COLS])[:, 1].round(4)
scored = spark.createDataFrame(test_pd)

scored = scored.withColumn(
    "risk_tier",
    F.when(F.col("risk_score") >= RISK_TIER_THRESHOLDS["high"], "high")
     .when(F.col("risk_score") >= RISK_TIER_THRESHOLDS["medium"], "medium")
     .otherwise("low"),
)

action_map = F.create_map(*[x for tier, action in RECOMMENDED_ACTIONS.items() for x in (F.lit(tier), F.lit(action))])
scored = scored.withColumn("recommended_action", action_map[F.col("risk_tier")])

# COMMAND ----------

factors = spark.table(f"{catalog}.{schema}.shap_top_factors")

gold = (
    scored.select("student_id", "risk_score", "risk_tier", "recommended_action", "target")
    .withColumnRenamed("target", "_validation_only_actual_outcome")
    .join(factors, on="student_id", how="left")
    .withColumn("_scored_at", F.current_timestamp())
    .orderBy(F.col("risk_score").desc())
)

(
    gold.write.format("delta").mode("overwrite").option("overwriteSchema", "true")
    .saveAsTable(f"{catalog}.{schema}.at_risk_students")
)

spark.sql(f"""
COMMENT ON TABLE {catalog}.{schema}.at_risk_students IS
  'Gold output of The Dropout Signal pipeline: one row per scored student
   with risk_score, risk_tier (low/medium/high), recommended_action, and
   top-3 SHAP risk factors.'
""")

print(f"[gold] wrote {gold.count()} rows -> {catalog}.{schema}.at_risk_students")
display(gold.limit(20))

# COMMAND ----------

display(gold.groupBy("risk_tier").count().orderBy(F.desc("risk_tier")))
