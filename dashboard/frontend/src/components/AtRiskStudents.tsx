import type { AtRiskStudent } from '../api/types'

function factorText(f: { name: string; direction: string; summary: string }) {
  // "Financial stress index (increases risk; value=0.67)" -> "Financial stress index (0.67)"
  const match = f.summary.match(/^(.+?) \((?:increases|decreases) risk; value=(.+)\)$/)
  if (!match) return f.summary
  return `${match[1]} (${match[2]})`
}

export function AtRiskStudents({ students }: { students: AtRiskStudent[] }) {
  const allDropped = students.length > 0 && students.every((s) => s.actual_dropout)

  return (
    <div className="card">
      <div className="card-head">
        <div>
          <p className="card-title">Highest-risk students</p>
          <p className="card-desc">Top {students.length} by predicted probability, with each student's leading SHAP-driven risk factors.</p>
        </div>
      </div>
      <div className="tbl-scroll">
        <table>
          <thead>
            <tr>
              <th>Student</th>
              <th>Risk score</th>
              <th>Tier</th>
              <th>Top factors</th>
              <th>Actual outcome</th>
            </tr>
          </thead>
          <tbody>
            {students.map((s) => (
              <tr key={s.student_id}>
                <td className="mono">{s.student_id}</td>
                <td className="mono cell-val">{(s.risk_score * 100).toFixed(1)}%</td>
                <td>
                  <span className={`tier-pill ${s.risk_tier}`}>{s.risk_tier}</span>
                </td>
                <td>{s.factors.slice(0, 2).map(factorText).join(' · ')}</td>
                <td>
                  <span className={`validation-badge ${s.actual_dropout ? '' : 'muted'}`}>
                    {s.actual_dropout ? '✓ ' : ''}
                    {s.actual_outcome}
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="card-desc" style={{ marginTop: 14 }}>
        {allDropped
          ? `${students.length} of ${students.length} top-ranked students had, in fact, dropped out — the ranking holds up against ground truth.`
          : `${students.filter((s) => s.actual_dropout).length} of ${students.length} top-ranked students had, in fact, dropped out.`}
      </p>
    </div>
  )
}
