import type {
  AtRiskStudent,
  FairnessAttribute,
  FairnessMitigation,
  ModelPerformanceRow,
  OuladSummary,
  RiskDistribution,
  ShapFactor,
  Summary,
} from './types'

async function get<T>(path: string): Promise<T> {
  const res = await fetch(path)
  if (!res.ok) {
    throw new Error(`${path} -> ${res.status} ${res.statusText}`)
  }
  return res.json() as Promise<T>
}

export const api = {
  summary: () => get<Summary>('/api/summary'),
  modelPerformance: () => get<ModelPerformanceRow[]>('/api/model-performance'),
  riskDistribution: () => get<RiskDistribution>('/api/risk-distribution'),
  atRiskStudents: (limit = 12) => get<AtRiskStudent[]>(`/api/at-risk-students?limit=${limit}`),
  shapFactors: () => get<ShapFactor[]>('/api/shap-factors'),
  fairnessAudit: () => get<FairnessAttribute[]>('/api/fairness-audit'),
  fairnessMitigation: () => get<FairnessMitigation[]>('/api/fairness-mitigation'),
  oulad: () => get<OuladSummary>('/api/oulad-summary'),
}
