# Databricks Cluster Run -- Exported Evidence

Raw exports pulled from the actual Databricks workspace after
running `databricks_notebooks/01` through `07` end-to-end on a live cluster
(Unity Catalog, `dropout_signal.student_success`). Captured 2026-08-05.

Every `*.csv` is a `display()` output downloaded directly from a notebook
cell; every `*.html` is that notebook's full static export.

## Why these numbers differ slightly from `reports/*.md`

The markdown reports elsewhere in `reports/` come from the **local**
pipeline (`src/`, deltalake + pandas/sklearn/xgboost). These come from the
**Databricks** mirror (PySpark + Unity Catalog) on the same underlying UCI
dataset, same `random_state`, same feature formulas and thresholds -- but
Spark's distributed execution doesn't reproduce pandas' single-machine
floating-point/ordering behavior bit-for-bit, so the stratified train/test
split lands on slightly different rows. Sample sizes match exactly
(e.g. gender n=564/321, socioeconomic n=462/423); the metrics themselves are
close but not identical -- expected variance, not a bug.

| | Local (`reports/gold_table_summary.md`) | Databricks (this run) |
|---|---|---|
| High / medium / low | 251 / 117 / 517 | 258 / 97 / 530 |
| Total scored | 885 | 885 |

## What this proves

`06_gold_output_top_rows.csv` and `06_gold_output_tier_summary.csv` show
genuine continuous `risk_score` values (0.999, 0.9983, ...) and a nonzero
medium-tier count (97) -- confirming the `mlflow.pyfunc` hard-label bug
(predict() returning 0/1 instead of predict_proba(), which would have
collapsed every score to exactly 0.0 or 1.0) is fixed and the notebooks run
correctly end-to-end on a real cluster, not just locally.
