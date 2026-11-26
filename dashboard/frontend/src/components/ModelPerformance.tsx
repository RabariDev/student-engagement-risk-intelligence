import type { ModelPerformanceRow } from '../api/types'

const METRIC_COLS: { key: keyof ModelPerformanceRow; label: string; digits: number }[] = [
  { key: 'accuracy', label: 'Accuracy', digits: 1 },
  { key: 'precision', label: 'Precision', digits: 1 },
  { key: 'recall', label: 'Recall', digits: 1 },
  { key: 'f1', label: 'F1', digits: 1 },
  { key: 'roc_auc', label: 'ROC-AUC', digits: 3 },
  { key: 'pr_auc', label: 'PR-AUC', digits: 3 },
]

function formatMetric(value: number, digits: number) {
  return digits === 3 ? value.toFixed(3) : `${(value * 100).toFixed(1)}%`
}

function barWidth(value: number) {
  // Both metric families (0-1 rates, and ROC/PR-AUC) live on a natural 0-1
  // scale, so the literal value works directly as a bar-track percentage.
  return `${Math.min(value * 100, 100)}%`
}

export function ModelPerformance({ rows }: { rows: ModelPerformanceRow[] }) {
  return (
    <div className="card">
      <div className="card-head">
        <div>
          <p className="card-title">Model performance</p>
          <p className="card-desc">
            Both candidates tuned with RandomizedSearchCV (30 iterations, 5-fold stratified CV, scored on ROC-AUC),
            evaluated once on the same held-out test split. The higher-ROC-AUC model is registered as champion.
          </p>
        </div>
      </div>
      <div className="tbl-scroll">
        <table>
          <thead>
            <tr>
              <th>Model</th>
              {METRIC_COLS.map((c) => (
                <th key={c.key}>{c.label}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => {
              const color = row.is_champion ? 'var(--accent)' : 'var(--accent-2)'
              return (
                <tr key={row.key}>
                  <td>
                    <div className="row-label">
                      <span className="row-dot" style={{ background: color }} />
                      {row.name}
                      {row.is_champion && <span className="n-tag">(champion)</span>}
                    </div>
                  </td>
                  {METRIC_COLS.map((c) => {
                    const value = row[c.key] as number
                    return (
                      <td key={c.key}>
                        <div className="cell-val mono">{formatMetric(value, c.digits)}</div>
                        <div className="bar-track">
                          <div className="bar-fill" style={{ width: barWidth(value), background: color }} />
                        </div>
                      </td>
                    )
                  })}
                </tr>
              )
            })}
          </tbody>
        </table>
      </div>
    </div>
  )
}
