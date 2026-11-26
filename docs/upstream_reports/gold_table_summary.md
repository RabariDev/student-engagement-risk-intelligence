# Gold Table -- At-Risk Students

Delta path: `D:\The Dropout Signal\data\delta\gold\at_risk_students`  
Row count: 885 (full scored population -- the held-out test set)  

## Intervention tier distribution

| Tier | Threshold (risk score) | Count | Recommended action |
|---|---|---|---|
| high | >= 0.66 | 251 | Immediate advisor outreach + financial aid / academic support review within 1 week. |
| medium | >= 0.33 | 117 | Proactive check-in with academic advisor within 2-3 weeks; monitor next assessment cycle. |
| low | < 0.33 | 517 | Continue routine monitoring; no immediate intervention required. |

## Top 10 highest-risk students

| Student | Risk score | Tier | #1 factor | #2 factor | #3 factor |
|---|---|---|---|---|---|
| STU01382 | 99.84% | high | Financial stress index (increases risk; value=0.67) | Tuition payments up to date (increases risk; value=0.00) | 2nd-semester approval rate (increases risk; value=0.00) |
| STU02749 | 99.76% | high | Tuition payments up to date (increases risk; value=0.00) | 2nd-semester approval rate (increases risk; value=0.00) | Financial stress index (increases risk; value=0.61) |
| STU01851 | 99.72% | high | Financial stress index (increases risk; value=0.71) | Tuition payments up to date (increases risk; value=0.00) | 2nd-semester approval rate (increases risk; value=0.00) |
| STU00514 | 99.70% | high | Tuition payments up to date (increases risk; value=0.00) | 2nd-semester approval rate (increases risk; value=0.00) | Financial stress index (increases risk; value=0.61) |
| STU03534 | 99.67% | high | Tuition payments up to date (increases risk; value=0.00) | 2nd-semester approval rate (increases risk; value=0.00) | Financial stress index (increases risk; value=0.72) |
| STU04009 | 99.61% | high | Tuition payments up to date (increases risk; value=0.00) | 2nd-semester approval rate (increases risk; value=0.00) | Financial stress index (increases risk; value=0.64) |
| STU03341 | 99.58% | high | 2nd-semester approval rate (increases risk; value=0.00) | Tuition payments up to date (increases risk; value=0.00) | Financial stress index (increases risk; value=0.57) |
| STU01626 | 99.54% | high | 2nd-semester approval rate (increases risk; value=0.00) | Tuition payments up to date (increases risk; value=0.00) | Age at enrollment (increases risk; value=48.00) |
| STU02022 | 99.54% | high | 2nd-semester approval rate (increases risk; value=0.00) | Tuition payments up to date (increases risk; value=0.00) | 2nd-sem units evaluated (increases risk; value=0.00) |
| STU03206 | 99.48% | high | 2nd-semester approval rate (increases risk; value=0.00) | Tuition payments up to date (increases risk; value=0.00) | 1st-semester approval rate (increases risk; value=0.00) |

`_validation_only_actual_outcome` and `_scored_at` are metadata columns (historical ground truth kept purely for validation, and a scoring timestamp) -- not operational fields a real unlabeled cohort would have.

Unity Catalog registration script: `reports/unity_catalog_registration.sql`.