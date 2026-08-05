import type { FairnessMitigation as FairnessMitigationRow } from '../api/types'

const GAP_SCALE_MAX = 0.3 // fixed reference so before/after bars are visually comparable across attributes

function GapPair({ label, before, after }: { label: string; before: number; after: number }) {
  return (
    <>
      <div className="gap-pair">
        <div className="gap-phase">{label} · before</div>
        <div className="gap-track">
          <div className="gap-fill before" style={{ width: `${Math.min((before / GAP_SCALE_MAX) * 100, 100)}%` }} />
        </div>
        <div className="gap-val mono">{(before * 100).toFixed(1)}%</div>
      </div>
      <div className="gap-pair">
        <div className="gap-phase">{label} · after</div>
        <div className="gap-track">
          <div className="gap-fill after" style={{ width: `${Math.min((after / GAP_SCALE_MAX) * 100, 100)}%` }} />
        </div>
        <div className="gap-val mono">{(after * 100).toFixed(1)}%</div>
      </div>
    </>
  )
}

function AttributeBlock({ r }: { r: FairnessMitigationRow }) {
  const thresholds = Object.entries(r.thresholds)
    .map(([g, t]) => `${g} ${t.toFixed(3)}`)
    .join(', ')
  const eoImproved = r.after_eo_gap < r.before_eo_gap

  return (
    <div className="gap-block">
      <div className="gap-title">
        {r.attribute.replace('_', ' ')} — thresholds: {thresholds} (was 0.5 for both)
      </div>
      <GapPair label="DP" before={r.before_dp_gap} after={r.after_dp_gap} />
      <div style={{ marginTop: 10 }}>
        <GapPair label="EO" before={r.before_eo_gap} after={r.after_eo_gap} />
      </div>
      <div className="result-note">
        {eoImproved ? (
          <>
            <b>Result:</b> equal-opportunity gap shrank{' '}
            <b>{Math.round((1 - r.after_eo_gap / r.before_eo_gap) * 100)}%</b> (
            {(r.before_eo_gap * 100).toFixed(1)}% → {(r.after_eo_gap * 100).toFixed(1)}%) at a precision cost of{' '}
            {((r.before_overall_precision - r.after_overall_precision) * 100).toFixed(1)}pp (
            {(r.before_overall_precision * 100).toFixed(1)}% → {(r.after_overall_precision * 100).toFixed(1)}%).
          </>
        ) : (
          <>
            <b>Result:</b> equal-opportunity gap did <b>not</b> improve ({(r.before_eo_gap * 100).toFixed(1)}% →{' '}
            {(r.after_eo_gap * 100).toFixed(1)}%) on this split — reported as-is rather than cherry-picked. With
            only {r.n_eval} eval rows, per-group threshold estimates carry real sampling noise.
          </>
        )}
      </div>
    </div>
  )
}

export function FairnessMitigation({ results }: { results: FairnessMitigationRow[] }) {
  return (
    <div className="card">
      <div className="card-head">
        <div>
          <p className="card-title">Fairness mitigation — tested, not silently deployed</p>
          <p className="card-desc">
            Per-group decision thresholds (equal-opportunity post-processing, Hardt et al. 2016), fit on a
            calibration split and reported on a fresh evaluation split ({results[0]?.n_eval ?? '—'} rows) the
            thresholds never saw.
          </p>
        </div>
      </div>

      <div className="caveat">
        <b>⚠ Deliberate caveat:</b> per-group thresholds reduce disparate <i>impact</i> by introducing explicit
        disparate <i>treatment</i> — a different cutoff by group membership. That trade-off is standard in the
        fairness literature but not automatically safe to deploy in every legal context. The operational Gold
        table still uses one global threshold; adopting this policy is a decision for whoever owns compliance
        risk, not something this pipeline does silently.
      </div>

      <div className="two-col">
        {results.map((r) => (
          <AttributeBlock key={r.attribute} r={r} />
        ))}
      </div>
    </div>
  )
}
