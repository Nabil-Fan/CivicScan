import { SpatialPoint, PinpointDiagnosis } from '../types/spatial';
import { f1, f2, f3 } from './formatters';

export const DEFAULT_OLS_BETAS: Record<string, number> = {
  Intercept: 41.8004,
  Pct_Poverty: -0.5762,
  Rurality_Score: -0.1632,
  Unemployment_Rate: -0.2381,
};

export const VARIABLE_LABELS: Record<string, { label: string; short: string; unit: string }> = {
  Intercept: { label: 'Intersep Dasar (Konstanta)', short: 'Intersep', unit: '' },
  Pct_Bachelor_Degree: { label: 'Lulusan Sarjana S1+ (%)', short: 'Sarjana', unit: '%' },
  Pct_Poverty: { label: 'Kemiskinan Keluarga (%)', short: 'Pov', unit: '%' },
  Rurality_Score: { label: 'Skor Ruralitas Resmi (0-100)', short: 'Rural', unit: '' },
  Unemployment_Rate: { label: 'Tingkat Pengangguran (%)', short: 'Unemp', unit: '%' },
};

export function generatePinpointDiagnosis(
  p: SpatialPoint,
  olsBetas: Record<string, number> = DEFAULT_OLS_BETAS
): PinpointDiagnosis {
  const errOls = Math.abs(p.observed - p.pred_ols);
  const errGwr = Math.abs(p.observed - p.pred_gwr);
  const diff = errOls - errGwr;
  const pctGain = errOls > 0.01 ? Math.max(0, ((errOls - errGwr) / errOls) * 100) : 0;
  const pctOlsGain = errGwr > 0.01 ? Math.max(0, ((errGwr - errOls) / errGwr) * 100) : 0;

  const pov = p.features?.Pct_Poverty ?? 0;
  const ruralScore = p.features?.Rurality_Score ?? 50;
  const unemp = p.features?.Unemployment_Rate ?? 0;
  const localR2 = p.local_r2 ?? 0;

  const bPovGlobal = olsBetas.Pct_Poverty ?? DEFAULT_OLS_BETAS.Pct_Poverty;
  const bPovLocal = p.local_betas?.Pct_Poverty ?? bPovGlobal;
  const bIntGlobal = olsBetas.Intercept ?? DEFAULT_OLS_BETAS.Intercept;
  const bIntLocal = p.local_betas?.Intercept ?? bIntGlobal;

  let winner: 'gwr' | 'ols' | 'tie' = 'tie';
  let badgeClass = 'badge-winner-tie';
  let badgeText = `Model Berimbang (±${f2(Math.abs(diff))}%)`;
  let headline = '';
  let reason = '';

  if (diff > 0.25) {
    winner = 'gwr';
    badgeClass = 'badge-winner-gwr';
    badgeText = `Galat GWR ${f1(pctGain)}% Lebih Kecil`;

    if (p.pred_ols < 0) {
      headline = 'Kegagalan Ekstrapolasi Linier OLS (Prediksi Minus Mustahil)';
      reason = `Model Global (OLS) memaksakan garis tren nasional sehingga memprediksi angka negatif mustahil (${f2(p.pred_ols)}%) di wilayah miskin/pelosok. Model Lokal (GWR) menyesuaikan tetangga sekitar agar prediksi realistis (${f2(p.pred_gwr)}% vs riil ${f2(p.observed)}%).`;
    } else if (ruralScore <= 25 && p.observed >= 45) {
      headline = 'Koridor Metropolitan & Sentra Penyerapan Tenaga Ahli';
      reason = `GWR menangkap efek aglomerasi perkotaan dan konsentrasi industri pengetahuan (Local R² = ${f3(localR2)}). Intersep lokal bergeser ke ${f2(bIntLocal)} (vs OLS ${f2(bIntGlobal)}) sehingga galat terpangkas ${f1(pctGain)}%.`;
    } else if (ruralScore >= 50 && p.observed >= 40) {
      headline = 'Wilayah Non-Metro dengan Ekonomi Berpendidikan Tinggi';
      reason = `Meski memiliki skor ruralitas ${f1(ruralScore)}, wilayah ini mencatat ${f1(p.observed)}% lulusan sarjana (misal sentra riset, wisata pegunungan, atau kampus). GWR membaca pola klaster lokal dengan memangkas galat ${f1(pctGain)}%.`;
    } else {
      headline = 'Keunggulan Variasi Spasial Lokal (Non-Stasioneritas Nyata)';
      reason = `Sensitivitas kemiskinan lokal (${f2(bPovLocal)} vs global ${f2(bPovGlobal)}) dan pengangguran (${f1(unemp)}%) di sini berbeda dari rata-rata AS. GWR memangkas galat sebesar ${f1(pctGain)}% (Local R² = ${f3(localR2)}).`;
    }
  } else if (diff < -0.25) {
    winner = 'ols';
    badgeClass = 'badge-winner-ols';
    badgeText = `OLS Lebih Dekat (selisih ${f2(Math.abs(diff))} poin)`;
    headline = 'Wilayah Berkarakter Rata-Rata (Sesuai Tren Global)';
    reason = `Model Global (OLS) sedikit lebih dekat di titik ini karena profil kemiskinan (${f1(pov)}%), ruralitas (${f1(ruralScore)}), dan pengangguran (${f1(unemp)}%) sejajar dengan garis tren rata-rata AS.`;
  } else {
    winner = 'tie';
    badgeClass = 'badge-winner-tie';
    badgeText = `Selisih Tipis (≤ ${f2(Math.abs(diff))} poin)`;
    headline = 'Kesepakatan Prediksi Lokal & Global (Zona Seimbang)';
    reason = `Baik Model Global (OLS) maupun Model Lokal (GWR) menghasilkan prediksi hampir identik (beda kurang dari 0.25 poin).`;
  }

  return {
    winner,
    badgeClass,
    badgeText,
    headline,
    reason,
    errOls,
    errGwr,
    pctGain,
    pctOlsGain,
  };
}
