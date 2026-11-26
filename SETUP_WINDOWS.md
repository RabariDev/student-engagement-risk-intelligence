# Windows setup

Run PowerShell from the inner project folder containing `run_pipeline.py`.
Verified host: Windows 11, PowerShell 7.6.9, Python 3.13.6, Node 24.22.3,
npm 11.6.2, Git 2.52.0. Docker and GitHub CLI were absent from PATH.

```powershell
Get-Command python,py,node,npm,git,docker -ErrorAction SilentlyContinue
py -0p
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pip check
$env:PYTHONUTF8 = '1'
$env:OMP_NUM_THREADS = '1'
$env:OPENBLAS_NUM_THREADS = '1'
$env:ML_JOBS = '1'
.\.venv\Scripts\python.exe scripts/verify_data.py
.\.venv\Scripts\python.exe run_pipeline.py
.\.venv\Scripts\python.exe -m src.admission
.\.venv\Scripts\python.exe -m pytest -q
```

Activation is optional; calling the venv executable avoids execution-policy
changes. No global installs are needed. For exact tested transitive versions,
install `requirements-lock-windows.txt` into a fresh Python 3.13 venv instead.
That lock is Windows-specific, not a Docker/Linux lock. The incompatible
original requirements are retained as `requirements.upstream.txt` for audit.

The first MLflow run creates/migrates the local SQLite database. No tracking
server, API token, Spark, Java, Databricks account or paid cloud is required.
Close the API before retraining: Delta tables and multi-file model bundles
are not an atomic online rollout. API readers expect completed training.

Start the API in another project-root terminal:

```powershell
$env:PYTHONUTF8 = '1'
.\.venv\Scripts\python.exe -m uvicorn dashboard.backend.main:app --host 127.0.0.1 --port 8000
```

Open [API docs](http://127.0.0.1:8000/docs),
[liveness](http://127.0.0.1:8000/health) and
[admission readiness](http://127.0.0.1:8000/api/v1/health).
Readiness returns 503 until the admission bundle is trained. Legacy dashboard
endpoints require the original seven-stage outputs too.

If npm is installed, run `npm ci` and `npm run dev -- --host 127.0.0.1`
from `dashboard/frontend`. On this machine Node existed without npm, so use
the project-local fallback from the project root:

```powershell
.\.venv\Scripts\python.exe scripts/bootstrap_npm.py
node .tools/package/bin/npm-cli.js ci --prefix dashboard/frontend
node .tools/package/bin/npm-cli.js run build --prefix dashboard/frontend
node .tools/package/bin/npm-cli.js run dev --prefix dashboard/frontend -- --host 127.0.0.1
```

Open [dashboard](http://127.0.0.1:5173). Vite proxies `/api` to localhost:8000.
A bare static server has no API proxy. npm bootstrap verifies the tarball's
SHA-512 integrity against official registry metadata and writes only `.tools`.

Browse MLflow in a separate terminal, from project root:

```powershell
.\.venv\Scripts\python.exe -m mlflow ui --host 127.0.0.1 --port 5000 --backend-store-uri sqlite:///mlflow_store/mlflow.db
```

Open [MLflow](http://127.0.0.1:5000). Core experiment: `/dropout_signal`;
new experiment: `student_engagement_admission_v1`. The training URI is absolute;
the UI command above is relative and must run from the root.

Full end-to-end reproduction repeats both real-data workflows, tests and build:
Stop Vite and the API first; the runner checks their ports before dependency
installation/training to prevent Windows native-module locks and artifact races.

```powershell
.\.venv\Scripts\python.exe scripts/smoke.py
```

To resume only tests/build against already trained real-data artifacts, use
`scripts/smoke.py --skip-training` with Vite stopped. The API may stay running
for this mode because model artifacts are not rewritten.

Upstream search defaults remain 30 iterations × 5 folds per model. For an
explicitly reduced development run, set `ML_SEARCH_ITER` / `ML_CV_FOLDS` and
label resulting metrics accordingly. Admission calibration remains five-fold.
Seeds, dataset/model hashes and split membership are persisted locally.

`.env.example` documents process environment variables; `.env` is not loaded
automatically. The venv, private datasets, student-level model artifacts,
MLflow database and credentials are excluded from Git. The licensed public
UCI source is included. Models must be generated on each machine.

Docker workflow, after separately installing and starting Docker Desktop:

```powershell
docker compose --profile training run --build --rm train
docker compose up --build -d api dashboard mlflow
docker compose ps
docker compose logs api
docker compose down
```

Container dashboard: port 8080; API: 8000; MLflow: 5000. Named volumes preserve
artifacts. `down` preserves volumes. Container training must precede startup:
Windows MLflow artifact URIs are machine-specific. This Docker workflow was
not run on the verification host because Docker was unavailable.
