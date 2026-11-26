# Running on a Databricks cluster

The `databricks_notebooks/` directory is a native PySpark + Unity Catalog
mirror of the local pipeline in `src/`. It has been validated end-to-end on a
live workspace; exported results live in `reports/databricks_cluster_run/`.

## Setup

1. Notebook 01 fetches the UCI dataset directly from its public archive URL —
   no upload needed. For the bonus notebook, upload the extracted OULAD CSVs
   to a Unity Catalog Volume (e.g. `dropout_signal.raw_data.oulad`) via
   Catalog Explorer.
2. Import `databricks_notebooks/01_bronze_ingest.py` through
   `06_gold_output.py` (and `07_bonus_oulad_enrichment.py` if desired) using
   **Import**, not copy/paste, so the `# COMMAND ----------` markers are
   parsed as real cell boundaries.
3. Set the `catalog` / `schema` / `source_path` widgets on notebook 01 and run
   01 → 06 in order with **Run All** — each notebook reads the previous
   notebook's Unity Catalog table. MLflow tracking and the Model Registry
   route to Databricks-managed / Unity Catalog automatically inside a
   workspace.
4. Notebooks 03–07 each install `xgboost` themselves (`%pip install xgboost`)
   in their first cell, since `%pip` is scoped per notebook session — this
   can't be skipped even if another notebook already installed it on the same
   cluster.

## Known differences from the local run

Metrics differ slightly from the local `src/` run — expected variance from
Spark's distributed execution vs. pandas' single-machine behavior, not a bug.
Sample sizes match exactly (see `reports/databricks_cluster_run/`).

Two implementation issues were caught while validating on a live cluster,
both fixed in the notebooks:

- `mlflow.pyfunc`'s default `.predict()` on the registered XGBoost model
  returns hard 0/1 class labels, not probabilities. Fixed by loading the
  native model and calling `.predict_proba()` directly.
- `%pip install xgboost` is scoped per notebook session, not cluster-wide, so
  every notebook that needs it installs it independently.
