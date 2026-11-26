# Feature availability at prediction time

| Source fields / family | Earliest defensible availability | Admission serving policy |
|---|---|---|
| application_mode, application_order, course, previous_qualification, previous_qualification_grade, admission_grade, age_at_enrollment, daytime_evening_attendance, displaced, international | Admission/enrollment snapshot; institution must confirm capture time | Ten explicit allowlisted fields |
| gender, scholarship_holder | Sensitive/audit context; award date may vary | Excluded from scoring; subgroup audit only |
| marital_status, nationality, parents' education/occupation, special needs | Potentially enrollment but sensitive/proxy context | Excluded by data minimization choice |
| debtor, tuition_fees_up_to_date | Financial snapshot date not proven; may change after enrollment | Excluded |
| 1st-semester curricular units, grades, evaluations, approvals | End of first semester or later | Excluded |
| 2nd-semester curricular units, grades, evaluations, approvals | End of second semester or later | Excluded |
| semester deltas, approval/absenteeism trends | Require later-semester fields; absence of evaluations is only an attendance proxy | Excluded |
| financial_stress_index, socioeconomic_group | Derived from financial snapshot and full-cohort normalization/median | Excluded |
| unemployment_rate, inflation_rate, gdp | Upstream describes enrollment-year macro indicators; publication date may lag | Excluded conservatively |
| student_id, ingestion metadata, target, dropout | Identifier, processing metadata or future outcome | Never scoring inputs |
| OULAD date_unregistration / withdrew_before_end | Withdrawal outcome | Never scoring inputs |
| OULAD all-course click and assessment aggregates | Observed throughout course; early cutoff absent | Retrospective only; optional original workflow |

The allowlist is shared by training and serving; extra fields produce 422.
There is no automatic claim that snapshot data establish causal ordering.
To deploy at week N, rebuild features using timestamped records available by
week N, define who is still enrolled/eligible then, and hold out later cohorts.
Merely removing a target column is insufficient to remove timing leakage.
