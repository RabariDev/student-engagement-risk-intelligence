-- Unity Catalog registration for the Gold outputs of The Dropout Signal.
-- Run on an actual Databricks workspace after the Delta tables have been
-- written to a Unity-Catalog-managed or external location.

CREATE CATALOG IF NOT EXISTS dropout_signal;
CREATE SCHEMA IF NOT EXISTS dropout_signal.student_success;

CREATE TABLE IF NOT EXISTS dropout_signal.student_success.at_risk_students
USING DELTA
LOCATION 'C:\Users\Dev\Downloads\The-Dropout-Signal-main\The-Dropout-Signal-main\data\delta\gold\at_risk_students';

CREATE TABLE IF NOT EXISTS dropout_signal.student_success.fairness_metrics
USING DELTA
LOCATION 'C:\Users\Dev\Downloads\The-Dropout-Signal-main\The-Dropout-Signal-main\data\delta\gold\fairness_metrics';

COMMENT ON TABLE dropout_signal.student_success.at_risk_students IS
  'Gold output of The Dropout Signal pipeline: one row per scored student with risk_score, risk_tier (low/medium/high), recommended_action, and top-3 SHAP risk factors.';

COMMENT ON TABLE dropout_signal.student_success.fairness_metrics IS
  'Per-group demographic parity and equal opportunity metrics for the champion model, across gender and socioeconomic_group.';
