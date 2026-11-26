# Setup audit — 26 November 2026

Audited extracted project root: `The-Dropout-Signal-main/The-Dropout-Signal-main`.
The outer extraction directory contains the actual source directory. No
project AGENTS.md was found. The archive has no `.git`; Git originally
resolved to the unrelated `C:/Users/Dev` repository. Project Git must be
initialized in the inner directory, with no parent repository changes.

## Existing implementation

| Component | Files | Findings |
|---|---|---|
| Bronze | `src/bronze.py`, `column_dictionary.py`, `utils.py` | Real bundled semicolon CSV; column normalization, row-order IDs, ingestion metadata; real delta-rs table. |
| Silver | `src/silver.py` | Null cleaning; 36 raw inputs and eight engineered semester/financial features; target Dropout versus Enrolled/Graduate; global min/max and imputation before split. |
| Training | `src/train.py` | LR and XGBoost, 30 randomized candidates × 5 folds per family, 80/20 stratified split; SQLite MLflow tracking, registry alias, joblib and holdout artifacts. |
| Explainability | `src/explain.py` | Tree SHAP or model-agnostic SHAP, global charts, per-record top-three signed factors. |
| Fairness | `src/fairness.py`, `fairness_mitigation.py` | Demographic parity and TPR/FPR across gender and derived financial-stress groups; exploratory group thresholds fit on half the original test set. |
| Gold | `src/gold.py` | Scores heldout rows, tiers 0.33/0.66, support suggestions, explanations; actual outcomes explicitly validation-only. |
| Dashboard | `dashboard/backend/main.py`, `dashboard/frontend/src/` | FastAPI reads generated outputs; React/TypeScript/Vite, existing risk, performance, explanation and fairness components; optional OULAD status. |
| Cloud mirror | `databricks_notebooks/01`–`07`, `docs/databricks_setup.md` | PySpark, `dbutils`, Unity Catalog, workspace paths and managed MLflow. Optional; not required for the local pipeline. |
| Optional cohort | `src/bonus_oulad.py` | Separate OULAD CSVs absent. All-course engagement aggregation lacks an early cutoff. Withdrawal indicator excluded, but future click/assessment aggregates still invalidate admission-time interpretation. |
| Evidence | `DOCUMENT.md`, bundled PDF, `reports/`, exported Databricks HTML/CSVs | PDF visually inspected: three-page hackathon brief, including an unrelated credit-risk problem; no extractable text. Narrative/exported claims are upstream evidence, not new execution. Original local reports preserved in `docs/upstream_reports/`. |

## Detected environment

- Windows 11 Home Single Language, OS 10.0.26200; PowerShell 7.6.9.
- CPython 3.13.6; only 3.13 listed by `py -0p`.
- Node 24.22.3 from the desktop runtime; npm initially absent from PATH.
  npm 11.6.2 bootstrapped under `.tools/` from the official npm registry.
- Git 2.52.0.windows.1. `gh` and Docker executable not on PATH.
- Intel i5-13420H, 8 physical / 12 logical cores; approximately 15.7 GiB RAM.
  Initial free physical RAM was approximately 164 MiB, so default ML jobs
  are one and no OULAD 10.6-million-row ingest was attempted.
- Initial C: disk free space was 142,589,132,800 bytes (approximately 132.8 GiB).
- Project `.venv` only; no global Python or npm installs.

## Observed defects and limitations

1. **Installation fails:** original pandas 3.0.3 conflicts with MLflow 3.11.1's
   mandatory `pandas<3`. Actual pip dry-run returned ResolutionImpossible.
   Pin changed to pandas 2.3.3, with original config retained.
   The first actual pipeline run also exposed `select_dtypes(include=['str'])`
   incompatibility in Silver. Changed to pandas' explicit `string` dtype and
   added a regression test for null cleaning.
2. **Prediction-time ambiguity:** first/second-semester outcomes cannot be
   available at admission. Original model retained as retrospective benchmark.
   New independent admission model reads raw records using ten explicit inputs.
3. **Evaluation reuse:** upstream champion chosen by test ROC-AUC, so its test
   set participates in model selection. New path selects on validation Brier
   and reserves 885 test records for reporting.
4. **Preprocessing leakage:** Silver fits global imputation/normalization and
   financial-stress median before splitting. New path fits preprocessing inside
   training/calibration folds, without Silver-derived inputs. The bundled data
   has no nulls, but global normalization still warrants disclosure.
5. **Calibration:** original class-balanced models are not probability
   calibrated; operational-looking risk tiers are unvalidated heuristics.
6. **Serving:** original API has liveness but no inference endpoint/readiness
   contract; missing pipeline artifacts can raise server errors. Added v1
   inference, readiness, errors and integration coverage. Legacy read endpoints
   still require the original pipeline outputs.
7. **Responsible AI:** gender is an upstream model input; financial-stress
   groups are engineered proxies, not verified socioeconomic status. Group
   parity checks are descriptive screening, not proof of fairness or legality.
8. **OULAD absent:** optional bonus run requires separately sourced real data.
   No synthetic replacement and no claims of a locally reproduced bonus score.
9. **Frontend audit:** initial npm audit reported three high-severity affected
   packages. Compatible audit fixes and final build results are in verification evidence.
10. **Portability:** absolute MLflow artifact locations are machine-specific;
    retrain in each environment. Container train/API/tracking share `/app` paths.

## Licence and publication

Upstream MIT copyright (2026 DEADSERPENT) retained verbatim. Dataset attribution
and separate CC BY 4.0 terms are in `DATA_LICENSE.md`; UCI official source was
consulted. GitHub connector authenticates as RabariDev; target lookup returned
404. That does not itself create a repository. Publication must check creation
capability and authentication without exposing credentials, and never force-push.
The initial publication imported upstream commit
`f42e3b5d62cd570f2a693f1dbca53810d04a5d8c` as its parent. That history is now
retained on the non-default `main` backup branch and in a local Git bundle.
The default `codex/standalone-history` branch starts with an identical project
snapshot authored by RabariDev and no inherited parents; see `PUBLICATION.md`.
The unrelated parent `C:/Users/Dev` repository is untouched. Software source
acknowledgements and required copyright notices remain in `NOTICE.md` / `LICENSE`.

## Evidence policy

`docs/UPSTREAM_README.md`, `DOCUMENT.md`, the original PDF and
`docs/upstream_reports/` preserve upstream statements. New measured results
are stored in `reports/admission_evaluation.json`, `reports/data_provenance.json`
and `VERIFICATION.md`. `reports/` local pipeline files are regenerated when run.
`reports/source_inventory.json` records hashes of the inspected Windows working
tree bytes; Git line-ending normalization can produce different blob bytes.
Final publication is verified in `PUBLICATION.md`.
