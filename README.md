# Student Engagement Risk Intelligence

[Published repository](https://github.com/RabariDev/student-engagement-risk-intelligence) ·
[Verification receipt](PUBLICATION.md)

A locally executable ML engineering portfolio: real student outcome data,
Delta Lake Bronze/Silver/Gold layers, MLflow tracking/registry, model evaluation,
SHAP, subgroup audits, FastAPI and React.

Maintained by **RabariDev**.

## Platform capabilities

The platform combines a seven-stage Bronze/Silver/Gold pipeline with an
admission-time prediction service. It includes calibrated model comparison,
separate training/validation/test partitions, calibration and subgroup metrics,
versioned prediction and health endpoints, strict input validation, automated
API tests, dashboard explanations, Windows setup, Docker configuration and a
reproducible smoke runner. See `IMPROVEMENTS.md` for implementation details
and `SETUP_AUDIT.md` for environment findings.

## Dataset and prediction timing

Real data: [Predict Students' Dropout and Academic Success, UCI 697](https://doi.org/10.24432/C5MC89),
4,424 records, 36 source features and three outcomes. Creators: Realinho,
Vieira Martins, Machado and Baptista (2021). Dataset licence:
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), separate from MIT
software. The bundled CSV matches the official download's parsed records;
only line endings differ. Attribution: `DATA_LICENSE.md`; hashes:
`reports/data_provenance.json`. No synthetic evaluation data are substituted.

The retrospective benchmark uses both semesters, global Silver transformations and
test-based champion selection. It is a retrospective demonstration. The
admission model uses ten allowlisted enrollment inputs, train-only preprocessing,
baseline/calibrated logistic regression and validation Brier score for selection
before test evaluation. See `docs/FEATURE_AVAILABILITY.md`. Static UCI records
are not real-time engagement measurements.

## Architecture

```mermaid
flowchart LR
  CSV[Real UCI CSV] --> Bronze[Bronze Delta]
  Bronze --> Silver[Silver Delta]
  Silver --> Benchmark[Retrospective LR / XGBoost]
  Benchmark --> Audit[SHAP + fairness]
  Audit --> Gold[Gold Delta]
  CSV --> Admission[Admission allowlist + 60/20/20 split]
  Admission --> Models[Baseline / calibrated LR]
  Models --> Evaluation[Validation selection + test evaluation]
  Benchmark --> MLflow[Local MLflow]
  Evaluation --> MLflow
  Evaluation --> V1[Versioned inference API]
  Gold --> API[Dashboard API]
  V1 --> Dashboard[React dashboard]
  API --> Dashboard
```

Details: `ARCHITECTURE.md`. Databricks notebooks provide an optional cloud
mirror; local execution requires no paid cloud service.

## Setup and training

Verified host: Windows 11, Python 3.13.6, Node 24.22.3, npm 11.6.2,
Git 2.52.0. Clone your repository and enter its root:

```powershell
git clone https://github.com/RabariDev/student-engagement-risk-intelligence.git
cd student-engagement-risk-intelligence
```

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
$env:PYTHONUTF8 = '1'
$env:OMP_NUM_THREADS = '1'
$env:ML_JOBS = '1'
.\.venv\Scripts\python.exe scripts/verify_data.py
.\.venv\Scripts\python.exe run_pipeline.py
.\.venv\Scripts\python.exe -m src.admission
.\.venv\Scripts\python.exe -m pytest -q
```

Full guide: `SETUP_WINDOWS.md`. Activation is optional.
`requirements-lock-windows.txt` records tested transitive versions;
`requirements.upstream.txt` preserves the incompatible original pins for audit.

Start API from project root:

```powershell
.\.venv\Scripts\python.exe -m uvicorn dashboard.backend.main:app --host 127.0.0.1 --port 8000
```

Start React in a separate terminal from `dashboard/frontend`:

```powershell
npm ci
npm run dev -- --host 127.0.0.1
```

If Node exists without npm, use `scripts/bootstrap_npm.py` and the project-local
npm commands in `SETUP_WINDOWS.md`. Open [dashboard](http://127.0.0.1:5173)
and [API docs](http://127.0.0.1:8000/docs).

## Inference

`GET /health`: liveness. `GET /api/v1/health`: admission readiness.
`GET /api/v1/evaluation`: aggregate measured evidence.
`POST /api/v1/predict` accepts this real public UCI example:

```json
{
  "features": {
    "application_mode": 17, "course": 171, "previous_qualification": 1,
    "application_order": 5, "previous_qualification_grade": 122.0,
    "admission_grade": 127.3, "age_at_enrollment": 20,
    "daytime_evening_attendance": 1, "displaced": 1, "international": 0
  },
  "explain": true
}
```

The response includes probability, illustrative risk tier, model checksum,
prediction-time contract, limitations and three probability-space SHAP factors.
Invalid/missing/extra inputs or unsupported codes return 422; unavailable
artifacts return 503. The dashboard admission panel uses the same endpoint.

## Verified results and reproducibility

Actual local results are in `VERIFICATION.md` and
`reports/admission_evaluation.json`: precision, recall, F1, average precision
(PR-AUC), ROC-AUC, confusion matrices, Brier/log loss, calibration bins/ECE and
subgroup counts/TPR/FPR. Retrospective benchmark results are reported separately
because feature timing and selection methodology differ.

Measured on 885 test records on 26 November 2026:

| Model | ROC-AUC | PR-AUC | Precision | Recall | F1 | Brier |
|---|---|---|---|---|---|---|
| Admission LR (selected) | 0.7491 | 0.5967 | 0.6623 | 0.3592 | 0.4658 | 0.1800 |
| Admission calibrated LR | 0.7491 | 0.5969 | 0.6739 | 0.3275 | 0.4408 | 0.1805 |
| Retrospective XGBoost | 0.9393 | 0.9110 | 0.7933 | 0.8380 | 0.8151 | Not evaluated |

The admission baseline won validation Brier (0.185540 versus 0.185828).
Its recall at threshold 0.5 is only 35.9%; this is an important limitation
for outreach screening. The retrospective model has later information and
test-based selection, so its larger score is not a fair admission-time comparison.

Local checks: 17 tests passed; seven-stage pipeline completed; admission
training/explanations completed; resumed smoke passed; 19 real HTTP checks
passed; desktop/mobile browser prediction and validation checks passed.
Docker was unavailable. Exact methodology and observed errors: `VERIFICATION.md`.

Captured local dashboard (26 November 2026):

![Local dashboard showing both model workflows](docs/screenshots/dashboard-desktop.png)

[Explained admission prediction](docs/screenshots/admission-prediction.png) ·
[Mobile dashboard](docs/screenshots/dashboard-mobile.png)

Reproduce both real-data workflows, tests and the dashboard build:

```powershell
.\.venv\Scripts\python.exe scripts/smoke.py
.\.venv\Scripts\python.exe -m mlflow ui --host 127.0.0.1 --port 5000 --backend-store-uri sqlite:///mlflow_store/mlflow.db
```

Generated student-level outputs, models and tracking databases are excluded
from Git. Seeds, hashes, MLflow run IDs and split membership are persisted
locally; aggregate evidence is published. Optional OULAD inputs are absent:
its historical claims are not reproduced results or external validation of
the fitted UCI model. No uncaptured screenshots are claimed.

Docker configuration is provided in `compose.yaml`; Docker was absent on this
host. Commands and runtime verification status are in `SETUP_WINDOWS.md` and
`VERIFICATION.md`.

## Limitations

Research demonstration for supportive human review. Single-institution static
cohort, unresolved Enrolled outcomes treated as negative, no temporal/external
validation, confidence intervals or measured intervention benefit. Institutional
capture timestamps must validate feature availability. SHAP associations do not
establish causes; subgroup metrics do not certify fairness and proxies remain.
Risk tiers are unvalidated heuristics. The localhost API has no production
authentication/rate limits. Read `MODEL_CARD.md` before interpreting predictions.

## Licence and credits

Software licence: [MIT](LICENSE). Source-code acknowledgements and retained
copyright notices are documented in [NOTICE.md](NOTICE.md). Dataset creators,
CC BY 4.0 terms and transformations are documented in [DATA_LICENSE.md](DATA_LICENSE.md).
Historical reference material under `docs/upstream_reports/`,
`docs/UPSTREAM_README.md` and `DOCUMENT.md` is separate from the verified
results in this README and `VERIFICATION.md`.
