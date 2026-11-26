# Admission-time model card

Project maintainer: RabariDev. Source acknowledgements: `NOTICE.md`.
Model contract: `1.0`; task: binary classification of Dropout versus
Enrolled/Graduate in the public UCI 697 cohort. Source and separate dataset
licence: `DATA_LICENSE.md`. Dataset hashes: `reports/data_provenance.json`.

Intended use: local portfolio demonstration and research into supportive
student outreach. Not a live engagement sensor. Do not use scores to deny
admission, financial aid or services, make disciplinary decisions, or replace
an advisor's judgment. No intervention efficacy has been demonstrated.

Prediction timing is admission. The ten inputs and excluded timing-sensitive
families are specified in `ARCHITECTURE.md` and `docs/FEATURE_AVAILABILITY.md`.
Historical financial status, semester outcomes, identifiers, labels and
engineered semester/stress features are excluded. Snapshot data do not prove
when every record was collected; availability is a conservative modelling
contract that still requires institutional verification before operational use.

Baseline: one-hot/scaled logistic regression without class reweighting.
Comparator: sigmoid-calibrated logistic regression using five shuffled
stratified folds. Preprocessing is fitted inside training folds only.
Serving estimator selected on validation Brier score. Train/validation/test
partition sizes and all measured metrics are in
`reports/admission_evaluation.json`; selection is fixed before test scoring.
No repeated seeds, temporal holdout or external institution validation was run.

Verified serving selection on 26 November 2026: baseline logistic regression.
Validation Brier 0.185540 (calibrated comparator 0.185828). Test ROC-AUC 0.749148,
PR-AUC 0.596672, precision 0.662338, recall 0.359155, F1 0.465753 and Brier
0.180025 on 885 records at threshold 0.5. The low recall is a material limit
for outreach screening. Test confusion matrix: `[[549, 52], [182, 102]]`.

Report metrics at threshold 0.5: precision, recall, F1, accuracy, ROC-AUC,
average precision (labelled PR-AUC), confusion matrix rows=true and
columns=predicted, labels `[0, 1]`. Calibration includes Brier score, log loss,
ten-bin ECE and bin counts/means. Small bin/group estimates are noisy; there
are no confidence intervals. A lower Brier/ECE does not establish deployment
calibration in a new population. The 0.33/0.66 tiers are presentation heuristics.

Gender, scholarship-holder status and age-band subgroup reports include sample
counts, observed/predicted positive rates, TPR/recall, FPR and performance.
Groups under 50 are flagged. Single-class groups have null ROC-AUC. These are
descriptive comparisons, with no fairness thresholds deployed and no guarantee
of equal treatment. Excluded sensitive inputs can have correlated proxies in
course, age and application pathway. The retrospective financial-stress group is
a constructed proxy and should not be interpreted as measured household income.

SHAP uses 32 real training background rows and permutation explanations of
the selected model's probability output. Aggregate evidence covers 16 real test
rows; the additivity residual is saved. One permutation per explanation gives
a fast, approximate ranking with correlated-feature and sampling limitations.
Top-three factors are not a complete decomposition or causal intervention advice.

Main limitations: single Portuguese institution, static snapshot, unresolved
outcomes for Enrolled records treated as negative, no temporal split, label
censoring, coarse categorical codes and missing real-time engagement signals.
The retrospective model includes second-semester outcomes and has test selection
bias; its metrics are separately labelled retrospective and are not evidence
for this admission model. OULAD is a separate cohort, not an external validation
of the fitted UCI model. No optional OULAD run is claimed here.
