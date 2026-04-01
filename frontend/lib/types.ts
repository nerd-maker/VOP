/**
 * Shared frontend types for VirtualPharma-India.
 * These mirror the workflow-oriented backend schemas.
 */

export interface Drug {
  id: string;
  project_id?: string;
  name: string;
  smiles?: string;
  molecular_weight?: number;
  logP?: number;
  pKa?: number;
  protein_binding?: number;
  cyp3a4_substrate: boolean;
  cyp2c19_substrate: boolean;
  cyp2d6_substrate: boolean;
  cyp3a5_substrate: boolean;
  nat2_substrate: boolean;
  pgp_substrate: boolean;
  drug_class?: string;
  admin_routes?: string[];
  therapeutic_area?: string;
  created_at?: string;
}

export interface DrugCreate {
  name: string;
  smiles?: string;
  molecular_weight: number;
  logP: number;
  pKa?: number;
  protein_binding: number;
  cyp3a4_substrate?: boolean;
  cyp2c19_substrate?: boolean;
  cyp2d6_substrate?: boolean;
  cyp3a5_substrate?: boolean;
  nat2_substrate?: boolean;
  pgp_substrate?: boolean;
  drug_class?: string;
  admin_routes?: string[];
  therapeutic_area?: string;
}

export interface DrugListItem {
  id: string;
  project_id?: string;
  name: string;
  drug_class?: string;
  molecular_weight?: number;
  created_at?: string;
}

export interface DrugVersionCreate {
  parameters: DrugVersionParameters;
  changelog?: string;
}

export interface DrugVersionCypSubstrates {
  cyp3a4: boolean;
  cyp2c19: boolean;
  cyp2d6?: boolean;
  cyp1a2?: boolean;
  cyp2c9?: boolean;
  cyp3a5: boolean;
  nat2: boolean;
  pgp: boolean;
}

export interface ADMETProfile {
  predicted_oral_bioavailability: number;
  lipinski_compliant: boolean;
  predicted_permeability: string;
  pgp_substrate_predicted: boolean;
  bcs_class: string;
  predicted_vd_L_kg: number;
  predicted_protein_binding: number;
  bbb_penetrant: boolean;
  cyp3a4_substrate: boolean;
  cyp2c19_substrate: boolean;
  cyp2d6_substrate: boolean;
  cyp1a2_substrate: boolean;
  cyp2c9_substrate: boolean;
  nat2_substrate: boolean;
  predicted_renal_fraction: number;
  predicted_cl_L_hr: number;
  hepatotoxic_risk: string;
  nephrotoxic_risk: string;
  cardiotoxic_risk: string;
  mutagenic_risk: string;
  india_cyp2c19_risk?: string | null;
  india_nat2_risk?: string | null;
  india_ckd_risk?: string | null;
  india_notes: string[];
  molecular_weight: number;
  logP: number;
  tpsa: number;
  hbd: number;
  hba: number;
  rotatable_bonds: number;
  qed_score: number;
}

export interface IndiaRiskFlags {
  cyp2c19?: string | null;
  nat2?: string | null;
  ckd?: string | null;
  notes: string[];
}

export interface DrugVersionParameters {
  molecular_weight: number;
  logP: number;
  protein_binding_fraction: number;
  pKa?: number | null;
  cyp_substrates: DrugVersionCypSubstrates;
  admin_routes: string[];
  oral_bioavailability?: number | null;
  renal_fraction: number;
  smiles: string;
  version_note: string;
  predicted_bioavailability?: number | null;
  india_risk_flags?: IndiaRiskFlags | null;
  admet?: ADMETProfile | null;
}

export interface DrugVersion {
  id: string;
  drug_id: string;
  version_number: number;
  parameters: DrugVersionParameters;
  changelog?: string;
  created_at: string;
}

export interface PopulationProfile {
  id: string;
  profile_name: string;
  region?: string;
  state?: string;
  age_group?: string;
  sex?: string;
  mean_body_weight_kg?: number;
  mean_bmi?: number;
  mean_body_fat_percent?: number;
  mean_lean_body_mass_kg?: number;
  mean_visceral_fat_index?: number;
  mean_total_body_water_L?: number;
  cyp2c19_star2_freq?: number;
  cyp2c19_star17_freq?: number;
  cyp2c19_pm_freq?: number;
  cyp2d6_star4_freq?: number;
  cyp2d6_star10_freq?: number;
  cyp2d6_pm_freq?: number;
  cyp3a5_star3_freq?: number;
  cyp3a5_expressor_freq?: number;
  nat2_slow_acetylator_freq?: number;
  gastric_pH_fasted?: number;
  gastric_emptying_time_min?: number;
  intestinal_transit_time_hr?: number;
  pgp_expression_level?: string;
  diet_type?: string;
  mean_gfr_mL_min?: number;
  ckd_prevalence_fraction?: number;
  albumin_g_dL?: number;
  alpha1_agp_mg_dL?: number;
  t2dm_prevalence?: number;
  tb_prevalence?: number;
  malnutrition_prevalence?: number;
  mean_cardiac_output_L_min?: number;
  mean_hepatic_blood_flow_mL_min?: number;
  data_sources?: string[];
  confidence_score?: number;
}

export interface PopulationListItem {
  id: string;
  profile_name: string;
  region?: string;
  state?: string;
  age_group?: string;
  sex?: string;
  mean_body_weight_kg?: number;
  cyp2c19_pm_freq?: number;
  cyp3a5_expressor_freq?: number;
  nat2_slow_acetylator_freq?: number;
  confidence_score?: number;
}

export interface ProjectCreate {
  name: string;
  description?: string;
}

export interface ProjectListItem {
  id: string;
  name: string;
  description?: string;
  created_at: string;
  drug_count: number;
  batch_count: number;
}

export interface BatchSummary {
  id: string;
  drug_version_id: string;
  name?: string;
  batch_type: string;
  species_list: string[];
  status: string;
  created_at: string;
  completed_at?: string;
  run_count: number;
  completed_count: number;
}

export interface ProjectDetail {
  id: string;
  name: string;
  description?: string;
  owner_id: string;
  created_at: string;
  updated_at: string;
  drug_count: number;
  batch_count: number;
  drugs: DrugListItem[];
  batches: BatchSummary[];
}

export interface SimulationScenarioInput {
  population_profile_id?: string;
  dose_mg: number;
  admin_route: string;
  duration_hr: number;
  species: string;
}

export interface SimulationBatchCreate {
  project_id: string;
  drug_version_id: string;
  name?: string;
  batch_type: string;
  species_list: string[];
  scenarios: SimulationScenarioInput[];
}

export interface RunResponse {
  id: string;
  population_profile_id?: string;
  dose_mg: number;
  admin_route: string;
  duration_hr: number;
  species: string;
  status: string;
  error_message?: string;
  created_at: string;
  completed_at?: string;
  cmax?: number;
  tmax?: number;
  auc?: number;
  t_half?: number;
}

export interface SimulationBatch {
  id: string;
  project_id: string;
  drug_version_id: string;
  name?: string;
  batch_type: string;
  species_list: string[];
  status: string;
  created_at: string;
  completed_at?: string;
  run_count: number;
  completed_count: number;
  runs: RunResponse[];
}

export interface RunMetric {
  run_id: string;
  dose_mg: number;
  population?: string;
  species: string;
  cmax?: number;
  tmax?: number;
  auc?: number;
  t_half?: number;
}

export interface InsightResponse {
  type: string;
  severity: 'info' | 'warning' | 'critical';
  message: string;
  detail?: string;
}

export interface InsightSummary {
  Cmax?: number;
  AUC?: number;
  T_half?: number | null;
  risk_flags: Array<{
    flag: string;
    severity: string;
    detail: string;
    recommendation: string;
  }>;
  indian_vs_western_delta?: {
    Cmax_percent_higher?: number;
    AUC_percent_higher?: number;
    clinical_significance?: string;
    flag?: string;
  };
  dose_recommendation?: string;
}

export interface ComparisonResponse {
  runs: RunMetric[];
  insights: InsightResponse[];
  pk_curves?: Record<string, { time_hr: number[]; concentration_ug_mL: number[] }>;
  insight_summary?: InsightSummary;
  comparison_matrix?: {
    Cmax: Record<string, number | null | undefined>;
    AUC: Record<string, number | null | undefined>;
    T_half: Record<string, number | null | undefined>;
  };
  indian_western_delta?: {
    Cmax_percent_higher?: number;
    AUC_percent_higher?: number;
    clinical_significance?: string;
    flag?: string;
  };
  allometric_scaling_accuracy?: number;
}

export interface ADMETPredictionResponse extends ADMETProfile {
  india_risk_summary: {
    highest_severity: string;
    flag_count: number;
    action_required: boolean;
  };
}

export interface TranslationResponse {
  rat_run_id: string;
  target_species: string;
  target_population: string;
  translation: {
    predicted_Cmax: number;
    predicted_AUC: number;
    predicted_Tmax: number;
    predicted_T_half: number;
    predicted_CL_L_hr: number;
    predicted_Vd_L: number;
    confidence_score: number;
    scaling_method: string;
    cyp_correction_factor: number;
    renal_correction_factor: number;
    nat2_correction_factor: number;
    indian_vs_western_delta_pct: {
      Cmax_pct: number;
      AUC_pct: number;
    };
    warnings: string[];
  };
  confidence_note: string;
}

export interface BridgingRequest {
  drug_version_id: string;
  population_profile_id: string;
  western_Cmax_ug_mL: number;
  western_AUC_ug_hr_mL: number;
  western_T_half_hr: number;
  western_CL_L_hr: number;
  western_Vd_L: number;
  western_mean_bw_kg?: number;
  dose_mg?: number;
  admin_route?: string;
}

export interface BridgingReportResponse {
  indian_Cmax_ug_mL: number;
  indian_AUC_ug_hr_mL: number;
  indian_T_half_hr: number;
  indian_CL_L_hr: number;
  Cmax_delta_pct: number;
  AUC_delta_pct: number;
  clinical_significance: string;
  risk_flags: Array<{
    flag: string;
    detail: string;
    severity: string;
  }>;
  dose_recommendation: string;
  cdsco_bridging_statement: string;
  ich_e5_assessment: string;
  requires_local_pk_study: boolean;
  confidence_score: number;
  subgroup_analysis: Record<string, { GFR: number; AUC_multiplier: number; recommendation: string }>;
}

export interface SimulationResult {
  time_hr: number[];
  concentration_ug_mL: number[];
  Cmax: number;
  Tmax: number;
  AUC: number;
  T_half: number;
  model: string;
  note?: string;
}

export interface MonteCarloRequest {
  project_id: string;
  drug_version_id: string;
  population_profile_id: string;
  dose_mg: number;
  admin_route?: string;
  duration_hr?: number;
  n_patients?: number;
  seed?: number;
  tox_threshold_ug_mL?: number;
  efficacy_threshold_ug_mL?: number;
}

export interface PopulationPKResult {
  n_patients: number;
  Cmax_median: number;
  Cmax_mean: number;
  Cmax_sd: number;
  Cmax_p5: number;
  Cmax_p25: number;
  Cmax_p75: number;
  Cmax_p95: number;
  AUC_median: number;
  AUC_mean: number;
  AUC_sd: number;
  AUC_p5: number;
  AUC_p95: number;
  T_half_median: number;
  T_half_p5: number;
  T_half_p95: number;
  subgroup_Cmax: Record<string, number>;
  subgroup_AUC: Record<string, number>;
  pct_exceeding_tox_threshold: number;
  pct_below_efficacy_threshold: number;
  indian_risk_flags: Array<{
    flag: string;
    severity: string;
    detail: string;
    recommendation: string;
  }>;
  dose_recommendation: string;
  Cmax_distribution: number[];
  AUC_distribution: number[];
  mean_concentration_time_curve: {
    time_hr: number[];
    conc_mean: number[];
    conc_p5: number[];
    conc_p95: number[];
  };
  drug_name?: string;
  population_profile?: string;
  dose_mg?: number;
  admin_route?: string;
  duration_hr?: number;
  seed?: number;
  model_version?: string;
  platform_version?: string;
}

export interface MonteCarloDispatchResponse {
  batch_id: string;
  status: string;
  n_patients: number;
  message: string;
}

export interface MonteCarloResultResponse {
  batch_id: string;
  status: string;
  result: PopulationPKResult;
}

export interface AuditLogEntry {
  id: string;
  timestamp?: string | null;
  action: string;
  entity_type?: string | null;
  entity_id?: string | null;
  model_version?: string | null;
  platform_version?: string | null;
  random_seed?: string | null;
  notes?: string | null;
}

export interface IntegrityVerificationResponse {
  verified: boolean;
  checksum?: string;
  reason?: string;
  stored?: string;
  current?: string;
}

export interface RegCheckPushResponse {
  status?: string;
  record_id?: string;
  error?: string;
  local_id?: string;
}

export interface SimulationCreate {
  drug_id: string;
  population_id?: string;
  species?: string;
  dose_mg: number;
  admin_route?: string;
  duration_hr?: number;
}

export interface Simulation {
  id: string;
  drug_id: string;
  population_id?: string;
  species?: string;
  dose_mg: number;
  admin_route?: string;
  duration_hr: number;
  status: 'queued' | 'running' | 'complete' | 'failed' | 'cancelled';
  celery_task_id?: string;
  result_data?: SimulationResult;
  error_message?: string;
  model_version?: string;
  created_at?: string;
  completed_at?: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
}
