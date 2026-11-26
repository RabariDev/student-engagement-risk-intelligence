# Local verification — 26 November 2026

Presentation update: the README, implementation notes, dashboard, browser title
and API title now use standalone Student Engagement Risk Intelligence branding.
Engineering-contribution labels were removed. Source acknowledgements are in
`NOTICE.md`; the MIT licence and dataset credits are retained. The 17 tests,
frontend build/lint and desktop/mobile browser checks were rerun successfully,
and the screenshots were captured again. Model inputs, training, metrics and
prediction behavior were not changed by this presentation update.

Executed on Windows 11 Home Single Language 10.0.26200, PowerShell 7.6.9,
Python 3.13.6, Node 24.22.3, npm 11.6.2, Git 2.52.0; Intel i5-13420H,
approximately 15.7 GiB RAM. All installs are project-local. Exact Python
dependencies: `requirements-lock-windows.txt`; frontend: `package-lock.json`.

## Measured model results

Real UCI 697 data: 4,424 records. Official ZIP retrieved and compared:
all CSV records match; only CRLF/LF line endings differ. Full hashes:
`reports/data_provenance.json`. No synthetic evaluation rows were substituted.

New admission model: 2,654 training / 885 validation / 885 test records;
10 explicit admission inputs; seeds 42/43 for partitions, 44 for calibration.
Selection criterion fixed to lowest validation Brier before test scoring.

| Candidate | Validation Brier | Test ROC-AUC | Test PR-AUC | Precision | Recall | F1 | Test Brier | Test ECE |
|---|---|---|---|---|---|---|---|---|
| Logistic baseline, selected | 0.185540 | 0.749148 | 0.596672 | 0.662338 | 0.359155 | 0.465753 | 0.180025 | 0.044428 |
| Sigmoid-calibrated logistic | 0.185828 | 0.749107 | 0.596909 | 0.673913 | 0.327465 | 0.440758 | 0.180494 | 0.041167 |

Threshold is 0.5; PR-AUC means average precision. The baseline was selected;
calibration did not improve the selection metric. Selected confusion matrix
`[[549, 52], [182, 102]]` (rows true 0/1, columns predicted 0/1).
Recall is only 35.9%, a material screening limitation. Gender subgroup recall
is 27.5% (female code 0, n=564) and 43.8% (male code 1, n=321). These gaps
remain despite excluding gender from model input; proxy information remains.
Full log loss, calibration bins and subgroup evidence:
`reports/admission_evaluation.json`. No confidence intervals were computed.

Permutation SHAP used 32 real training background rows and 16 real test rows;
maximum additivity residual was `6.661338147750939e-16` in probability units.
This numerical check does not establish causal validity or ranking stability.

Original retrospective benchmark, reproduced with 30 randomized searches ×
5 folds for each model, 3,539/885 train/test split:

| Candidate | ROC-AUC | PR-AUC | Precision | Recall | F1 |
|---|---|---|---|---|---|
| Original logistic regression | 0.928095 | 0.895391 | 0.782609 | 0.823944 | 0.802744 |
| Original XGBoost champion | 0.939256 | 0.910994 | 0.793333 | 0.838028 | 0.815068 |

MLflow registry: `dropout_signal_risk_model`, version 1, alias `champion`.
Training stage took 210.2 seconds in this run. Both semester features and
test-based champion selection are retained and disclosed; these larger scores
do not establish admission-time performance.
Gold tiers were 253 high / 112 medium / 520 low; these are this run's measured
counts, distinct from historical upstream counts of 251 / 117 / 517. The
cause of that small difference was not isolated, so no bitwise reproduction
claim is made. Original fairness audit and
threshold mitigation both ran. Demographic parity failed for gender and the
constructed stress group. Gender equal-opportunity gap worsened from 1.9% to
3.3% after exploratory mitigation; financial-stress gap improved from 16.8% to
6.8%. Group thresholds are not deployed in the admission endpoint.

## Checks actually run

| Check | Actual outcome |
|---|---|
| Original dependency dry-run | Failed: pandas 3.0.3 conflicts with MLflow pandas<3; repaired to 2.3.3 |
| Installed dependency consistency | `pip check`: no broken requirements |
| Original ingestion/preprocessing/training/fairness/SHAP/Gold | All seven stages completed; 4,424 Bronze/Silver and 885 Gold rows |
| Admission training and evaluation | Both candidates trained/logged; selection and explanation evidence persisted |
| Unit/API/integration suite | 17 passed (14 unit/validation, 3 integration), one upstream Starlette/AnyIO deprecation warning |
| Smoke runner | Both real-data workflows and tests passed in full attempt; npm stage hit a live Vite Windows lock. After stopping Vite, `--skip-training` resumed successfully: clean npm ci, build and 17 tests passed |
| Dashboard production build and lint | TypeScript/Vite build passed; oxlint passed after final responsive fix |
| npm audit | Initial 3 high affected packages; compatible fixes; final 0 vulnerabilities |
| Actual network API/proxy/UI checks | 19 passed; `reports/http_check.json` |
| Browser functional/layout test | Installed Edge in headless mode; desktop render, explained prediction, invalid-input feedback and mobile layout passed; no page errors; `reports/browser_check.json` |
| Screenshots | Actually captured under `docs/screenshots/`; desktop, prediction and mobile |
| Docker | Executable/daemon unavailable; YAML parsed and shared mounts checked; image build/Compose runtime NOT verified |
| OULAD / Databricks | Not executed locally; OULAD CSVs absent, no cloud account/cluster required for the core workflows |

Live example: first public UCI row returns admission probability approximately
0.528402 through the actual HTTP endpoint. This is an example prediction,
not an additional performance metric. All eight legacy dashboard routes also
passed integration checks, including optional OULAD returning unavailable.

## Observed errors and fixes

- Original install: pip `ResolutionImpossible`; preserved original pins and
  changed pandas to 2.3.3, compatible with MLflow's declared constraint.
- First pipeline: Silver `select_dtypes(['object', 'str'])` raised a pandas
  TypeError. Replaced `str` with explicit `string`; regression test passes.
- Starting Vite before `npm ci` finished locked Rolldown's native module on
  Windows (`EPERM unlink`). Stopped the task's Vite process and restored with
  clean npm ci. Smoke now checks ports before installing/training; stop Vite
  and API for a full run, Vite only for `--skip-training`.
- First browser test found 390px viewport overflow to 464px from upstream
  grid/card content. Responsive min-width/grid adjustments fixed it; final
  browser test asserts no page overflow. Tables keep their internal scroll.
- Desktop browser-control service timed out; fallback used project-local
  Playwright with the already-installed Edge. No browser download/global install.
- MLflow UI warns that Windows does not support its job-execution backend.
  Tracking, registry and UI health were tested successfully; job execution
  is not used by this project's subprocess training workflow.

Commands: `SETUP_WINDOWS.md`. Local ignored logs preserve detailed output:
`install.log`, `smoke.log`, `smoke-resume.log`, `http-check.log`,
`browser-check.log`, `frontend-build.log`, `frontend-lint.log`, `api.log`,
`dashboard.log`, `mlflow-ui.log`. Published evidence contains aggregate results,
not generated student-level model artifacts. Publication and staged secret
scan receipts are recorded separately in `PUBLICATION.md` and
`reports/secret_scan.json` after those steps finish.
