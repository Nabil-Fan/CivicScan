import React, { useEffect, useMemo, useState } from 'react';
import { SpatialPoint } from '../../types/spatial';
import { PredictSimulationResponse } from '../../types/summary';
import { simulatePrediction } from '../../services/api';
import { f1, f2, f3, f4 } from '../../utils/formatters';
import { DEFAULT_OLS_BETAS, VARIABLE_LABELS, generatePinpointDiagnosis } from '../../utils/diagnosisEngine';
import { Calculator, ChevronDown, ChevronUp, SlidersHorizontal } from 'lucide-react';

interface PinpointInspectorProps {
  point: SpatialPoint | null;
  allPoints: SpatialPoint[];
  onSelectCountyName: (name: string) => void;
  olsBetas?: Record<string, number>;
  gwrBw?: number;
}

function formatTermSign(val: number): string {
  return `${val >= 0 ? '+ ' : '- '}${f2(Math.abs(val))}`;
}

function describeBias(diff: number): string {
  if (Math.abs(diff) < 0.25) return 'Hampir tepat';
  return diff < 0
    ? `Kerendahan ${f2(Math.abs(diff))} poin`
    : `Ketinggian ${f2(diff)} poin`;
}

export const PinpointInspector: React.FC<PinpointInspectorProps> = ({
  point,
  allPoints,
  onSelectCountyName,
  olsBetas = DEFAULT_OLS_BETAS,
  gwrBw = 127,
}) => {
  const [showCalculationDetails, setShowCalculationDetails] = useState(true);
  const [showSimulator, setShowSimulator] = useState(false);
  const [simPov, setSimPov] = useState(15);
  const [simRural, setSimRural] = useState(40);
  const [simUnemp, setSimUnemp] = useState(5);
  const [simResult, setSimResult] = useState<PredictSimulationResponse | null>(null);
  const [simLoading, setSimLoading] = useState(false);

  useEffect(() => {
    if (!point) return;
    setSimPov(Number((point.features?.Pct_Poverty ?? 15).toFixed(1)));
    setSimRural(Number((point.features?.Rurality_Score ?? 40).toFixed(1)));
    setSimUnemp(Number((point.features?.Unemployment_Rate ?? 5).toFixed(1)));
    setSimResult(null);
  }, [point]);

  const sortedPointsWithTags = useMemo(() => {
    return [...allPoints]
      .sort((a, b) => a.name.localeCompare(b.name))
      .map((pt) => {
        const errO = Math.abs(pt.observed - pt.pred_ols);
        const errG = Math.abs(pt.observed - pt.pred_gwr);
        const winTag = errO - errG > 0.25 ? '[GWR]' : errG - errO > 0.25 ? '[OLS]' : '[Imbang]';
        return { pt, winTag };
      });
  }, [allPoints]);

  if (!point) {
    return (
      <div className="card inspector-card" style={{ padding: '22px' }}>
        <p className="hint">Pilih titik kabupaten pada peta untuk melihat evaluasi model.</p>
      </div>
    );
  }

  const diag = generatePinpointDiagnosis(point, olsBetas);

  // Simpangan prediksi (ŷ - y): negatif = prediksi kerendahan, positif = ketinggian
  const diffOls = point.pred_ols - point.observed;
  const diffGwr = point.pred_gwr - point.observed;

  const povVal = point.features?.Pct_Poverty ?? 0;
  const ruralVal = point.features?.Rurality_Score ?? 0;
  const unempVal = point.features?.Unemployment_Rate ?? 0;

  const rNote = ruralVal >= 60 ? '(Pedesaan)' : ruralVal < 25 ? '(Metropolitan)' : '(Transisi/Suburban)';

  let sublabel = point.region_type
    ? `${point.region_type}${point.rucc ? ` • RUCC ${point.rucc}` : ''}`
    : `Kabupaten #${point.id}`;
  if (point.name.includes('Hinsdale County, CO')) sublabel = 'Pegunungan Colorado';
  else if (point.name.includes('Mellette County')) sublabel = 'Pelosok South Dakota';
  else if (point.name.includes('Falls Church')) sublabel = 'Metro D.C. Tertinggi Nasional';
  else if (point.name.includes('Los Alamos')) sublabel = 'Pusat Riset Nasional (Non-Metro)';

  const r2Val = point.local_r2 ?? 0;
  const r2Note = r2Val >= 0.6 ? '(Tinggi)' : r2Val >= 0.35 ? '(Sedang)' : '(Rendah)';
  const localCn = point.local_cn ?? 11.2;
  const cnStatus = localCn < 30 ? 'Stabil (< 30)' : 'Waspada';

  const betaKeys = ['Intercept', 'Pct_Poverty', 'Rurality_Score', 'Unemployment_Rate'];

  // OLS calculation decomposition (100% dynamic from olsBetas)
  const olsInt = olsBetas.Intercept ?? DEFAULT_OLS_BETAS.Intercept;
  const olsPovB = olsBetas.Pct_Poverty ?? DEFAULT_OLS_BETAS.Pct_Poverty;
  const olsRuralB = olsBetas.Rurality_Score ?? DEFAULT_OLS_BETAS.Rurality_Score;
  const olsUnempB = olsBetas.Unemployment_Rate ?? DEFAULT_OLS_BETAS.Unemployment_Rate;

  const olsPovEff = olsPovB * povVal;
  const olsRuralEff = olsRuralB * ruralVal;
  const olsUnempEff = olsUnempB * unempVal;

  // GWR calculation decomposition
  const gwrInt = point.local_betas?.Intercept ?? olsInt;
  const gwrPovB = point.local_betas?.Pct_Poverty ?? olsPovB;
  const gwrRuralB = point.local_betas?.Rurality_Score ?? olsRuralB;
  const gwrUnempB = point.local_betas?.Unemployment_Rate ?? olsUnempB;

  const gwrPovEff = gwrPovB * povVal;
  const gwrRuralEff = gwrRuralB * ruralVal;
  const gwrUnempEff = gwrUnempB * unempVal;

  const formatEff = (v: number) => `${v >= 0 ? '+' : ''}${f2(v)}%`;

  return (
    <div
      className="card inspector-card"
      style={{
        boxShadow: 'var(--shadow-card)',
        padding: '22px',
        borderRadius: '12px',
        display: 'flex',
        flexDirection: 'column',
        gap: '14px',
        maxHeight: '660px',
        overflowY: 'auto',
      }}
    >
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: '8px' }}>
        <div>
          <span className="badge badge-primary">Inspeksi Data Sensus ACS &amp; RUCC</span>
          <h3 className="h-xs mt-xs" style={{ fontSize: '18px', color: 'var(--indigo)', marginBottom: '2px' }}>
            {point.name} <small style={{ fontSize: '12px', fontWeight: 'normal', color: '#666' }}>({sublabel})</small>
          </h3>
          <p className="hint" style={{ fontSize: '12px', margin: 0 }}>
            Koordinat: ({point.lat.toFixed(3)}, {point.lon.toFixed(3)}) &bull; {allPoints.length.toLocaleString()} Kabupaten AS
          </p>
        </div>
        <span className={`badge ${diag.badgeClass}`} style={{ fontSize: '11px', padding: '6px 12px', fontWeight: 700 }}>
          {diag.badgeText}
        </span>
      </div>

      {/* 3 Pilar Skor Head-to-Head */}
      <div className="stats-mini" style={{ gridTemplateColumns: 'repeat(3, 1fr)', gap: '10px' }}>
        <div style={{ background: '#f4f6fa', borderTop: '3px solid var(--indigo)', padding: '10px 8px', borderRadius: '6px' }}>
          <span className="stat-num-sm" style={{ color: 'var(--indigo)' }}>
            {f2(point.observed)}%
          </span>
          <small style={{ color: '#444', fontWeight: 700 }}>Sensus Riil (S1+)</small>
        </div>
        <div style={{ background: '#fff8f6', borderTop: '3px solid var(--clay)', padding: '10px 8px', borderRadius: '6px' }}>
          <span className="stat-num-sm" style={{ color: 'var(--clay)' }}>
            {f2(point.pred_ols)}%
          </span>
          <small style={{ color: diag.winner === 'ols' ? '#1e40af' : '#c0392b', fontWeight: 700 }}>
            Global OLS &bull; {describeBias(diffOls)}
          </small>
        </div>
        <div style={{ background: '#fcfbf5', borderTop: '3px solid var(--gold)', padding: '10px 8px', borderRadius: '6px' }}>
          <span className="stat-num-sm text-gold">
            {f2(point.pred_gwr)}%
          </span>
          <small style={{ color: diag.winner === 'gwr' ? '#166534' : '#b45309', fontWeight: 700 }}>
            Lokal GWR &bull; {describeBias(diffGwr)}
          </small>
        </div>
      </div>

      {/* Kotak Diagnostik Mengapa Model Unggul di Titik Ini */}
      <div
        className="notice"
        style={{
          margin: 0,
          background: '#fffcf7',
          borderLeft: '4px solid var(--gold)',
          padding: '14px 16px',
          fontSize: '13px',
          lineHeight: 1.6,
        }}
      >
        <div style={{ fontWeight: 700, color: 'var(--indigo)', fontSize: '13.5px', marginBottom: '5px' }}>
          {diag.headline}
        </div>
        <div style={{ fontSize: '12.5px', lineHeight: 1.6, color: '#222' }}>
          {diag.reason}
        </div>
        <div
          style={{
            fontSize: '11.5px',
            color: '#666',
            borderTop: '1px dashed rgba(0,0,0,0.12)',
            paddingTop: '6px',
            marginTop: '8px',
            display: 'flex',
            justifyContent: 'space-between',
            flexWrap: 'wrap',
            gap: '4px',
          }}
        >
          <span>Error OLS: <b>±{f2(diag.errOls)}%</b></span>
          <span>Error GWR: <b>±{f2(diag.errGwr)}%</b></span>
          <span>Local R²: <b>{f3(point.local_r2)}</b></span>
          <span>Local CN: <b>{f1(localCn)}</b> ({cnStatus})</span>
        </div>
      </div>

      {/* BEDAH PERHITUNGAN MATEMATIS OLS VS GWR */}
      <div style={{ background: '#f8fafc', border: '1px solid #e2e8f0', borderRadius: '8px', padding: '14px 16px' }}>
        <div
          style={{
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
            cursor: 'pointer',
            userSelect: 'none',
          }}
          onClick={() => setShowCalculationDetails(!showCalculationDetails)}
        >
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <Calculator size={16} color="var(--indigo)" />
            <strong style={{ fontSize: '13px', color: 'var(--indigo)' }}>
              Bedah Perhitungan Rumus: OLS vs GWR di Titik Ini
            </strong>
          </div>
          <button
            type="button"
            className="btn-link"
            style={{ padding: 0, background: 'none', border: 'none', color: '#64748b', cursor: 'pointer', display: 'flex', alignItems: 'center' }}
          >
            {showCalculationDetails ? <ChevronUp size={16} /> : <ChevronDown size={16} />}
          </button>
        </div>

        {showCalculationDetails && (
          <div style={{ marginTop: '12px', display: 'flex', flexDirection: 'column', gap: '12px' }}>
            {/* Kartu Perhitungan OLS */}
            <div style={{ background: 'white', border: '1px solid #e2e8f0', borderRadius: '6px', padding: '12px', fontSize: '12px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '6px' }}>
                <span className="badge badge-secondary" style={{ fontSize: '10px', padding: '2px 8px' }}>
                  Model Global (OLS)
                </span>
                <span style={{ fontSize: '11px', color: '#64748b' }}>Satu Rumus Kaku Nasional</span>
              </div>

              <div style={{ background: '#f1f5f9', padding: '6px 10px', borderRadius: '4px', fontFamily: 'monospace', fontSize: '10.5px', color: '#1e293b', marginBottom: '6px' }}>
                Y = {f2(olsInt)} {formatTermSign(olsPovB)}(Pov) {formatTermSign(olsRuralB)}(Rural) {formatTermSign(olsUnempB)}(Unemp)
              </div>

              <div style={{ fontSize: '11.5px', lineHeight: 1.6, color: '#334155' }}>
                <div><strong>Langkah Substitusi Nilai:</strong></div>
                <div style={{ fontFamily: 'monospace', fontSize: '10.5px', color: '#475569', marginLeft: '6px' }}>
                  Y = {f2(olsInt)} + ({f4(olsPovB)} &times; {f1(povVal)}) + ({f4(olsRuralB)} &times; {f1(ruralVal)}) + ({f4(olsUnempB)} &times; {f1(unempVal)})
                </div>
                <div style={{ fontFamily: 'monospace', fontSize: '10.5px', color: '#475569', marginLeft: '6px' }}>
                  Y = {f2(olsInt)} {formatEff(olsPovEff)} {formatEff(olsRuralEff)} {formatEff(olsUnempEff)}
                </div>
              </div>

              <div style={{ marginTop: '8px', paddingTop: '6px', borderTop: '1px solid #f1f5f9', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <span>Prediksi OLS: <strong style={{ color: 'var(--clay)' }}>{f2(point.pred_ols)}%</strong></span>
                <small style={{ color: diag.winner === 'ols' ? '#1e40af' : '#c0392b', fontWeight: 600 }}>
                  Selisih (ŷ &minus; y): {diffOls >= 0 ? '+' : ''}{f2(diffOls)} poin
                </small>
              </div>
            </div>

            {/* Kartu Perhitungan GWR */}
            <div style={{ background: 'white', border: '1px solid #fef3c7', borderRadius: '6px', padding: '12px', fontSize: '12px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '6px' }}>
                <span className="badge badge-primary" style={{ fontSize: '10px', padding: '2px 8px' }}>
                  Model Lokal (GWR Spasial)
                </span>
                <span style={{ fontSize: '11px', color: '#b45309' }}>Bobot Khusus Koordinat Ini (bw={Math.round(gwrBw)})</span>
              </div>

              <div style={{ background: '#fffbeb', padding: '6px 10px', borderRadius: '4px', fontFamily: 'monospace', fontSize: '10.5px', color: '#92400e', marginBottom: '6px' }}>
                Y(u,v) = {f2(gwrInt)} {formatTermSign(gwrPovB)}(Pov) {formatTermSign(gwrRuralB)}(Rural) {formatTermSign(gwrUnempB)}(Unemp)
              </div>

              <div style={{ fontSize: '11.5px', lineHeight: 1.6, color: '#334155' }}>
                <div><strong>Langkah Substitusi Nilai:</strong></div>
                <div style={{ fontFamily: 'monospace', fontSize: '10.5px', color: '#475569', marginLeft: '6px' }}>
                  Y = {f2(gwrInt)} + ({f4(gwrPovB)} &times; {f1(povVal)}) + ({f4(gwrRuralB)} &times; {f1(ruralVal)}) + ({f4(gwrUnempB)} &times; {f1(unempVal)})
                </div>
                <div style={{ fontFamily: 'monospace', fontSize: '10.5px', color: '#475569', marginLeft: '6px' }}>
                  Y = {f2(gwrInt)} {formatEff(gwrPovEff)} {formatEff(gwrRuralEff)} {formatEff(gwrUnempEff)}
                </div>
              </div>

              <div style={{ marginTop: '8px', paddingTop: '6px', borderTop: '1px solid #fef3c7', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <span>Prediksi GWR: <strong style={{ color: '#b45309' }}>{f2(point.pred_gwr)}%</strong></span>
                <small style={{ color: diag.winner === 'gwr' ? '#166534' : '#b45309', fontWeight: 600 }}>
                  Selisih (ŷ &minus; y): {diffGwr >= 0 ? '+' : ''}{f2(diffGwr)} poin
                </small>
              </div>
            </div>

            <p style={{ fontSize: '11px', color: '#64748b', margin: 0, lineHeight: 1.5 }}>
              <strong>Makna Fisik Lokal:</strong> Di sekitar titik ini, tiap kenaikan <strong>1% kemiskinan</strong> berkaitan dengan perubahan <strong>{f2(gwrPovB)} poin</strong> persentase sarjana (dibanding tren nasional {f2(olsPovB)} poin).
            </p>
          </div>
        )}
      </div>

      {/* Profil Kabupaten Riil */}
      <div style={{ background: '#fcfcfc', border: '1px solid rgba(0,0,0,0.08)', borderRadius: '8px', padding: '12px 14px' }}>
        <h4 className="label-sm" style={{ color: 'var(--indigo)', marginBottom: '8px' }}>
          Karakteristik Sosioekonomi &amp; Ruralitas Resmi:
        </h4>
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '8px 12px', fontSize: '12px' }}>
          <div>
            <span className="hint" style={{ display: 'block', fontSize: '11px', marginTop: 0 }}>Kemiskinan (ACS 2022):</span>
            <strong>{f1(povVal)}%</strong>
          </div>
          <div>
            <span className="hint" style={{ display: 'block', fontSize: '11px', marginTop: 0 }}>Pengangguran (ACS 2022):</span>
            <strong>{f1(unempVal)}%</strong>
          </div>
          <div>
            <span className="hint" style={{ display: 'block', fontSize: '11px', marginTop: 0 }}>Skor Ruralitas (RUCC 2023):</span>
            <strong>{f1(ruralVal)} {rNote}</strong>
          </div>
          <div>
            <span className="hint" style={{ display: 'block', fontSize: '11px', marginTop: 0 }}>Kecocokan Lokal (R²):</span>
            <strong className="text-gold">{f3(r2Val)} {r2Note}</strong>
          </div>
          {point.pop != null && (
            <div>
              <span className="hint" style={{ display: 'block', fontSize: '11px', marginTop: 0 }}>Populasi Total / 25+:</span>
              <strong>{point.pop.toLocaleString()} / {(point.adult_pop ?? 0).toLocaleString()}</strong>
            </div>
          )}
          {point.median_income != null && (
            <div>
              <span className="hint" style={{ display: 'block', fontSize: '11px', marginTop: 0 }}>Pendapatan Median:</span>
              <strong>${point.median_income.toLocaleString()} / thn</strong>
            </div>
          )}
        </div>
      </div>

      {/* Simulasi What-If via /api/predict */}
      <div style={{ background: '#f8fafc', border: '1px solid #e2e8f0', borderRadius: '8px', padding: '12px 14px' }}>
        <div
          style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', cursor: 'pointer', userSelect: 'none' }}
          onClick={() => setShowSimulator(!showSimulator)}
        >
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <SlidersHorizontal size={15} color="var(--indigo)" />
            <strong style={{ fontSize: '12.5px', color: 'var(--indigo)' }}>
              Simulasi &ldquo;What-If&rdquo; Kebijakan di Titik Ini
            </strong>
          </div>
          {showSimulator ? <ChevronUp size={15} /> : <ChevronDown size={15} />}
        </div>

        {showSimulator && (
          <div style={{ marginTop: '10px', display: 'flex', flexDirection: 'column', gap: '8px', fontSize: '12px' }}>
            <p className="hint" style={{ margin: 0, fontSize: '11px' }}>
              Ubah parameter sosioekonomi lalu jalankan prediksi real-time server OLS vs GWR (koordinat tetap di {point.name}).
            </p>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '8px' }}>
              <label style={{ fontSize: '11px' }}>
                Kemiskinan (%)
                <input
                  type="number"
                  step="0.5"
                  min="0"
                  max="80"
                  className="input-field"
                  value={simPov}
                  onChange={(e) => setSimPov(Number(e.target.value))}
                  style={{ marginTop: '3px', padding: '5px 8px', fontSize: '12px' }}
                />
              </label>
              <label style={{ fontSize: '11px' }}>
                Ruralitas (0-100)
                <input
                  type="number"
                  step="1"
                  min="0"
                  max="100"
                  className="input-field"
                  value={simRural}
                  onChange={(e) => setSimRural(Number(e.target.value))}
                  style={{ marginTop: '3px', padding: '5px 8px', fontSize: '12px' }}
                />
              </label>
              <label style={{ fontSize: '11px' }}>
                Pengangguran (%)
                <input
                  type="number"
                  step="0.5"
                  min="0"
                  max="40"
                  className="input-field"
                  value={simUnemp}
                  onChange={(e) => setSimUnemp(Number(e.target.value))}
                  style={{ marginTop: '3px', padding: '5px 8px', fontSize: '12px' }}
                />
              </label>
            </div>
            <button
              type="button"
              className="btn btn-outline btn-sm"
              disabled={simLoading}
              onClick={async () => {
                setSimLoading(true);
                try {
                  const res = await simulatePrediction(point.x, point.y, {
                    Pct_Poverty: simPov,
                    Rurality_Score: simRural,
                    Unemployment_Rate: simUnemp,
                  });
                  setSimResult(res);
                } finally {
                  setSimLoading(false);
                }
              }}
              style={{ alignSelf: 'flex-start', padding: '6px 12px', fontSize: '11.5px' }}
            >
              {simLoading ? 'Menghitung...' : 'Hitung Prediksi Baru'}
            </button>
            {simResult && (
              <div style={{ background: 'white', border: '1px solid #e2e8f0', borderRadius: '6px', padding: '8px 10px', fontSize: '11.5px' }}>
                <div>
                  Global OLS: <strong>{f2(simResult.pred_ols)}%</strong> &bull; Lokal GWR:{' '}
                  <strong style={{ color: '#b45309' }}>{f2(simResult.pred_gwr)}%</strong>{' '}
                  <small>({simResult.difference >= 0 ? '+' : ''}{f2(simResult.difference)} poin)</small>
                </div>
                <div className="hint" style={{ marginTop: '4px', fontSize: '11px' }}>{simResult.interpretation}</div>
              </div>
            )}
          </div>
        )}
      </div>

      {/* Dropdown Pintas */}
      <div>
        <label htmlFor="quick-county-select" className="label-sm">
          Cari dari {allPoints.length.toLocaleString()} Kabupaten AS:
        </label>
        <select
          id="quick-county-select"
          className="input-field"
          style={{ cursor: 'pointer', fontSize: '13px' }}
          value={point.name}
          onChange={(e) => onSelectCountyName(e.target.value)}
        >
          {sortedPointsWithTags.map(({ pt, winTag }) => (
            <option key={pt.id} value={pt.name}>
              {pt.name} &mdash; Riil {f1(pt.observed)}% {winTag}
            </option>
          ))}
        </select>
      </div>

      {/* Detail Koefisien Matematika Lokal */}
      <details style={{ background: '#faf8f5', border: '1px solid rgba(0,0,0,0.06)', borderRadius: '6px', padding: '8px 12px', fontSize: '12px' }}>
        <summary style={{ fontWeight: 600, cursor: 'pointer', color: 'var(--indigo)', fontSize: '11px', textTransform: 'uppercase' }}>
          Rincian Koefisien Lokal βₖ(u,v) vs Global OLS
        </summary>
        <div className="scroll-x mt-xs">
          <table className="tbl tbl-compact" style={{ fontSize: '12px', background: 'white' }}>
            <thead>
              <tr>
                <th>Faktor</th>
                <th>Global OLS (β)</th>
                <th>Lokal GWR (β(u,v))</th>
              </tr>
            </thead>
            <tbody>
              {betaKeys.map((key) => {
                const bGlobal = olsBetas[key] ?? 0;
                const bLocal = point.local_betas ? (point.local_betas[key] ?? bGlobal) : bGlobal;
                const diffB = bLocal - bGlobal;
                const isDiff = Math.abs(diffB) > 0.05;
                const label = VARIABLE_LABELS[key]?.label ?? key;

                return (
                  <tr key={key}>
                    <td><strong>{label}</strong></td>
                    <td>{f4(bGlobal)}</td>
                    <td className={isDiff ? 'text-gold font-bold' : ''}>
                      <strong>{f4(bLocal)}</strong>
                      {isDiff && (
                        <small style={{ fontSize: '10px', marginLeft: '6px', color: diffB > 0 ? '#166534' : '#c0392b' }}>
                          ({diffB > 0 ? '+' : ''}{f3(diffB)})
                        </small>
                      )}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </details>
    </div>
  );
};
