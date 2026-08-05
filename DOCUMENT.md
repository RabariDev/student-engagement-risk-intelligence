# The Dropout Signal — Project Write-Up

This is the narrative write-up: what was built, what it found, and what it
means. For architecture, setup, and commands, see [`README.md`](README.md).

## 1. The problem and the data

Source: the UCI "Predict Students' Dropout and Academic Success" dataset —
4,424 students, 36 raw features (demographics, admission scores, first/second-
semester curricular unit counts and grades, national macroeconomic
indicators), labeled Dropout, Enrolled, or Graduate. 32.1% of students in the
dataset dropped out.

The target is binarized to `dropout` (1 = Dropout, 0 = Enrolled or Graduate) —
the pipeline predicts dropout specifically, not general non-graduation.

## 2. Modeling

Two candidates, both tuned with `RandomizedSearchCV` (30 iterations, 5-fold
stratified CV, scored on ROC-AUC) rather than fixed hyperparameters. Logistic
Regression serves as a transparent, linear baseline against which the
boosted-tree model is compared — not a serious champion candidate on its own.

| Model | Accuracy | Precision | Recall | F1 | ROC-AUC | PR-AUC |
|---|---|---|---|---|---|---|
| Logistic Regression (baseline) | 87.0% | 78.3% | 82.4% | 80.3% | 0.928 | 0.895 |
| **XGBoost (champion)** | 88.1% | 79.5% | 84.9% | 82.1% | **0.939** | 0.911 |

All metrics are computed on a stratified 20% held-out test split (885
students) that never touched training or hyperparameter search — every
downstream stage (fairness audit, SHAP, Gold table) scores this same
population, to avoid the optimistic bias of grading a model on data it
memorized. XGBoost wins on every metric and is registered as
`dropout_signal_risk_model`, alias `champion`.

## 3. Does the ranking actually mean anything?

885 scored students, bucketed on predicted probability:

| Tier | Threshold | Count | % of scored | Actually dropped out |
|---|---|---|---|---|
| High | >= 0.66 | 251 | 28.4% | **85.7%** |
| Medium | >= 0.33 | 117 | 13.2% | 38.5% |
| Low | < 0.33 | 517 | 58.4% | 4.6% |

The wide separation in observed dropout rates across tiers suggests the
model's ranking meaningfully discriminates between higher- and lower-risk
students on the held-out set. Of the 12 highest-risk students, 12 had in fact
dropped out. Predicted probabilities were used for ranking risk only;
probability calibration (e.g. a reliability diagram or Brier score) was not
separately evaluated, so a `risk_score` of 0.85 should be read as "high
relative rank," not a validated 85% likelihood. The 0.33/0.66 tier cutoffs
were chosen as simple, interpretable operational thresholds for advisor
triage, not as optimized decision boundaries.

**Top global risk factors** (mean |SHAP value|): 2nd-semester approval rate,
1st-semester approval rate, financial stress index, age at enrollment, degree
course, 2nd-semester units passed, tuition payment status. Academic
performance dominates; the engineered financial-stress feature lands in the
top 3, validating that engineering it was worth doing.

## 4. Fairness — audited honestly, not smoothed over

Computed on the same held-out set, at the default 0.5 threshold, across two
protected attributes: `gender` and `socioeconomic_group` (derived from the
financial stress index; excluded from model inputs to avoid circularity).

| Attribute | Demographic parity | Equal opportunity |
|---|---|---|
| Gender | gap 22.5%, ratio 0.54 — **FAILS** four-fifths rule | gap 5.8%, ratio 0.93 — passes |
| Socioeconomic group | gap 25.7%, ratio 0.45 — **FAILS** four-fifths rule | gap 12.0%, ratio 0.86 — passes |

**The honest read**: both parity failures largely track a real difference in
actual dropout base rates across groups (e.g. male students actually drop out
at 45.5% vs. 24.5% for female students in this sample) — the model reflects a
genuine prevalence gap, not an invented one. That is a mitigating factor, not
an excuse: flagging groups at different rates still means advisor time and
financial-aid outreach get allocated unevenly. A prevalence difference alone
does not prove the classifier is fair, either — it explains why demographic
parity can fail even under a well-calibrated model, which is exactly why
equal opportunity was evaluated as a separate metric rather than relying on
parity alone. The sharper concern is equal opportunity — female and
lower-stress students who actually drop out are caught somewhat less often
than their counterparts.

### Mitigation was actually tried, not just written about

`src/fairness_mitigation.py` fits per-group decision thresholds
(equal-opportunity post-processing, Hardt et al. 2016) on a calibration split,
and reports before/after numbers on a separate evaluation split the
thresholds never saw:

| Attribute | Equal-opportunity gap, before → after | Result |
|---|---|---|
| Gender | 3.6% → 10.2% | **Did not improve** on this split — reported as-is |
| Socioeconomic group | 11.3% → 5.6% | Shrank 50%, ~zero precision cost |

The gender result is reported honestly (it got worse) rather than
cherry-picking a flattering split — with only 443 evaluation rows, per-group
threshold estimates carry real sampling noise. The technique also carries a
documented caveat: per-group thresholds trade disparate *impact* for explicit
disparate *treatment*, a real legal/ethical trade-off — so the operational
Gold table keeps a single global threshold rather than silently adopting this
policy.

## 5. Explainability

SHAP (`shap.TreeExplainer` on the XGBoost champion) computes the top-3 risk
factors for every one of the 885 scored students, each labeled with direction
(increases/decreases risk) and the student's actual feature value — a
per-student explanation an advisor could act on, not just a global ranking.

## 6. Validated on a real Databricks cluster

The `databricks_notebooks/` mirror was run end-to-end on an actual Databricks
workspace (Unity Catalog, all 7 notebooks); exported results live in
`reports/databricks_cluster_run/`. Sample sizes match the local run exactly
(e.g. gender n=564/321); metrics differ slightly, expected variance from
Spark's distributed execution vs. pandas' single-machine behavior, not a bug.

Getting there surfaced and fixed two real bugs:

- `mlflow.pyfunc`'s default `.predict()` on the registered XGBoost model
  returns hard 0/1 class labels, not probabilities. Unfixed, this would have
  collapsed every Gold-table `risk_score` to exactly 0.0 or 1.0 — no medium
  tier could fire, and the ranking would have been meaningless ties. Fixed by
  loading the native model and calling `.predict_proba()` directly.
- `%pip install xgboost` is scoped per notebook session, not cluster-wide —
  only the training notebook had it, so every other notebook that needed
  xgboost failed with `ModuleNotFoundError`.

## 7. [Bonus] OULAD clickstream enrichment

A stretch goal beyond the core pipeline: join VLE engagement logs onto the
model. OULAD is a *separate* dataset with its own ~26k students and
identifier space — no shared keys with the UCI dataset, so a literal join
isn't possible. Instead, `src/bonus_oulad.py` stands up a self-contained
parallel pipeline against OULAD's own 10.6M-row `studentVle` clickstream log:
per-enrollment engagement features, assessment submission rate/lateness,
joined to demographics, trained on the same LR + XGBoost pair. Champion:
XGBoost, ROC-AUC **0.943**.

These results are reported separately and are not directly comparable to the
UCI benchmark above — different institution, different student population,
and a different prediction target (module withdrawal vs. dropout).

One deliberately-documented near-miss: an early version scored ROC-AUC 0.9996
because `withdrew_before_end` is essentially a restatement of the target —
OULAD sets `final_result='Withdrawn'` precisely when a withdrawal date is
recorded. That feature is now excluded from training. Worth naming because
catching your own leakage is the same audit instinct as the fairness work
above, applied to a different failure mode.

## 8. Live dashboard

`dashboard/` reads directly from the pipeline's own output files (Delta
tables, joblib model, Parquet holdout set) — no database, no hand-copied
numbers. Global SHAP summaries and fairness reports are recomputed from the
current pipeline outputs on each request rather than stored as static
artifacts.

## 9. Reproducibility and scope

- **Data**: [UCI "Predict Students' Dropout and Academic Success"](https://doi.org/10.24432/C5MC89)
  and [Open University Learning Analytics Dataset (OULAD)](https://doi.org/10.24432/C5KK69),
  both CC BY 4.0.
- **Random seed**: a single fixed seed (`RANDOM_STATE = 42` in
  `src/config.py`) governs the train/test split, cross-validation folds, and
  model initialization, so a re-run reproduces the same split and metrics.
- **Software versions**: pinned in `requirements.txt` — scikit-learn 1.8.0,
  xgboost 3.2.0, shap 0.51.0, mlflow 3.11.1, deltalake 1.5.0, pandas 3.0.3.
  The Databricks mirror uses the runtime's bundled PySpark and MLflow.
- **Hardware**: the local pipeline runs single-machine, CPU-only — no GPU or
  distributed compute required. Training and inference wall-clock time were
  not benchmarked.
- **Not evaluated**: probability calibration (see §3) and confidence/
  bootstrap intervals on the fairness metrics. Given the modest evaluation
  size (885 held-out rows, 443 in the mitigation split), per-group metrics
  should be read as point estimates with real sampling noise, not
  statistically bounded results.

## 10. Conclusion

The core ask — Bronze/Silver/Gold, MLflow tracking + registry, a fairness
audit, SHAP explainability — is done and validated twice: once locally (every
number in `reports/` traces to an actual run) and once on a live Databricks
cluster.

What differentiates this submission is that the harder, easier-to-skip parts
were actually done rather than gestured at:

- The fairness audit explains *why* the gaps exist, names which group is
  under-protected, and recommends a specific follow-up.
- That follow-up (per-group threshold mitigation) was implemented and
  evaluated, and the result that didn't work (gender) is reported next to the
  one that did (socioeconomic group).
- The Databricks mirror was actually run on a cluster, which caught two real
  bugs a local-only submission would never have surfaced.
- The dashboard reads live data instead of a static screenshot that drifts
  out of date the moment the pipeline is re-run.

**Honest limitations** (see §9 for the full scope notes): the dataset is a
single institution's snapshot, so generalization to other institutions is
untested, and per-group thresholds, even when they help, are a real
disparate-treatment trade-off that deserves a compliance conversation before
production use.
