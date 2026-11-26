# SHAP Explainability -- The Dropout Signal

Computed on the held-out test set with the champion model. For each student, the top 3 features by absolute SHAP value are surfaced as that student's key risk factors (positive SHAP = pushes risk up, negative SHAP = pushes risk down).

Students flagged at-risk (predicted dropout=1) in the held-out set: 300 / 885

## Top 10 global risk factors (mean |SHAP value| across all test students)

| Rank | Feature | Mean |SHAP value| |
|---|---|---|
| 1 | 2nd-semester approval rate (`approval_rate_2nd_sem`) | 0.8672 |
| 2 | 1st-semester approval rate (`approval_rate_1st_sem`) | 0.4736 |
| 3 | Financial stress index (`financial_stress_index`) | 0.3138 |
| 4 | 2nd-sem units passed (`curricular_units_2nd_sem_approved`) | 0.2867 |
| 5 | Age at enrollment (`age_at_enrollment`) | 0.2706 |
| 6 | Degree course (`course`) | 0.2611 |
| 7 | Tuition payments up to date (`tuition_fees_up_to_date`) | 0.2412 |
| 8 | 2nd-semester grade average (`curricular_units_2nd_sem_grade`) | 0.1545 |
| 9 | Mother's occupation (`mothers_occupation`) | 0.1214 |
| 10 | Approval-rate trend (`approval_rate_delta`) | 0.1149 |

See `shap_global_importance.png` (bar) and `shap_beeswarm.png` (distribution + direction) in this same folder.

## Sample of per-student top-3 factors

| Student | #1 factor | #2 factor | #3 factor |
|---|---|---|---|
| STU02893 | 2nd-semester approval rate (decreases risk; value=1.00) | 1st-semester approval rate (decreases risk; value=1.00) | Degree course (increases risk; value=9670.00) |
| STU02556 | 2nd-semester approval rate (increases risk; value=0.40) | 1st-semester approval rate (decreases risk; value=0.80) | Age at enrollment (decreases risk; value=18.00) |
| STU02267 | 2nd-semester approval rate (increases risk; value=0.17) | Age at enrollment (increases risk; value=50.00) | 1st-semester approval rate (increases risk; value=0.33) |
| STU03758 | 2nd-semester approval rate (decreases risk; value=1.00) | 1st-semester approval rate (decreases risk; value=1.00) | 2nd-sem units passed (decreases risk; value=8.00) |
| STU03862 | 2nd-semester approval rate (increases risk; value=0.00) | 2nd-sem units passed (increases risk; value=0.00) | Degree course (increases risk; value=9773.00) |
| STU00270 | 2nd-semester approval rate (decreases risk; value=0.88) | 1st-semester approval rate (decreases risk; value=0.88) | Financial stress index (decreases risk; value=0.16) |
| STU00972 | 2nd-semester approval rate (increases risk; value=0.00) | 1st-semester approval rate (increases risk; value=0.20) | 2nd-sem units passed (increases risk; value=0.00) |
| STU01221 | Financial stress index (increases risk; value=0.63) | Degree course (decreases risk; value=171.00) | 2nd-semester approval rate (increases risk; value=0.00) |
| STU03546 | 2nd-semester approval rate (decreases risk; value=0.86) | 1st-semester approval rate (decreases risk; value=0.86) | Financial stress index (decreases risk; value=0.18) |
| STU00478 | 2nd-semester approval rate (increases risk; value=0.00) | Mother's occupation (increases risk; value=0.00) | 2nd-sem units evaluated (increases risk; value=0.00) |

Full per-student output lives in the Gold table (`src/gold.py`).