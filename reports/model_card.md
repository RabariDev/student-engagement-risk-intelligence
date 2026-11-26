# Model Card -- The Dropout Signal

MLflow tracking URI: `sqlite:///C:/Users/Dev/Downloads/The-Dropout-Signal-main/The-Dropout-Signal-main/mlflow_store/mlflow.db`  
MLflow experiment: `/dropout_signal`  
Registered model: `dropout_signal_risk_model` (version 1, alias `champion`)  

## Candidates

| Model | Accuracy | Precision | Recall | F1 | ROC-AUC | PR-AUC |
|---|---|---|---|---|---|---|
| Logistic Regression (baseline) | 0.8701 | 0.7826 | 0.8239 | 0.8027 | 0.9281 | 0.8954 |
| XGBoost (tree) | 0.8780 | 0.7933 | 0.8380 | 0.8151 | 0.9393 | 0.9110 |

**Champion: xgboost_tree** (selected on held-out test ROC-AUC).

## Notes
- All metrics above are computed on a stratified 20% held-out test split (`random_state=42`) never seen during training *or* during hyperparameter search. Every downstream stage (fairness audit, SHAP, Gold table) scores this same held-out set, not the training population, to avoid optimistic bias.
- Both candidates are tuned with `RandomizedSearchCV` (30 iterations, 5-fold stratified CV, scored on ROC-AUC) rather than fixed hyperparameters. Logistic Regression searches `C` (log-uniform) and `penalty` (L1/L2, `liblinear` solver); XGBoost searches `n_estimators`, `max_depth`, `learning_rate`, `subsample`, `colsample_bytree`, `min_child_weight`, and `gamma`. Full per-trial CV results are logged as an MLflow artifact (`cv_results_<model>.csv`) for each run.
- Class imbalance (Dropout ~32% of rows) is handled via `class_weight='balanced'` for Logistic Regression and a fixed, data-derived `scale_pos_weight` for XGBoost -- both are corrections for the label distribution, not tuned hyperparameters.
- Feature set (44 columns): raw demographic / academic / macroeconomic fields plus the engineered Silver features (grade delta, absenteeism trend, financial stress index). `socioeconomic_group` is excluded from model inputs (it is a bucketed restatement of `financial_stress_index`, which is already a feature) and is reserved as the protected attribute for the fairness audit.