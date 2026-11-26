# Bronze Layer Schema -- `students`

Source file: `uci_dropout.csv`  
Delta path: `C:\Users\Dev\Downloads\The-Dropout-Signal-main\The-Dropout-Signal-main\data\delta\bronze\students`  
Row count: 4424  
Column count: 40  

Bronze preserves raw fidelity: only column names are normalized to snake_case and two ingestion-metadata columns are appended. No values are cleaned, cast, or dropped at this layer.

| Column | Dtype | Nulls | Description |
|---|---|---|---|
| `student_id` | object | 0 | Synthetic stable identifier assigned at ingestion (row order). Primary key for all downstream layers. |
| `marital_status` | int64 | 0 | Categorical code. 1=single, 2=married, 3=widower, 4=divorced, 5=facto union, 6=legally separated. |
| `application_mode` | int64 | 0 | Categorical code for the admission channel/method used to apply. |
| `application_order` | int64 | 0 | Preference order of this course choice (0=first choice ... 9=last choice). |
| `course` | int64 | 0 | Categorical code identifying the degree program. |
| `daytime_evening_attendance` | int64 | 0 | 1=daytime attendance, 0=evening attendance. |
| `previous_qualification` | int64 | 0 | Categorical code for the student's prior education level. |
| `previous_qualification_grade` | float64 | 0 | Numeric grade of the previous qualification (0-200 scale). |
| `nacionality` | int64 | 0 | Categorical nationality code. |
| `mothers_qualification` | int64 | 0 | Categorical code for mother's education level. |
| `fathers_qualification` | int64 | 0 | Categorical code for father's education level. |
| `mothers_occupation` | int64 | 0 | Categorical code for mother's occupation. |
| `fathers_occupation` | int64 | 0 | Categorical code for father's occupation. |
| `admission_grade` | float64 | 0 | Numeric admission grade (0-200 scale). |
| `displaced` | int64 | 0 | 1=student is a displaced person (relocated from home region), 0=not displaced. |
| `educational_special_needs` | int64 | 0 | 1=student has a declared special educational need, 0=no. |
| `debtor` | int64 | 0 | 1=student has outstanding debt with the institution, 0=no debt. Financial-stress indicator. |
| `tuition_fees_up_to_date` | int64 | 0 | 1=tuition payments are up to date, 0=payments are late. Financial-stress indicator. |
| `gender` | int64 | 0 | 1=male, 0=female. Protected attribute used in the fairness audit. |
| `scholarship_holder` | int64 | 0 | 1=student holds a scholarship, 0=no scholarship. Socioeconomic indicator. |
| `age_at_enrollment` | int64 | 0 | Student age in years at time of enrollment. |
| `international` | int64 | 0 | 1=international student, 0=domestic student. |
| `curricular_units_1st_sem_credited` | int64 | 0 | Number of 1st-semester curricular units credited (recognized from prior study). |
| `curricular_units_1st_sem_enrolled` | int64 | 0 | Number of 1st-semester curricular units the student enrolled in. |
| `curricular_units_1st_sem_evaluations` | int64 | 0 | Number of 1st-semester curricular units with an evaluation (exam/assessment) taken. |
| `curricular_units_1st_sem_approved` | int64 | 0 | Number of 1st-semester curricular units passed. |
| `curricular_units_1st_sem_grade` | float64 | 0 | Average grade across 1st-semester curricular units (0-20 scale). |
| `curricular_units_1st_sem_without_evaluations` | int64 | 0 | Number of 1st-semester units enrolled but never evaluated - a proxy for absenteeism/disengagement. |
| `curricular_units_2nd_sem_credited` | int64 | 0 | Number of 2nd-semester curricular units credited. |
| `curricular_units_2nd_sem_enrolled` | int64 | 0 | Number of 2nd-semester curricular units the student enrolled in. |
| `curricular_units_2nd_sem_evaluations` | int64 | 0 | Number of 2nd-semester curricular units with an evaluation taken. |
| `curricular_units_2nd_sem_approved` | int64 | 0 | Number of 2nd-semester curricular units passed. |
| `curricular_units_2nd_sem_grade` | float64 | 0 | Average grade across 2nd-semester curricular units (0-20 scale). |
| `curricular_units_2nd_sem_without_evaluations` | int64 | 0 | Number of 2nd-semester units enrolled but never evaluated - absenteeism proxy. |
| `unemployment_rate` | float64 | 0 | National unemployment rate (%) at time of enrollment - macroeconomic context. |
| `inflation_rate` | float64 | 0 | National inflation rate (%) at time of enrollment - macroeconomic context. |
| `gdp` | float64 | 0 | National GDP growth rate at time of enrollment - macroeconomic context. |
| `target` | object | 0 | Raw 3-class outcome label: Dropout / Enrolled / Graduate. |
| `_ingested_at` | object | 0 | UTC ingestion timestamp (pipeline metadata). |
| `_source_file` | object | 0 | Name of the source CSV this row was ingested from (pipeline metadata). |