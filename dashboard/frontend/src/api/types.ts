export interface Summary {
  total_students: number
  overall_dropout_rate: number
  scored_population: number
  champion_source_run: string
  champion_display_name: string
  registered_model_name: string
  registered_model_version: number
  champion_metrics: ModelMetrics
  baseline_roc_auc: number
  high_risk_count: number
  high_risk_pct: number
  high_tier_validation_accuracy: number | null
  fairness_attributes_total: number
  fairness_attributes_failing_dp: number
}

export interface ModelMetrics {
  accuracy: number
  precision: number
  recall: number
  f1: number
  roc_auc: number
  pr_auc: number
}

export interface ModelPerformanceRow extends ModelMetrics {
  key: string
  name: string
  is_champion: boolean
}

export interface RiskTier {
  tier: 'high' | 'medium' | 'low'
  count: number
  pct: number
  validation_actual_dropout_rate: number | null
}

export interface RiskDistribution {
  total: number
  tiers: RiskTier[]
}

export interface StudentFactor {
  rank: number
  name: string
  direction: string
  summary: string
}

export interface AtRiskStudent {
  student_id: string
  risk_score: number
  risk_tier: 'high' | 'medium' | 'low'
  recommended_action: string
  factors: StudentFactor[]
  actual_outcome: string
  actual_dropout: boolean
}

export interface ShapFactor {
  rank: number
  feature: string
  label: string
  mean_abs_shap: number
}

export interface FairnessGroup {
  group: string
  n: number
  actual_dropout_rate: number
  predicted_positive_rate: number
  true_positive_rate: number
  false_positive_rate: number
  precision: number
}

export interface FairnessAttribute {
  attribute: string
  groups: FairnessGroup[]
  demographic_parity_gap: number
  demographic_parity_ratio: number
  passes_four_fifths_rule_dp: boolean
  equal_opportunity_gap: number
  equal_opportunity_ratio: number
  actual_base_rate_ratio: number | null
}

export interface OuladModelRow extends ModelMetrics {
  key: string
  name: string
  is_champion: boolean
}

export interface OuladFeature {
  rank: number
  name: string
  importance: number
}

export interface OuladSummary {
  available: boolean
  total_enrollments?: number
  dropout_rate?: number
  models?: OuladModelRow[]
  registered_model_name?: string
  registered_model_version?: number | null
  top_features?: OuladFeature[]
}

export interface FairnessMitigation {
  attribute: string
  thresholds: Record<string, number>
  target_tpr: number
  default_tprs: Record<string, number>
  n_eval: number
  before_dp_gap: number
  after_dp_gap: number
  before_eo_gap: number
  after_eo_gap: number
  before_overall_precision: number
  after_overall_precision: number
  before_overall_recall: number
  after_overall_recall: number
}
