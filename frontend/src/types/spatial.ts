export type LocalBetas = Record<string, number>;

export type SpatialFeatures = Record<string, number>;

export interface SpatialPoint {
  id: number;
  name: string;
  pop?: number;
  adult_pop?: number;
  median_income?: number;
  rucc?: number;
  omb?: string;
  region_type?: string;
  lat: number;
  lon: number;
  x: number;
  y: number;
  observed: number;
  pred_ols: number;
  pred_gwr: number;
  resid_ols: number;
  resid_gwr: number;
  features: SpatialFeatures;
  local_r2: number;
  local_cn?: number;
  local_betas: LocalBetas;
}

export type WinnerState = 'gwr' | 'ols' | 'tie';

export interface PinpointDiagnosis {
  winner: WinnerState;
  badgeClass: string;
  badgeText: string;
  headline: string;
  reason: string;
  errOls: number;
  errGwr: number;
  pctGain: number;
  pctOlsGain: number;
}

export type LayerType = 'observed' | 'local_r2' | 'resid_ols' | 'resid_gwr';
