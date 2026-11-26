import type { Summary } from '../api/types'

function pct(x: number, digits = 1) {
  return `${(x * 100).toFixed(digits)}%`
}

export function Hero({ summary }: { summary: Summary }) {
  return (
    <div className="hero">
      <p className="eyebrow">Upstream retrospective benchmark · includes both semesters</p>
      <h1>Retrospective risk, model explanations and group disparities.</h1>
      <p className="lede">
        This upstream benchmark uses second-semester outcomes and selects its champion on test ROC-AUC.
        It is not an admission-time estimate. The independent admission model above uses validation-based selection.
        {' '}
        {summary.total_students.toLocaleString()} students in, one {summary.champion_display_name} classifier out —
        registered in the MLflow Model Registry and scored against a held-out test set (
        {summary.scored_population} students) that never touched training or hyperparameter search.
      </p>

      <div className="pipeline-strip">
        <div className="pipeline-stage">
          <div className="pipeline-tag">Bronze</div>
          <div className="pipeline-desc">Raw UCI dropout dataset ingested as-is, {summary.total_students.toLocaleString()} rows</div>
        </div>
        <div className="pipeline-arrow">→</div>
        <div className="pipeline-stage">
          <div className="pipeline-tag">Silver</div>
          <div className="pipeline-desc">Cleaned + 8 engineered features (approval-rate deltas, financial stress index)</div>
        </div>
        <div className="pipeline-arrow">→</div>
        <div className="pipeline-stage">
          <div className="pipeline-tag">Train</div>
          <div className="pipeline-desc">LR + XGBoost, tuned via RandomizedSearchCV (30 iter, 5-fold CV)</div>
        </div>
        <div className="pipeline-arrow">→</div>
        <div className="pipeline-stage active">
          <div className="pipeline-tag">Gold ← you are here</div>
          <div className="pipeline-desc">Risk-scored students, fairness audit, SHAP factors</div>
        </div>
      </div>

      <div className="stat-grid">
        <div className="stat-tile">
          <div className="stat-label">Champion ROC-AUC</div>
          <div className="stat-value">{summary.champion_metrics.roc_auc.toFixed(3)}</div>
          <div className="stat-sub">
            {summary.champion_display_name} vs. {summary.baseline_roc_auc.toFixed(3)} for the baseline
          </div>
        </div>
        <div className="stat-tile">
          <div className="stat-label">High-risk students flagged</div>
          <div className="stat-value critical">{summary.high_risk_count}</div>
          <div className="stat-sub">
            {pct(summary.high_risk_pct)} of the scored population — recommended for advisor outreach this week
          </div>
        </div>
        <div className="stat-tile">
          <div className="stat-label">High-tier validation accuracy</div>
          <div className="stat-value good">
            {summary.high_tier_validation_accuracy != null ? pct(summary.high_tier_validation_accuracy) : '—'}
          </div>
          <div className="stat-sub">of students the model called "high risk" had, in fact, already dropped out</div>
        </div>
        <div className="stat-tile">
          <div className="stat-label">Fairness rules failed</div>
          <div className="stat-value critical">
            {summary.fairness_attributes_failing_dp} / {summary.fairness_attributes_total}
          </div>
          <div className="stat-sub">attributes fail demographic parity — audited, documented, mitigation tested</div>
        </div>
      </div>
    </div>
  )
}
