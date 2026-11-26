import { useEffect, useState } from 'react'

type Metrics = { roc_auc: number; pr_auc: number; precision: number; recall: number; f1: number; brier: number }
type Evaluation = { selected_model: string; test: Record<string, Metrics>; split_sizes: Record<string, number> }
type Prediction = { dropout_probability: number; risk_tier: string; model: string; limitations: string;
  explanations: { feature: string; contribution: number; direction: string }[] }
const example = {
  application_mode: 17, course: 171, previous_qualification: 1, application_order: 5,
  previous_qualification_grade: 122, admission_grade: 127.3, age_at_enrollment: 20,
  daytime_evening_attendance: 1, displaced: 1, international: 0,
}

export function AdmissionRisk() {
  const [evaluation, setEvaluation] = useState<Evaluation | null>(null)
  const [input, setInput] = useState(JSON.stringify(example, null, 2))
  const [prediction, setPrediction] = useState<Prediction | null>(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  useEffect(() => {
    fetch('/api/v1/evaluation').then(async r => {
      if (!r.ok) throw new Error('Admission model unavailable. Run python -m src.admission.')
      setEvaluation(await r.json() as Evaluation)
    }).catch((e: Error) => setError(e.message))
  }, [])
  async function score() {
    setBusy(true); setError(''); setPrediction(null)
    try {
      const r = await fetch('/api/v1/predict', { method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ features: JSON.parse(input) as unknown, explain: true }) })
      const body: unknown = await r.json()
      if (!r.ok) throw new Error(JSON.stringify(body))
      setPrediction(body as Prediction)
    } catch (e) { setError(e instanceof Error ? e.message : 'Prediction failed') }
    finally { setBusy(false) }
  }
  return <section className="admission-panel" aria-labelledby="admission-title">
    <p className="eyebrow">RabariDev engineering contribution · admission-time contract v1</p>
    <h2 id="admission-title">Student Engagement Risk Intelligence</h2>
    <p>Explore an admission-time estimate using ten allowlisted features. Semester outcomes, current financial
      status and outcome labels are excluded. The example below is the first public UCI record.</p>
    <p><strong>Research demonstration.</strong> Static admission records do not measure current engagement.
      Use supportive human review. This cohort has no temporal or external validation; explanations describe
      associations, not causes. Risk tiers are illustrative.</p>
    {evaluation && <>
      <p>Train / validation / test: {Object.values(evaluation.split_sizes).join(' / ')}.
        Selected on validation Brier score: <strong>{evaluation.selected_model}</strong>.</p>
      <div className="admission-table"><table><thead><tr><th>Candidate</th><th>ROC-AUC</th><th>PR-AUC</th>
        <th>Precision</th><th>Recall</th><th>F1</th><th>Brier ↓</th></tr></thead><tbody>
        {Object.entries(evaluation.test).map(([name, m]) => <tr key={name}><td>{name}</td>
          {[m.roc_auc, m.pr_auc, m.precision, m.recall, m.f1, m.brier].map((v, i) => <td key={i}>{v.toFixed(3)}</td>)}
        </tr>)}
      </tbody></table></div>
    </>}
    <details><summary>Score a record with the versioned API</summary>
      <label htmlFor="admission-input">Admission features (UCI categorical codes)</label>
      <textarea id="admission-input" value={input} onChange={e => setInput(e.target.value)} rows={14} spellCheck={false} />
      <button type="button" onClick={() => { void score() }} disabled={busy}>{busy ? 'Calculating…' : 'Estimate risk and explain'}</button>
    </details>
    {error && <p role="alert">{error}</p>}
    {prediction && <div aria-live="polite">
      <h3>Estimated dropout probability: {(prediction.dropout_probability * 100).toFixed(1)}% · {prediction.risk_tier} tier</h3>
      <p>Model: {prediction.model}. SHAP contributions below are in probability units.</p>
      <ul>{prediction.explanations.map(f => <li key={f.feature}>{f.feature}: {f.direction} ({f.contribution.toFixed(4)})</li>)}</ul>
      <p>{prediction.limitations}</p>
    </div>}
  </section>
}
