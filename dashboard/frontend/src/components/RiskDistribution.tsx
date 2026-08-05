import type { RiskDistribution as RiskDistributionData } from '../api/types'

const TIER_COLOR: Record<string, string> = {
  high: 'var(--critical)',
  medium: 'var(--warning)',
  low: 'var(--good)',
}

export function RiskDistribution({ data }: { data: RiskDistributionData }) {
  return (
    <div className="card">
      <div className="card-head">
        <div>
          <p className="card-title">Risk tier distribution</p>
          <p className="card-desc">{data.total} scored students, bucketed on predicted dropout probability.</p>
        </div>
      </div>
      {data.tiers.map((t) => (
        <div className="hbar-row" key={t.tier}>
          <div>
            <span className={`tier-pill ${t.tier}`}>{t.tier}</span>
          </div>
          <div className="hbar-track">
            <div className="hbar-fill" style={{ width: `${t.pct * 100}%`, background: TIER_COLOR[t.tier] }} />
          </div>
          <div className="hbar-meta">
            <b>{t.count}</b> · {(t.pct * 100).toFixed(1)}%
            <br />
            <span className={`validation-badge ${t.tier === 'high' ? '' : 'muted'}`}>
              {t.tier === 'high' && '✓ '}
              {t.validation_actual_dropout_rate != null ? (t.validation_actual_dropout_rate * 100).toFixed(1) : '—'}%
              actually dropped out
            </span>
          </div>
        </div>
      ))}
      <p className="card-desc" style={{ marginTop: 14 }}>
        "Actually dropped out" is ground truth held out purely for this validation check — a real
        currently-enrolled cohort wouldn't have it available at scoring time.
      </p>
    </div>
  )
}
