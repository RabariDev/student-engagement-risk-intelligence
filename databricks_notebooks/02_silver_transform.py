# Databricks notebook source
# MAGIC %md
# MAGIC # 02 - Silver Layer: Clean + Feature Engineering
# MAGIC
# MAGIC Reads Bronze, cleans nulls, and engineers: semester-on-semester grade
# MAGIC delta, absenteeism trend, and a financial stress index. Native
# MAGIC PySpark + Unity Catalog mirror of `src/silver.py`.

# COMMAND ----------

dbutils.widgets.text("catalog", "dropout_signal", "Unity Catalog name")
dbutils.widgets.text("schema", "student_success", "Schema name")
catalog = dbutils.widgets.get("catalog")
schema = dbutils.widgets.get("schema")
spark.sql(f"USE CATALOG {catalog}")
spark.sql(f"USE SCHEMA {schema}")

# COMMAND ----------

from pyspark.sql import functions as F

bronze = spark.table(f"{catalog}.{schema}.bronze_students")

# COMMAND ----------

# MAGIC %md ## Clean nulls
# MAGIC The UCI extract ships with zero nulls, so this logic is defensive --
# MAGIC it activates on noisier real-world extensions of the pipeline.

# COMMAND ----------

df = bronze.dropna(subset=["target"])

numeric_types = ("int", "bigint", "double", "float", "smallint")
numeric_cols = [f.name for f in df.schema.fields if f.dataType.typeName() in numeric_types]
medians = df.approxQuantile(numeric_cols, [0.5], 0.001)
for col, med in zip(numeric_cols, medians):
    if med:
        df = df.fillna({col: med[0]})

# COMMAND ----------

# MAGIC %md ## Engineered features

# COMMAND ----------

FSI_WEIGHTS = dict(debtor=0.25, late_tuition=0.25, no_scholarship=0.20,
                    displaced=0.10, unemployment_norm=0.10, inflation_norm=0.10)

unemployment_bounds = df.agg(F.min("unemployment_rate"), F.max("unemployment_rate")).first()
inflation_bounds = df.agg(F.min("inflation_rate"), F.max("inflation_rate")).first()
u_lo, u_hi = unemployment_bounds[0], unemployment_bounds[1]
i_lo, i_hi = inflation_bounds[0], inflation_bounds[1]

def safe_ratio(numer, denom):
    return F.when(denom > 0, numer / denom).otherwise(F.lit(0.0))

silver = (
    df
    .withColumn("dropout", (F.lower(F.trim(F.col("target"))) == "dropout").cast("int"))
    # --- semester-on-semester grade delta ---
    .withColumn("grade_delta_sem", F.col("curricular_units_2nd_sem_grade") - F.col("curricular_units_1st_sem_grade"))
    # --- approval-rate delta ---
    .withColumn("approval_rate_1st_sem", safe_ratio(F.col("curricular_units_1st_sem_approved"), F.col("curricular_units_1st_sem_enrolled")))
    .withColumn("approval_rate_2nd_sem", safe_ratio(F.col("curricular_units_2nd_sem_approved"), F.col("curricular_units_2nd_sem_enrolled")))
    .withColumn("approval_rate_delta", F.col("approval_rate_2nd_sem") - F.col("approval_rate_1st_sem"))
    # --- absenteeism trend (proxy: enrolled units never evaluated) ---
    .withColumn("absenteeism_rate_1st_sem", safe_ratio(F.col("curricular_units_1st_sem_without_evaluations"), F.col("curricular_units_1st_sem_enrolled")))
    .withColumn("absenteeism_rate_2nd_sem", safe_ratio(F.col("curricular_units_2nd_sem_without_evaluations"), F.col("curricular_units_2nd_sem_enrolled")))
    .withColumn("absenteeism_trend", F.col("absenteeism_rate_2nd_sem") - F.col("absenteeism_rate_1st_sem"))
    # --- financial stress index (0-1 composite) ---
    .withColumn("unemployment_norm", (F.col("unemployment_rate") - F.lit(u_lo)) / F.lit(u_hi - u_lo if u_hi != u_lo else 1.0))
    .withColumn("inflation_norm", (F.col("inflation_rate") - F.lit(i_lo)) / F.lit(i_hi - i_lo if i_hi != i_lo else 1.0))
    .withColumn(
        "financial_stress_index",
        F.lit(FSI_WEIGHTS["debtor"]) * F.col("debtor")
        + F.lit(FSI_WEIGHTS["late_tuition"]) * (F.lit(1) - F.col("tuition_fees_up_to_date"))
        + F.lit(FSI_WEIGHTS["no_scholarship"]) * (F.lit(1) - F.col("scholarship_holder"))
        + F.lit(FSI_WEIGHTS["displaced"]) * F.col("displaced")
        + F.lit(FSI_WEIGHTS["unemployment_norm"]) * F.col("unemployment_norm")
        + F.lit(FSI_WEIGHTS["inflation_norm"]) * F.col("inflation_norm"),
    )
    .drop("unemployment_norm", "inflation_norm")
)

median_fsi = silver.approxQuantile("financial_stress_index", [0.5], 0.001)[0]
silver = silver.withColumn(
    "socioeconomic_group",
    F.when(F.col("financial_stress_index") >= F.lit(median_fsi), "higher_stress").otherwise("lower_stress"),
)

# COMMAND ----------

(
    silver.write.format("delta")
    .mode("overwrite")
    .option("overwriteSchema", "true")
    .saveAsTable(f"{catalog}.{schema}.silver_students")
)
print(f"[silver] wrote {silver.count()} rows -> {catalog}.{schema}.silver_students")
display(silver.select("student_id", "grade_delta_sem", "absenteeism_trend", "financial_stress_index", "socioeconomic_group", "dropout").limit(10))
