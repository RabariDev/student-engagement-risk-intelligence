# Five explanations of my engineering work

1. **I defined prediction timing before trusting performance.** The original
   model used second-semester results. I preserved it as a retrospective
   benchmark and built an independent admission-time model with ten allowlisted
   features. I documented uncertain financial snapshot timing and rejected
   outcome/semester fields in the API. This trades predictive signal for a
   defensible input contract; it still needs institutional timestamp validation.

2. **I separated model selection from final evaluation.** I used 60/20/20
   train/validation/test partitions, fitted preprocessing only inside training
   pipelines and compared logistic regression with sigmoid calibration.
   Validation Brier score selects the serving estimator before test predictions
   are inspected. I report the calibrated model even if it loses; calibration
   improvement is an empirical result, not an assumption.

3. **I evaluated probabilities and group errors, not just accuracy.** I added
   precision, recall, F1, average precision, confusion matrices, Brier score,
   log loss and calibration bins/ECE. Gender, age and scholarship subgroup
   reports include counts and TPR/FPR. Small groups and unresolved Enrolled
   labels limit conclusions; descriptive fairness checks do not certify fairness.

4. **I made training artifacts serveable and testable.** The v1 FastAPI endpoint
   shares the training feature contract, validates types/ranges/vocabulary,
   rejects extra fields and reports unavailable models with 503. A checksum
   identifies the model and catches mismatched metadata. Optional SHAP explains
   probability output; I measured additivity on real test records and explain
   that associations are not causes.

5. **I repaired and reproduced the local system while preserving attribution.**
   I found the pandas/MLflow resolver conflict, fixed Silver string dtype
   compatibility, installed only inside the project and limited training jobs
   for the laptop. I added API tests, a real-data smoke runner, Docker Compose,
   data provenance checks and Windows instructions. I distinguish actual local
   results from upstream Databricks/OULAD claims and state that Docker runtime
   verification was unavailable on this host.
