# Architecture

```mermaid
flowchart TD
  Raw[Real UCI CSV + provenance] --> Bronze[Bronze Delta: source fidelity]
  Bronze --> Silver[Silver Delta: semester features]
  Silver --> Legacy[LR / XGBoost retrospective benchmark]
  Legacy --> Tracking[Local MLflow SQLite + artifacts]
  Legacy --> Audit[SHAP + group audit + exploratory mitigation]
  Audit --> Gold[Gold Delta: risk tiers and factors]
  Gold --> API[FastAPI dashboard endpoints]
  Raw --> Contract[Admission allowlist: ten inputs]
  Contract --> Split[60 / 20 / 20 stratified split]
  Split --> Fit[Train-only preprocessing + baseline / CV calibration]
  Fit --> Select[Select by validation Brier score]
  Select --> Evaluate[Untouched test evaluation + subgroups + SHAP]
  Evaluate --> Tracking
  Evaluate --> Bundle[Versioned trusted model + checksum + metadata]
  Bundle --> V1[FastAPI /api/v1/predict and readiness]
  API --> React[React dashboard]
  V1 --> React
```

`src/` contains the local pipeline and `databricks_notebooks/` contains its
optional cloud counterpart. `src/admission.py` implements admission-time
prediction using the raw dataset and train-only preprocessing. The retrospective
and admission workflows have distinct artifact locations, experiment names,
endpoints and dashboard sections because their feature timing differs.

Admission features: application mode, course, previous qualification,
application order, previous qualification grade, admission grade, age at
enrollment, daytime/evening attendance, displaced and international.
Categorical codes use one-hot encoding; numerical fields are imputed/scaled.
Sensitive/proxy variables can still be inferred indirectly; exclusion is not
a fairness guarantee. Gender and scholarship status are reserved for audit.

Splits use seeds 42 and 43; five calibration folds use seed 44. Calibrated
logistic regression averages five fold estimators with sigmoid calibration.
All preprocessing is inside each fitted pipeline. Both candidates use the
same development/test partitions. Validation Brier selects the serving model;
neither test score nor subgroup results alter that choice. The selected
estimator is not refitted on validation data after selection.

The API liveness endpoint `/health` does not load artifacts. Readiness
`/api/v1/health` checks the admission bundle and SHA-256 consistency; missing
or inconsistent bundles return 503. `POST /api/v1/predict` rejects unknown
fields, missing fields, invalid ranges, nonfinite inputs, wrong numeric types
and unsupported categorical codes. It returns a model identifier, timestamp
in evaluation metadata, input contract version, probability, illustrative tier,
threshold and optional probability-space permutation SHAP explanations.

Local MLflow uses a project-absolute SQLite URI and filesystem artifacts.
No tracking server is needed during training. The UI can run separately on
loopback. The MLflow package includes Databricks SDK transitively; that does
not require a Databricks account. Unity Catalog registration SQL is a generated
optional cloud artifact, never a local prerequisite.

Docker Compose uses named volumes, identical `/app` paths and a separate
one-shot training service before API/dashboard startup. Container models are
retrained, not copied from Windows, because MLflow artifact URIs and compiled
dependencies are platform-specific. Docker runtime verification is conditional
on an installed daemon; see `VERIFICATION.md` for actual status.

Artifacts are trusted local files. Joblib can execute code when loading;
checksums catch accidental mismatches but do not authenticate an attacker.
The API has no authentication/rate limiting and is bound to localhost in the
documented workflow. Production institutional deployment needs access controls,
consent/data governance, monitored outcomes and a new local validation study.
