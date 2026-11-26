# Independently implemented contributions — RabariDev

Upstream: [DEADSERPENT/The-Dropout-Signal](https://github.com/DEADSERPENT/The-Dropout-Signal),
MIT copyright 2026 DEADSERPENT. Original Bronze/Silver/Gold, LR/XGBoost,
MLflow registry, SHAP, fairness mitigation, Databricks notebooks and dashboard
components remain upstream work. Original README and reports are retained
under `docs/`; original MIT licence remains unchanged.

| Contribution | Implementation | Verification |
|---|---|---|
| Windows setup and dependency repair | pandas pin compatible with MLflow, isolated venv/npm, ML job limits, UTF-8 instructions | pip resolver/check, real local run |
| Prediction-time leakage control | Ten-field admission allowlist; bypass global Silver imputation/financial normalization; one-hot categorical inputs | contract, split and train-statistics tests |
| Honest model comparison | LR versus five-fold sigmoid-calibrated LR; 60/20/20 partitions; validation Brier selection | persisted candidate validation/test metrics and split indices |
| Expanded evaluation | PR-AUC (average precision), precision/recall/F1, confusion matrix, Brier/log loss, ten-bin ECE/reliability data, subgroup counts/TPR/FPR | metric unit checks, aggregate real-data JSON |
| Model explanations | Probability-space permutation SHAP for selected admission estimator | measured additivity residual on 16 real test rows |
| Versioned inference | `/api/v1/predict`, readiness, strict fields/ranges/vocabulary, checksum identification and error messages | API integration and invalid-input tests |
| Dashboard additions | Admission estimate form, model comparison, SHAP factors, clear benchmark timing and limitations | TypeScript build, lint and local launch checks |
| Deployment and reproducibility | Dockerfiles, named-volume Compose workflow, smoke runner, test suite, source checksum verification | actual runnable checks in `VERIFICATION.md`; Docker marked unverified if absent |
| Attribution and evidence | Audit, architecture, Windows setup, model card, provenance and honest original/new evidence distinction | official UCI archive compared with bundled CSV |

The original benchmark's test-based champion selection is retained and
disclosed. Its historical performance is not claimed as admission-time
performance. Calibration is compared empirically; the calibrated candidate
is not assumed to win, and test scores are not used to choose it.

Scope limits: no synthetic evaluation data; no OULAD rerun without its real
inputs; no claim of production readiness, causal explanations, validated
intervention benefit, formal fairness certification or external generalization.
