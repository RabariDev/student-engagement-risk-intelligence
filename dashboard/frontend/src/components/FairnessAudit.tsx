import type { FairnessAttribute } from '../api/types'

const GROUP_COLORS = ['var(--accent)', 'var(--accent-2)']

function AttributeBlock({ attr, title }: { attr: FairnessAttribute; title: string }) {
  return (
    <div>
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 10 }}>
        <span style={{ fontWeight: 700, fontSize: 13.5 }}>{title}</span>
        <span className={`rule-chip ${attr.passes_four_fifths_rule_dp ? 'pass' : 'fail'}`}>
          DP {attr.passes_four_fifths_rule_dp ? 'PASSES' : 'FAILS'} · ratio {attr.demographic_parity_ratio.toFixed(2)}
        </span>
      </div>
      <div className="tbl-scroll">
        <table>
          <thead>
            <tr>
              <th>Group</th>
              <th>Actual rate</th>
              <th>Flagged rate</th>
              <th>TPR</th>
            </tr>
          </thead>
          <tbody>
            {attr.groups.map((g, i) => (
              <tr key={g.group}>
                <td>
                  <div className="row-label">
                    <span className="row-dot" style={{ background: GROUP_COLORS[i % 2] }} />
                    {g.group} <span className="n-tag">n={g.n}</span>
                  </div>
                </td>
                <td>
                  <div className="cell-val mono">{(g.actual_dropout_rate * 100).toFixed(1)}%</div>
                  <div className="bar-track">
                    <div className="bar-fill" style={{ width: `${g.actual_dropout_rate * 100}%`, background: GROUP_COLORS[i % 2] }} />
                  </div>
                </td>
                <td>
                  <div className="cell-val mono">{(g.predicted_positive_rate * 100).toFixed(1)}%</div>
                  <div className="bar-track">
                    <div className="bar-fill" style={{ width: `${g.predicted_positive_rate * 100}%`, background: GROUP_COLORS[i % 2] }} />
                  </div>
                </td>
                <td>
                  <div className="cell-val mono">{(g.true_positive_rate * 100).toFixed(1)}%</div>
                  <div className="bar-track">
                    <div className="bar-fill" style={{ width: `${g.true_positive_rate * 100}%`, background: GROUP_COLORS[i % 2] }} />
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="card-desc" style={{ marginTop: 10 }}>
        DP gap <b className="mono" style={{ color: 'var(--ink)' }}>{(attr.demographic_parity_gap * 100).toFixed(1)}%</b> · EO gap{' '}
        <b className="mono" style={{ color: 'var(--ink)' }}>{(attr.equal_opportunity_gap * 100).toFixed(1)}%</b> (ratio{' '}
        {attr.equal_opportunity_ratio.toFixed(2)})
      </p>
    </div>
  )
}

const TITLES: Record<string, string> = { gender: 'By gender', socioeconomic_group: 'By socioeconomic group' }

export function FairnessAudit({ attributes }: { attributes: FairnessAttribute[] }) {
  const worst = [...attributes].sort((a, b) => a.equal_opportunity_ratio - b.equal_opportunity_ratio)[0]

  return (
    <div className="card">
      <div className="card-head">
        <div>
          <p className="card-title">Fairness audit</p>
          <p className="card-desc">
            Computed on the held-out test set at the default 0.5 decision threshold. Demographic parity asks whether
            groups are flagged at similar rates; equal opportunity asks whether students who actually drop out are
            caught at similar rates. Four-fifths rule: parity ratio ≥ 0.8 passes.
          </p>
        </div>
      </div>

      <div className="two-col">
        {attributes.map((attr) => (
          <AttributeBlock key={attr.attribute} attr={attr} title={TITLES[attr.attribute] ?? attr.attribute} />
        ))}
      </div>

      <div className="finding">
        <b>Honest reading:</b> both demographic-parity failures largely track a real difference in actual dropout
        base rates across groups — the model is reflecting a genuine prevalence gap, not inventing one. That's a
        mitigating factor, <b>not an excuse</b>: uneven flagging still means uneven advisor time and financial-aid
        outreach. The sharper concern is equal opportunity, tightest for{' '}
        <b>{worst.attribute.replace('_', ' ')}</b> (ratio {worst.equal_opportunity_ratio.toFixed(2)}) — recommended
        follow-up before any real rollout is per-group threshold calibration and human-in-the-loop review of
        interventions triggered mainly by these attributes.
      </div>
    </div>
  )
}
