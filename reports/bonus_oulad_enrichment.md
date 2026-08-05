# [Bonus] OULAD Enrichment -- VLE Clickstream Engagement

**Scope note**: OULAD is a separate dataset (~26k Open University students, 10.6M raw VLE clickstream events) with its own identifier space -- it is *not* joined onto the core UCI-dataset pipeline's students. This module instead stands up a parallel Bronze -> Silver -> model pipeline applying the same engagement-signal methodology to OULAD's own clickstream logs as a self-contained stretch goal.

Raw tables ingested to Bronze: courses, vle, studentInfo, studentRegistration, assessments, studentAssessment, studentVle (`studentVle.csv` alone is 10,655,280 rows).
Silver enrollment-level table: `D:\The Dropout Signal\data\delta\bonus_oulad\silver\students` (32593 rows).

## Engineered clickstream engagement features

| Feature | Description |
|---|---|
| `total_clicks` | Sum of VLE interaction clicks across the whole module presentation. |
| `n_active_days` | Distinct days the student interacted with the VLE. |
| `n_materials_accessed` | Distinct VLE material/site IDs touched. |
| `avg_clicks_per_active_day` | Engagement intensity on days the student showed up. |
| `engagement_trend` | Late-half minus early-half clicks (own active-date midpoint split) -- OULAD analogue of the core pipeline's `absenteeism_trend`. Negative = fading engagement. |
| `submission_rate` | Assessments submitted / assessments required for that module presentation. |
| `avg_score` | Mean score across submitted assessments. |
| `late_submissions` | Count of assessments submitted after their due date. |
| `registered_late` | Registration-timing signal from `studentRegistration` (registered after module start). |
| `withdrew_before_end` | Present in Silver for completeness but **deliberately excluded from model features** -- it is effectively a restatement of the target (`final_result='Withdrawn'` is set precisely when a withdrawal date is recorded), so training on it would be label leakage. |

## Bonus model results (held-out 20% test split)

| Model | Accuracy | Precision | Recall | F1 | ROC-AUC | PR-AUC |
|---|---|---|---|---|---|---|
| Logistic Regression (baseline) | 0.8480 | 0.7005 | 0.8946 | 0.7857 | 0.9290 | 0.8223 |
| XGBoost (tree) | 0.8537 | 0.6976 | 0.9360 | 0.7994 | 0.9425 | 0.8645 |

**Champion: xgboost** (ROC-AUC 0.9425), registered as `dropout_signal_oulad_bonus_model` with alias `champion` in the same MLflow registry as the core pipeline, under experiment `/dropout_signal_oulad_bonus`.

Target dropout rate (Withdrawn) in this cohort: 31.2%.

This confirms clickstream engagement carries real predictive signal for withdrawal risk, independent of the core UCI-dataset pipeline -- consistent with the fairness/explainability findings there, low VLE engagement and late/missing assessment submission are leading risk drivers.