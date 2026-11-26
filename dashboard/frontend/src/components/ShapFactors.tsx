import type { ShapFactor } from '../api/types'

export function ShapFactors({ factors }: { factors: ShapFactor[] }) {
  const max = factors.length ? factors[0].mean_abs_shap : 1

  return (
    <div className="card">
      <div className="card-head">
        <div>
          <p className="card-title">Top global risk factors</p>
          <p className="card-desc">Mean |SHAP value| across all scored students (computed live via TreeExplainer).</p>
        </div>
      </div>
      <div>
        {factors.map((f) => (
          <div className="factor-row" key={f.feature}>
            <div className="factor-rank">{f.rank}</div>
            <div>
              <div className="factor-label">{f.label}</div>
              <div className="factor-track">
                <div className="factor-fill" style={{ width: `${(f.mean_abs_shap / max) * 100}%` }} />
              </div>
            </div>
            <div className="factor-val mono">{f.mean_abs_shap.toFixed(3)}</div>
          </div>
        ))}
      </div>
    </div>
  )
}
