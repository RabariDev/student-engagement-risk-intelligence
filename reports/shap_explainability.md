# SHAP Explainability -- The Dropout Signal

Computed on the held-out test set with the champion model. For each student, the top 3 features by absolute SHAP value are surfaced as that student's key risk factors (positive SHAP = pushes risk up, negative SHAP = pushes risk down).

Students flagged at-risk (predicted dropout=1) in the held-out set: 303 / 885

## Top 10 global risk factors (mean |SHAP value| across all test students)

| Rank | Feature | Mean |SHAP value| |
|---|---|---|
| 1 | 2nd-semester approval rate (`approval_rate_2nd_sem`) | 0.8899 |
| 2 | 1st-semester approval rate (`approval_rate_1st_sem`) | 0.4583 |
| 3 | Financial stress index (`financial_stress_index`) | 0.3162 |
| 4 | Age at enrollment (`age_at_enrollment`) | 0.2681 |
| 5 | Degree course (`course`) | 0.2523 |
| 6 | 2nd-sem units passed (`curricular_units_2nd_sem_approved`) | 0.2520 |
| 7 | Tuition payments up to date (`tuition_fees_up_to_date`) | 0.2484 |
| 8 | 2nd-semester grade average (`curricular_units_2nd_sem_grade`) | 0.1582 |
| 9 | Mother's occupation (`mothers_occupation`) | 0.1278 |
| 10 | Gender (`gender`) | 0.1107 |

See `shap_global_importance.png` (bar) and `shap_beeswarm.png` (distribution + direction) in this same folder.

## Sample of per-student top-3 factors

| Student | #1 factor | #2 factor | #3 factor |
|---|---|---|---|
| STU02893 | 2nd-semester approval rate (decreases risk; value=1.00) | 1st-semester approval rate (decreases risk; value=1.00) | Financial stress index (decreases risk; value=0.16) |
| STU02556 | 2nd-semester approval rate (increases risk; value=0.40) | Age at enrollment (decreases risk; value=18.00) | 1st-semester approval rate (decreases risk; value=0.80) |
| STU02267 | 2nd-semester approval rate (increases risk; value=0.17) | Age at enrollment (increases risk; value=50.00) | 1st-semester approval rate (increases risk; value=0.33) |
| STU03758 | 2nd-semester approval rate (decreases risk; value=1.00) | 1st-semester approval rate (decreases risk; value=1.00) | 2nd-sem units passed (decreases risk; value=8.00) |
| STU03862 | 2nd-semester approval rate (increases risk; value=0.00) | 2nd-sem units passed (increases risk; value=0.00) | 2nd-sem units evaluated (increases risk; value=0.00) |
| STU00270 | 2nd-semester approval rate (decreases risk; value=0.88) | Financial stress index (decreases risk; value=0.16) | 1st-semester approval rate (decreases risk; value=0.88) |
| STU00972 | 2nd-semester approval rate (increases risk; value=0.00) | 1st-semester approval rate (increases risk; value=0.20) | 2nd-sem units passed (increases risk; value=0.00) |
| STU01221 | Financial stress index (increases risk; value=0.63) | Degree course (decreases risk; value=171.00) | 2nd-semester approval rate (increases risk; value=0.00) |
| STU03546 | 2nd-semester approval rate (decreases risk; value=0.86) | Financial stress index (decreases risk; value=0.18) | 1st-semester approval rate (decreases risk; value=0.86) |
| STU00478 | 2nd-semester approval rate (increases risk; value=0.00) | Mother's occupation (increases risk; value=0.00) | 1st-semester approval rate (increases risk; value=0.00) |

Full per-student output lives in the Gold table (`src/gold.py`).