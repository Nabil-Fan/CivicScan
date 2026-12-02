export interface StatusResponse {
  ready: boolean;
  dataset_name: string;
  n_samples: number;
  target: string;
  features: string[];
  delta_aicc: number;
  best_model?: string;
  r2_improvement_pct?: number;
}

export interface ScientificPaper {
  number: number;
  short_author: string;
  title: string;
  authors: string;
  journal: string;
  doi: string;
  doi_url: string;
  focus_comparison: string;
}

export interface OlsCoefficient {
  variable: string;
  coef: number;
  std_err: number;
  t_stat: number;
  p_value: number;
  ci_lower: number;
  ci_upper: number;
}

export interface GwrCoefficientSummary {
  variable: string;
  min: number;
  q1: number;
  median: number;
  q3: number;
  max: number;
  std: number;
}

export interface ResultsData {
  meta: {
    dataset_name: string;
    description: string;
    target: string;
    features: string[];
    n_samples: number;
    timestamp: string;
  };
  audit: {
    dataset_name: string;
    observations: number;
    target: string;
    features: string[];
    vif: Record<string, number>;
    vif_status: string;
    coordinates?: {
      x_min: number;
      x_max: number;
      y_min: number;
      y_max: number;
    };
  };
  ols: {
    r2: number;
    adj_r2: number;
    aic: number;
    aicc: number;
    bic: number;
    rss: number;
    f_stat: number;
    f_pvalue: number;
    jarque_bera_p?: number;
    coefficients: OlsCoefficient[];
  };
  gwr: {
    bandwidth: number;
    bandwidth_type: string;
    kernel: string;
    r2: number;
    adj_r2: number;
    aic: number;
    aicc: number;
    bic: number;
    rss: number;
    effective_parameters?: number;
    local_r2_stats?: {
      min: number;
      mean: number;
      median: number;
      max: number;
    };
    coefficients_summary: GwrCoefficientSummary[];
    local_collinearity?: {
      cn_min: number;
      cn_median: number;
      cn_max: number;
      pct_over_30: number;
      is_safe: boolean;
    };
  };
  moran: {
    ols_moran_i: number;
    ols_p_value: number;
    ols_z_score: number;
    ols_spatial_bias: boolean;
    gwr_moran_i: number;
    gwr_p_value: number;
    gwr_z_score: number;
    gwr_spatial_bias: boolean;
    reduction_pct?: number;
    verdict: string;
    k_neighbors: number;
  };
  anova: {
    f_statistic: number;
    p_value: number;
    is_significant: boolean;
    interpretation: string;
    df_numerator?: number;
    df_denominator?: number;
  };
  spatial_cv?: {
    n_folds: number;
    method: string;
    ols: { rmse: number; mae: number; r2_cv: number };
    gwr: { rmse: number; mae: number; r2_cv: number };
    rmse_reduction_pct: number;
  };
  sensitivity_rucc?: {
    features: string[];
    vif: Record<string, number>;
    ols_r2: number;
    ols_aicc: number;
    gwr_bw: number;
    gwr_r2: number;
    gwr_aicc: number;
    delta_aicc: number;
    ols_moran_i: number;
    gwr_moran_i: number;
    gwr_moran_p: number;
    cn_max: number;
    conclusion: string;
  };
  data_hygiene?: {
    raw_education_rows: number;
    joined_all_us_rows: number;
    contiguous_before_outlier_filter: number;
    connecticut_planning_regions_dropped: number;
    min_adult_pop_threshold: number;
    dropped_micro_outliers: Array<{
      FIPS_Code: string;
      county_name: string;
      state_abbr: string;
      total_25_plus: number;
    }>;
    final_clean_rows: number;
  };
  point_comparison?: {
    total: number;
    tie_threshold: number;
    gwr_wins: number;
    ols_wins: number;
    ties: number;
    gwr_win_pct: number;
    ols_win_pct: number;
    tie_pct: number;
    ols_negative_count: number;
    ols_negative_counties: Array<{
      name: string;
      observed: number;
      pred_ols: number;
      pred_gwr: number;
    }>;
    gwr_negative_count: number;
    gwr_over_100_count: number;
    extreme_examples: Array<{
      name: string;
      region_type: string;
      rucc: number;
      observed: number;
      pred_ols: number;
      pred_gwr: number;
      diff_ols: number;
      diff_gwr: number;
      precision_gain_pct: number;
    }>;
  };
  comparison: {
    best_model: string;
    delta_aicc: number;
    bic_delta?: number;
    delta_r2: number;
    r2_improvement_pct: number;
    aicc_verdict: string;
  };
}

export interface PredictSimulationResponse {
  pred_ols: number;
  pred_gwr: number;
  difference: number;
  interpretation: string;
}

// Alias for backward compatibility
export type ModelSummary = ResultsData;
