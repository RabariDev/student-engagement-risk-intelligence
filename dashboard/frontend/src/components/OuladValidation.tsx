import type { OuladSummary } from '../api/types'

const METRIC_COLS: { key: 'accuracy' | 'precision' | 'recall' | 'f1' | 'roc_auc' | 'pr_auc'; label: string; digits: number }[] = [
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

export function OuladValidation({ data }: { data: OuladSummary }) {
  if (!data.available) {
    return (
      <div className="card">
        <div className="card-head">
          <div>
            <p className="card-title">Extended validation — OULAD clickstream enrichment</p>
            <p className="card-desc">
              Not run yet. Generate this section with{' '}
              <code className="mono">python run_pipeline.py --bonus</code>, then reload.
            </p>
          </div>
        </div>
      </div>
    )
  }

  const models = data.models ?? []
  const maxImportance = data.top_features?.[0]?.importance ?? 1

  return (
    <div className="card">
      <div className="card-head">
        <div>
          <p className="card-title">Extended validation — OULAD clickstream enrichment</p>
          <p className="card-desc">
            A second, independent dataset (Open University Learning Analytics — {data.total_enrollments?.toLocaleString()}{' '}
            module enrollments, {data.dropout_rate != null ? (data.dropout_rate * 100).toFixed(1) : '—'}% withdrawal
            rate) scored by a separate model trained on VLE clickstream engagement features. Reported separately —
            not directly comparable to the UCI benchmark above (different institution, population, and prediction
            target).
          </p>
        </div>
      </div>

      <div className="two-col">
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
              {models.map((row) => {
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
                    {METRIC_COLS.map((c) => (
                      <td key={c.key}>
                        <div className="cell-val mono">{formatMetric(row[c.key], c.digits)}</div>
                      </td>
                    ))}
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>

        <div>
          <p className="card-desc" style={{ marginBottom: 10 }}>
            Top engagement features by model-native importance (XGBoost gain / |LR coefficient| — no SHAP computed
            for this model).
          </p>
          {(data.top_features ?? []).map((f) => (
            <div className="factor-row" key={f.name}>
              <div className="factor-rank">{f.rank}</div>
              <div>
                <div className="factor-label">{f.name}</div>
                <div className="factor-track">
                  <div className="factor-fill" style={{ width: `${(f.importance / maxImportance) * 100}%` }} />
                </div>
              </div>
              <div className="factor-val mono">{f.importance.toFixed(3)}</div>
            </div>
          ))}
        </div>
      </div>

      <p className="card-desc" style={{ marginTop: 14 }}>
        Registered as <code className="mono">{data.registered_model_name}</code>
        {data.registered_model_version != null ? `, version ${data.registered_model_version}` : ''}, alias{' '}
        <code className="mono">champion</code>.
      </p>
    </div>
  )
}
