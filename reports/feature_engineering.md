# Silver Layer -- Feature Engineering

Delta path: `C:\Users\Dev\Downloads\The-Dropout-Signal-main\The-Dropout-Signal-main\data\delta\silver\students`  
Row count: 4424  

## Cleaning
- Rows with a null `target` are dropped (no label to train on).
- Remaining numeric nulls are median-imputed per column; categorical nulls are mode-imputed. The source UCI extract ships with zero nulls, so this logic is defensive (it activates on noisier real-world or OULAD-joined extensions of the pipeline).

## Engineered features

| Feature | Description |
|---|---|
| `dropout` | Binary label engineered from `target`. 1=Dropout, 0=Enrolled or Graduate. This is the model target. |
| `grade_delta_sem` | Semester-on-semester grade delta: curricular_units_2nd_sem_grade - curricular_units_1st_sem_grade. Negative values mean declining performance. |
| `approval_rate_1st_sem` | curricular_units_1st_sem_approved / curricular_units_1st_sem_enrolled (0 when not enrolled in anything). |
| `approval_rate_2nd_sem` | curricular_units_2nd_sem_approved / curricular_units_2nd_sem_enrolled (0 when not enrolled in anything). |
| `approval_rate_delta` | approval_rate_2nd_sem - approval_rate_1st_sem. Negative values mean a worsening pass rate. |
| `absenteeism_rate_1st_sem` | curricular_units_1st_sem_without_evaluations / curricular_units_1st_sem_enrolled - share of enrolled units the student never showed up to be evaluated for. |
| `absenteeism_rate_2nd_sem` | curricular_units_2nd_sem_without_evaluations / curricular_units_2nd_sem_enrolled. |
| `absenteeism_trend` | absenteeism_rate_2nd_sem - absenteeism_rate_1st_sem. Positive values mean disengagement is worsening. |
| `financial_stress_index` | 0-1 composite of debtor status, late tuition, lack of scholarship, displacement, and national unemployment/inflation context. Higher = more financial stress. |
| `socioeconomic_group` | Coarse bucket ('lower_stress' / 'higher_stress') derived from financial_stress_index, used as the protected group for the fairness audit. |

## Financial stress index weights

| Component | Weight |
|---|---|
| debtor | 0.25 |
| late_tuition | 0.25 |
| no_scholarship | 0.2 |
| displaced | 0.1 |
| unemployment_norm | 0.1 |
| inflation_norm | 0.1 |

Socioeconomic group split point: median financial_stress_index = 0.3593 (>= median -> `higher_stress`, else `lower_stress`).

## Class balance

- Dropout=1: 1421 (32.1%)
- Dropout=0: 3003 (67.9%)