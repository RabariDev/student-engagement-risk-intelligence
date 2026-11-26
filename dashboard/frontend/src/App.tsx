import { useCallback, useEffect, useState } from 'react'
import { api } from './api/client'
import { AdmissionRisk } from './components/AdmissionRisk'
import type {
  AtRiskStudent,
  FairnessAttribute,
  FairnessMitigation as FairnessMitigationRow,
  ModelPerformanceRow,
  OuladSummary,
  RiskDistribution as RiskDistributionData,
  ShapFactor,
  Summary,
} from './api/types'
import { AtRiskStudents } from './components/AtRiskStudents'
import { FairnessAudit } from './components/FairnessAudit'
import { FairnessMitigation } from './components/FairnessMitigation'
import { Footer } from './components/Footer'
import { Hero } from './components/Hero'
import { ModelPerformance } from './components/ModelPerformance'
import { OuladValidation } from './components/OuladValidation'
import { RiskDistribution } from './components/RiskDistribution'
import { ShapFactors } from './components/ShapFactors'
import { StateScreen } from './components/StateScreen'
import { TopBar } from './components/TopBar'

interface DashboardData {
  summary: Summary
  modelPerformance: ModelPerformanceRow[]
  riskDistribution: RiskDistributionData
  atRiskStudents: AtRiskStudent[]
  shapFactors: ShapFactor[]
  fairnessAudit: FairnessAttribute[]
  fairnessMitigation: FairnessMitigationRow[]
}

function App() {
  const [data, setData] = useState<DashboardData | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [oulad, setOulad] = useState<OuladSummary | null>(null)

  const load = useCallback(() => {
    setError(null)
    setData(null)
    Promise.all([
      api.summary(),
      api.modelPerformance(),
      api.riskDistribution(),
      api.atRiskStudents(12),
      api.shapFactors(),
      api.fairnessAudit(),
      api.fairnessMitigation(),
    ])
      .then(([summary, modelPerformance, riskDistribution, atRiskStudents, shapFactors, fairnessAudit, fairnessMitigation]) => {
        setData({ summary, modelPerformance, riskDistribution, atRiskStudents, shapFactors, fairnessAudit, fairnessMitigation })
      })
      .catch((err: Error) => setError(err.message))

    // Fetched independently of the core Promise.all above: the OULAD bonus
    // pipeline is optional (`--bonus`), so its absence shouldn't block the
    // rest of the dashboard from loading.
    api.oulad()
      .then(setOulad)
      .catch(() => setOulad({ available: false }))
  }, [])

  useEffect(() => {
    load()
  }, [load])

  if (error) return <><div className="wrap"><AdmissionRisk /></div><StateScreen kind="error" message={error} onRetry={load} /></>
  if (!data) return <StateScreen kind="loading" />

  return (
    <>
      <TopBar summary={data.summary} />
      <div className="wrap">
        <AdmissionRisk />
        <Hero summary={data.summary} />
        <div className="stack">
          <ModelPerformance rows={data.modelPerformance} />
          <div className="two-col">
            <RiskDistribution data={data.riskDistribution} />
            <ShapFactors factors={data.shapFactors} />
          </div>
          <AtRiskStudents students={data.atRiskStudents} />
          <FairnessAudit attributes={data.fairnessAudit} />
          <FairnessMitigation results={data.fairnessMitigation} />
          {oulad && <OuladValidation data={oulad} />}
        </div>
        <Footer summary={data.summary} />
      </div>
    </>
  )
}

export default App
