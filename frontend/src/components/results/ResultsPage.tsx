import React, { useEffect, useState, useMemo } from 'react';
import { ResultsData, ScientificPaper } from '../../types/summary';
import { fetchResults, fetchPapers } from '../../services/api';
import { f1, f2, f3, f4 } from '../../utils/formatters';
import { Search, Download, Copy, Check, ExternalLink, Star } from 'lucide-react';

export const ResultsPage: React.FC = () => {
  const [data, setData] = useState<ResultsData | null>(null);
  const [papers, setPapers] = useState<ScientificPaper[]>([]);
  const [searchQuery, setSearchQuery] = useState('');
  const [copied, setCopied] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([fetchResults(), fetchPapers()])
      .then(([resData, resPapers]) => {
        setData(resData);
        setPapers(resPapers);
        setLoading(false);
      })
      .catch((err) => {
        setError(err.message || 'Gagal memuat hasil');
        setLoading(false);
      });
  }, []);

  const filteredPapers = useMemo(() => {
    if (!searchQuery.trim()) return papers;
    const q = searchQuery.toLowerCase().trim();
    return papers.filter((p) =>
      p.title.toLowerCase().includes(q) ||
      p.authors.toLowerCase().includes(q) ||
      p.journal.toLowerCase().includes(q) ||
      p.focus_comparison.toLowerCase().includes(q)
    );
  }, [papers, searchQuery]);

  const latexCode = useMemo(() => {
    if (!data) return '';
    const { ols, gwr, moran, comparison, spatial_cv } = data;
    const cvRow = spatial_cv
      ? `\nSpatial 5-Fold CV RMSE & ${f3(spatial_cv.ols.rmse)} & ${f3(spatial_cv.gwr.rmse)} & -${f2(spatial_cv.rmse_reduction_pct)}\\% \\\\`
      : '';
    return `% Tabel Komparasi Model Biasa (OLS) vs Model GWR
\\begin{table}[htbp]
\\centering
\\caption{Perbandingan Kinerja Model Biasa (OLS) dan Model GWR}
\\label{tab:ols_vs_gwr_comparison}
\\begin{tabular}{lccc}
\\toprule
\\textbf{Metrik Evaluasi} & \\textbf{Model Biasa (OLS)} & \\textbf{Model GWR} & \\textbf{Perubahan ($\\Delta$)} \\\\
\\midrule
$R^2$ (Koefisien Determinasi) & ${f4(ols.r2)} & ${f4(gwr.r2)} & +${f4(comparison.delta_r2)} (${f1(comparison.r2_improvement_pct)}\\%) \\\\
Adjusted $R^2$ & ${f4(ols.adj_r2)} & ${f4(gwr.adj_r2)} & +${f4(gwr.adj_r2 - ols.adj_r2)} \\\\
AIC & ${f2(ols.aic)} & ${f2(gwr.aic)} & ${f2(gwr.aic - ols.aic)} \\\\
AICc & ${f2(ols.aicc)} & ${f2(gwr.aicc)} & ${f2(comparison.delta_aicc)} \\\\
RSS & ${f2(ols.rss)} & ${f2(gwr.rss)} & ${f2(gwr.rss - ols.rss)} \\\\${cvRow}
Moran's I Residual ($p$-val) & ${f4(moran.ols_moran_i)} (${f3(moran.ols_p_value)}) & ${f4(moran.gwr_moran_i)} (${f3(moran.gwr_p_value)}) & Reduksi Autokorelasi \\\\
Bandwidth Spasial & - & ${f1(gwr.bandwidth)} (${gwr.bandwidth_type}) & - \\\\
\\midrule
\\textbf{Keputusan Model Terbaik} & \\multicolumn{3}{c}{\\textbf{${comparison.best_model}}} \\\\
\\bottomrule
\\end{tabular}
\\end{table}`;
  }, [data]);

  const handleCopyLatex = () => {
    if (!latexCode) return;
    navigator.clipboard.writeText(latexCode).then(() => {
      setCopied(true);
      setTimeout(() => setCopied(false), 2200);
    });
  };

  if (loading) {
    return (
      <div className="container" style={{ padding: '80px 0', textAlign: 'center' }}>
        <p className="lead">Memuat matriks hasil ekonometrika 3.097 kabupaten dan 22 paper acuan...</p>
      </div>
    );
  }

  if (error || !data) {
    return (
      <div className="container" style={{ padding: '80px 0', textAlign: 'center' }}>
        <div className="card empty">
          <h2 className="h-sm">Belum ada hasil eksperimen</h2>
          <p>Jalankan pipeline dari terminal, lalu muat ulang halaman ini:</p>
          <pre>python pipeline.py run</pre>
        </div>
      </div>
    );
  }

  const { ols, gwr, moran, anova, comparison, spatial_cv, sensitivity_rucc, data_hygiene, point_comparison } = data;
  const moranReductionPct = moran.ols_moran_i > 0
    ? ((moran.ols_moran_i - moran.gwr_moran_i) / moran.ols_moran_i) * 100
    : 0;

  const formatDiffCell = (diff: number) => {
    const dir = Math.abs(diff) < 0.25 ? 'Tepat' : diff < 0 ? 'Kerendahan' : 'Ketinggian';
    return `${diff >= 0 ? '+' : ''}${f2(diff)} poin (${dir})`;
  };

  return (
    <main>
      {/* Hero Header */}
      <section className="hero hero-slim">
        <div className="container">
          <div className="badge badge-primary mb-xs">Evaluasi Ilmiah &amp; Komparasi Kinerja</div>
          <h1 className="display">Hasil Eksperimen Komparasi</h1>
          <p className="script">evaluasi empiris Model Global (OLS) vs Model Lokal (GWR)</p>
          <p className="lead" style={{ maxWidth: '800px', marginTop: '8px', marginLeft: 0, marginRight: 'auto', textAlign: 'left' }}>
            Halaman ini merangkum pembuktian statistik di {data.meta.n_samples.toLocaleString()} kabupaten AS (U.S. Census ACS 2022 &amp; USDA RUCC 2023) terkait faktor penentu kelulusan sarjana: membongkar di mana Model Global (OLS) meleset, kapan Model Lokal (GWR) unggul, dan batasan akademisnya secara jujur.
          </p>

          {/* Ringkasan Eksekutif Bahasa Awam */}
          <div className="card mt-sm" style={{ borderLeft: '5px solid var(--indigo)', background: '#f8fafc', textAlign: 'left', marginTop: '18px' }}>
            <span className="badge badge-primary">Ringkasan Jawaban untuk Pembaca Umum</span>
            <h2 className="h-xs mt-xs" style={{ color: 'var(--indigo)' }}>Jadi, Apa Kesimpulan Riset Ini dalam 3 Poin?</h2>
            <ol style={{ margin: '8px 0 0', paddingLeft: '18px', fontSize: '13.5px', lineHeight: 1.65, color: '#334155' }}>
              <li>
                <strong>Kemiskinan adalah faktor paling dominan:</strong> Secara nasional, setiap kenaikan 10 poin persen kemiskinan berkaitan dengan turunnya sekitar <strong>5.8 poin</strong> lulusan sarjana (lebih kuat dibanding efek skor ruralitas atau pengangguran).
              </li>
              <li>
                <strong>Satu rumus nasional (OLS) gagal di wilayah ekstrem:</strong> OLS memprediksi persentase sarjana <strong>negatif mustahil</strong> (hingga <code>-7.50%</code>) di {point_comparison ? point_comparison.ols_negative_count : 6} kabupaten termiskin, sedangkan GWR tidak pernah menghasilkan prediksi di bawah 0% ataupun di atas 100%.
              </li>
              <li>
                <strong>GWR unggul di mayoritas wilayah, namun bukan tanpa batas:</strong> Dari {data.meta.n_samples.toLocaleString()} kabupaten, GWR lebih akurat di <strong>{point_comparison ? `${point_comparison.gwr_wins.toLocaleString()} kabupaten (${f1(point_comparison.gwr_win_pct)}%)` : '61.1%'}</strong>, sementara di wilayah perkotaan/riset ekstrem (seperti Falls Church, VA 78.9%) keduanya masih meleset karena faktor kampus/industri riset tidak ada di 3 variabel sosial ekonomi.
              </li>
            </ol>
          </div>
        </div>
      </section>

      {/* KPI Summary Banner */}
      <section className="section" style={{ paddingBottom: '10px' }}>
        <div className="container">
          <div className="stats" style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: '16px' }}>
            <div className="card stat-card">
              <p className="label">Peningkatan Akurasi (R²)</p>
              <div className="stat-row">
                <span className="stat-main">{f3(gwr.r2)}</span>
                <span className="badge badge-success">+{f3(comparison.delta_r2)} (+{f1(comparison.r2_improvement_pct)}%)</span>
              </div>
              <p className="hint">Model Global (OLS): {f3(ols.r2)}</p>
            </div>

            <div className="card stat-card">
              <p className="label">Perubahan AICc (Δ AICc)</p>
              <div className="stat-row">
                <span className="stat-main text-gold">{f2(comparison.delta_aicc)}</span>
                <span className="badge badge-primary">Lokal GWR Unggul</span>
              </div>
              <p className="hint">OLS: {f2(ols.aicc)} &rarr; GWR: {f2(gwr.aicc)}</p>
            </div>

            <div className="card stat-card">
              <p className="label">Uji Moran&apos;s I Residual</p>
              <div className="stat-row">
                <span className="stat-main">{f4(moran.gwr_moran_i)}</span>
                <span className="badge badge-success">
                  {moran.gwr_p_value >= 0.05 ? 'Acak Bersih' : `Tereduksi ${f1(moranReductionPct)}%`}
                </span>
              </div>
              <p className="hint">OLS: {f4(moran.ols_moran_i)} &rarr; GWR: {f4(moran.gwr_moran_i)} (k={moran.k_neighbors})</p>
            </div>

            <div className="card stat-card">
              <p className="label">Bandwidth Optimal (b*)</p>
              <div className="stat-row">
                <span className="stat-main">{f1(gwr.bandwidth)}</span>
                <span className="badge badge-secondary">{gwr.bandwidth_type}</span>
              </div>
              <p className="hint">Menengok {Math.round(gwr.bandwidth)} tetangga terdekat (AICc)</p>
            </div>
          </div>
        </div>
      </section>

      {/* Bagian 1: Di Mana GWR Menang & Bukti Lapangan */}
      <section className="section" id="keunggulan-gwr" style={{ paddingTop: '20px' }}>
        <div className="container">
          <div className="card" style={{ borderLeft: '5px solid #2e7d32', background: '#fafdfa' }}>
            <span className="badge badge-success">Bedah Keunggulan &amp; Transparansi Wilayah</span>
            <h2 className="h-sm mt-xs" style={{ color: '#1a5323' }}>Kapan GWR Unggul dan Bagaimana Distribusi Kemenangannya?</h2>
            <p style={{ fontSize: '14px', lineHeight: 1.6, color: '#222', marginTop: '8px' }}>
              Model Global (OLS) memaksakan satu angka rata-rata untuk seluruh wilayah (asumsi stasioneritas). Dari {data.meta.n_samples.toLocaleString()} kabupaten:{' '}
              <strong>GWR lebih presisi di {point_comparison ? `${point_comparison.gwr_wins.toLocaleString()} kabupaten (${f1(point_comparison.gwr_win_pct)}%)` : '61.1%'}</strong>,{' '}
              OLS lebih dekat di {point_comparison ? `${point_comparison.ols_wins.toLocaleString()} kabupaten (${f1(point_comparison.ols_win_pct)}%)` : '31.9%'} (terutama yang berkarakter dekat rata-rata nasional), dan{' '}
              {point_comparison ? `${point_comparison.ties.toLocaleString()} kabupaten (${f1(point_comparison.tie_pct)}%)` : '7.0%'} imbang (&le; 0.25 poin).
            </p>

            <div className="grid-3 mt-sm" style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: '16px' }}>
              <div style={{ background: 'white', padding: '16px', borderRadius: '8px', border: '1px solid #dceede' }}>
                <strong style={{ color: '#1a5323', fontSize: '14px' }}>1. Menghindari Prediksi Minus Mustahil OLS</strong>
                <p style={{ fontSize: '13px', lineHeight: 1.5, marginTop: '6px', color: '#444' }}>
                  Akibat garis kemiskinan global terlalu kaku (-0.58), OLS memprediksi persentase sarjana negatif di {point_comparison ? point_comparison.ols_negative_count : 6} kabupaten termiskin (seperti Mellette, SD: -5.77% vs riil 11.94%). GWR menyesuaikannya menjadi 12.31% (0 kabupaten negatif).
                </p>
              </div>

              <div style={{ background: 'white', padding: '16px', borderRadius: '8px', border: '1px solid #dceede' }}>
                <strong style={{ color: '#1a5323', fontSize: '14px' }}>2. Menangkap Ekosistem Riset &amp; Wisata Pegunungan</strong>
                <p style={{ fontSize: '13px', lineHeight: 1.5, marginTop: '6px', color: '#444' }}>
                  Di kabupaten terpencil berpendidikan tinggi seperti Hinsdale (CO, riil 44.60%) atau klaster riset Los Alamos (NM, riil 69.67%), OLS kerendahan -22 hingga -40 poin. Dengan bandwidth {f1(gwr.bandwidth)} tetangga, GWR memangkas galat 46% hingga 95%-nya.
                </p>
              </div>

              <div style={{ background: 'white', padding: '16px', borderRadius: '8px', border: '1px solid #dceede' }}>
                <strong style={{ color: '#1a5323', fontSize: '14px' }}>3. Meredam Autokorelasi &amp; Unggul di Spatial CV</strong>
                <p style={{ fontSize: '13px', lineHeight: 1.5, marginTop: '6px', color: '#444' }}>
                  Moran&apos;s I residual merosot {f1(moranReductionPct)}% dari {f4(moran.ols_moran_i)} ke {f4(moran.gwr_moran_i)}. Pada uji generalisasi 5-Fold Spatial Block CV, GWR juga tetap mengungguli OLS (RMSE {spatial_cv ? f3(spatial_cv.gwr.rmse) : '8.131'} vs {spatial_cv ? f3(spatial_cv.ols.rmse) : '8.435'}).
                </p>
              </div>
            </div>

            {/* Tabel Contoh Konkret Kabupaten Ekstrem (Dinamis dari summary.json) */}
            <div className="mt" style={{ background: 'white', padding: '16px', borderRadius: '8px', border: '1px solid #dceede' }}>
              <h4 className="label" style={{ color: '#1a5323', marginBottom: '4px' }}>Tabel Bukti Konkret di Titik Ekstrem (ACS 2022 &amp; RUCC 2023)</h4>
              <p className="hint" style={{ marginBottom: '8px', fontSize: '12px' }}>
                Konvensi konsisten: <strong>Selisih = Prediksi &minus; Riil (ŷ &minus; y)</strong>. Tanda negatif = model memprediksi terlalu rendah; positif = terlalu tinggi.
              </p>
              <div className="scroll-x mt-xs">
                <table className="tbl tbl-compact" style={{ fontSize: '13px', width: '100%' }}>
                  <thead>
                    <tr style={{ background: '#f1f8f2' }}>
                      <th>Kabupaten</th>
                      <th>Riil (% S1+)</th>
                      <th>Prediksi OLS</th>
                      <th>Selisih OLS (ŷ &minus; y)</th>
                      <th>Prediksi GWR</th>
                      <th>Selisih GWR (ŷ &minus; y)</th>
                      <th>Evaluasi</th>
                    </tr>
                  </thead>
                  <tbody>
                    {(point_comparison?.extreme_examples ?? []).map((ex) => (
                      <tr key={ex.name}>
                        <td>
                          <strong>{ex.name}</strong>
                          <div style={{ fontSize: '11px', color: '#64748b' }}>{ex.region_type} &bull; RUCC {ex.rucc}</div>
                        </td>
                        <td>{f2(ex.observed)}%</td>
                        <td>{f2(ex.pred_ols)}%</td>
                        <td style={{ color: '#c0392b', fontWeight: 600 }}>
                          {formatDiffCell(ex.diff_ols)}{ex.pred_ols < 0 ? ' — Minus!' : ''}
                        </td>
                        <td>{f2(ex.pred_gwr)}%</td>
                        <td style={{ color: Math.abs(ex.diff_gwr) < Math.abs(ex.diff_ols) ? '#27ae60' : '#b45309', fontWeight: 600 }}>
                          {formatDiffCell(ex.diff_gwr)}
                        </td>
                        <td>
                          <span className={`badge ${ex.precision_gain_pct > 1 ? 'badge-success' : 'badge-secondary'}`}>
                            {ex.precision_gain_pct > 1
                              ? `Galat GWR ${f1(ex.precision_gain_pct)}% Lebih Kecil`
                              : 'Setara (Faktor Non-Ekonomi Dominan)'}
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Matriks Perbandingan Performa Model (Tabel Lengkap) */}
      <section className="section" id="tabel-komparasi">
        <div className="container">
          <div className="card">
            <span className="badge badge-primary">Matriks Komparasi Lengkap</span>
            <h2 className="h-sm mt-xs">Perbandingan Performa Global OLS vs Lokal GWR</h2>
            <p className="lead narrow" style={{ marginLeft: 0, marginRight: 'auto', textAlign: 'left' }}>Perbandingan langsung antara Model Global (OLS) dan Model Lokal (GWR) pada dataset Pendidikan Tinggi AS ({data.meta.n_samples.toLocaleString()} kabupaten).</p>

            <div className="scroll-x mt">
              <table className="tbl" style={{ width: '100%', borderCollapse: 'collapse' }}>
                <thead>
                  <tr>
                    <th>Metrik Evaluasi</th>
                    <th>Model Global (OLS)</th>
                    <th>Model Lokal (GWR)</th>
                    <th>Selisih (Δ) / Keterangan</th>
                  </tr>
                </thead>
                <tbody>
                  <tr className="best">
                    <td><strong>Koefisien Determinasi (R²)</strong></td>
                    <td>{f4(ols.r2)}</td>
                    <td><strong className="text-gold">{f4(gwr.r2)}</strong></td>
                    <td>+{f4(comparison.delta_r2)} (+{f1(comparison.r2_improvement_pct)}% varians terjelaskan)</td>
                  </tr>
                  <tr>
                    <td>Adjusted R²</td>
                    <td>{f4(ols.adj_r2)}</td>
                    <td><strong>{f4(gwr.adj_r2)}</strong></td>
                    <td>+{f4(gwr.adj_r2 - ols.adj_r2)}</td>
                  </tr>
                  <tr className="best">
                    <td><strong>Corrected AIC (AICc)</strong></td>
                    <td>{f2(ols.aicc)}</td>
                    <td><strong className="text-gold">{f2(gwr.aicc)}</strong></td>
                    <td><strong>{f2(comparison.delta_aicc)}</strong> ({comparison.aicc_verdict})</td>
                  </tr>
                  <tr>
                    <td>Akaike Information Criterion (AIC)</td>
                    <td>{f2(ols.aic)}</td>
                    <td>{f2(gwr.aic)}</td>
                    <td>{f2(gwr.aic - ols.aic)}</td>
                  </tr>
                  <tr>
                    <td>Bayesian Information Criterion (BIC)</td>
                    <td>{f2(ols.bic)}</td>
                    <td>{f2(gwr.bic)}</td>
                    <td>+{f2(gwr.bic - ols.bic)} (Penalti ENP × ln(N); acuan GWR tetap AICc)</td>
                  </tr>
                  <tr>
                    <td>Residual Sum of Squares (RSS)</td>
                    <td>{f2(ols.rss)}</td>
                    <td>{f2(gwr.rss)}</td>
                    <td>{f2(gwr.rss - ols.rss)} (Penurunan galat tak terjelaskan)</td>
                  </tr>
                  <tr>
                    <td>Effective Parameters (ENP / k<sub>eff</sub>)</td>
                    <td>4.0</td>
                    <td>{gwr.effective_parameters ? f2(gwr.effective_parameters) : '248.92'}</td>
                    <td>Kompleksitas efektif model lokal (df sisa: {anova.df_denominator ? f1(anova.df_denominator) : '2848.1'})</td>
                  </tr>
                  <tr className="best">
                    <td><strong>Uji Moran&apos;s I Residual (p-value)</strong></td>
                    <td>{f4(moran.ols_moran_i)} (p = {f3(moran.ols_p_value)})</td>
                    <td><strong className="text-gold">{f4(moran.gwr_moran_i)} (p = {f3(moran.gwr_p_value)})</strong></td>
                    <td>Reduksi kekuatan autokorelasi {f1(moranReductionPct)}%</td>
                  </tr>
                  <tr>
                    <td>Bandwidth Spasial Optimal</td>
                    <td>– (Global)</td>
                    <td>{f1(gwr.bandwidth)} ({gwr.bandwidth_type})</td>
                    <td>Optimasi Golden Section AICc</td>
                  </tr>
                  <tr style={{ background: '#fbf9f6', fontWeight: 600 }}>
                    <td>Keputusan Model Terbaik</td>
                    <td colSpan={3} style={{ textAlign: 'center', color: 'var(--indigo)', fontSize: '15px' }}>
                      {comparison.best_model}
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>

            {/* ANOVA & Moran's I Grid */}
            <div className="grid-2 mt" style={{ gap: '20px', marginTop: '24px' }}>
              <div className="card" style={{ background: '#fcfcfc', border: '1px solid rgba(0,0,0,0.08)' }}>
                <h3 className="h-xs" style={{ color: 'var(--indigo)' }}>Uji Signifikansi ANOVA (F-Test)</h3>
                <p className="hint" style={{ marginTop: '4px' }}>Menguji apakah penurunan residual GWR dibanding OLS signifikan secara statistik.</p>
                <div className="stats-mini mt-sm" style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '10px' }}>
                  <div style={{ background: 'white', padding: '10px', borderRadius: '6px', border: '1px solid rgba(0,0,0,0.06)' }}>
                    <span className="stat-num-sm">{f3(anova.f_statistic)}</span>
                    <small>F-Statistic (df: {anova.df_numerator ? f1(anova.df_numerator) : '244.9'})</small>
                  </div>
                  <div style={{ background: 'white', padding: '10px', borderRadius: '6px', border: '1px solid rgba(0,0,0,0.06)' }}>
                    <span className="stat-num-sm">{f4(anova.p_value)}</span>
                    <small>p-value</small>
                  </div>
                  <div style={{ background: '#fcfbf5', padding: '10px', borderRadius: '6px', border: '1px solid rgba(198,138,7,0.3)' }}>
                    <span className="stat-num-sm text-gold">{anova.is_significant ? 'Signifikan' : 'Tidak Sig.'}</span>
                    <small>(p &lt; 0.05)</small>
                  </div>
                </div>
                <p className="notice mt-sm" style={{ fontSize: '13px', lineHeight: 1.5 }}>
                  {anova.interpretation}
                </p>
              </div>

              <div className="card" style={{ background: '#fcfcfc', border: '1px solid rgba(0,0,0,0.08)' }}>
                <h3 className="h-xs" style={{ color: 'var(--indigo)' }}>Diagnostik Autokorelasi Spasial (Moran&apos;s I)</h3>
                <p className="hint" style={{ marginTop: '4px' }}>Mengukur apakah sisa error masih mengelompok secara geografis (semakin dekat ke 0 semakin bersih).</p>
                <ul className="plain warn-list mt-sm" style={{ listStyle: 'none', padding: 0, margin: 0, fontSize: '13px', display: 'flex', flexDirection: 'column', gap: '8px' }}>
                  <li style={{ background: 'white', padding: '10px 12px', borderRadius: '6px', border: '1px solid rgba(0,0,0,0.06)' }}>
                    <strong>Residual OLS:</strong> Moran&apos;s I = {f4(moran.ols_moran_i)} (z = {f1(moran.ols_z_score)}, p = {f3(moran.ols_p_value)}) &mdash;{' '}
                    <span className="badge" style={{ background: '#fad2cf', color: '#8a1f11' }}>Klaster Error Kuat</span>
                  </li>
                  <li style={{ background: 'white', padding: '10px 12px', borderRadius: '6px', border: '1px solid rgba(0,0,0,0.06)' }}>
                    <strong>Residual GWR:</strong> Moran&apos;s I = {f4(moran.gwr_moran_i)} (z = {f1(moran.gwr_z_score)}, p = {f3(moran.gwr_p_value)}) &mdash;{' '}
                    <span className="badge badge-success">
                      {moran.gwr_p_value >= 0.05 ? 'Bebas Bias Spasial' : `Tereduksi ${f1(moranReductionPct)}%`}
                    </span>
                  </li>
                </ul>
                <p className="hint mt-sm" style={{ fontSize: '12px', marginTop: '10px' }}>
                  {moran.verdict}
                </p>
              </div>
            </div>

            {/* Pillar 2: Spatial CV, Local Collinearity (CN), & Sensitivity RUCC */}
            {(spatial_cv || gwr.local_collinearity || sensitivity_rucc) && (
              <div className="grid-3 mt" style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(260px, 1fr))', gap: '16px', marginTop: '20px' }}>
                {spatial_cv && (
                  <div className="card" style={{ background: '#fcfcfc', border: '1px solid rgba(0,0,0,0.08)' }}>
                    <span className="badge badge-primary">Uji Generalisasi Luar-Sampel</span>
                    <h3 className="h-xs mt-xs" style={{ color: 'var(--indigo)' }}>{spatial_cv.n_folds}-Fold Spatial Block CV</h3>
                    <p className="hint" style={{ marginTop: '4px', fontSize: '12px' }}>
                      Membagi wilayah menjadi blok klaster spasial ({spatial_cv.method}) untuk mencegah kebocoran spasial.
                    </p>
                    <div className="stats-mini mt-sm" style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '8px' }}>
                      <div style={{ background: 'white', padding: '8px', borderRadius: '6px', border: '1px solid rgba(0,0,0,0.06)' }}>
                        <span className="stat-num-sm">{f3(spatial_cv.ols.rmse)}</span>
                        <small>OLS RMSE (R² {f3(spatial_cv.ols.r2_cv)})</small>
                      </div>
                      <div style={{ background: '#f1f8f2', padding: '8px', borderRadius: '6px', border: '1px solid #c8e6c9' }}>
                        <span className="stat-num-sm" style={{ color: '#1b5e20' }}>{f3(spatial_cv.gwr.rmse)}</span>
                        <small>GWR RMSE (R² {f3(spatial_cv.gwr.r2_cv)})</small>
                      </div>
                    </div>
                    <p className="hint mt-sm" style={{ fontSize: '12px', marginTop: '8px' }}>
                      Reduksi RMSE out-of-sample: <strong>-{f2(spatial_cv.rmse_reduction_pct)}%</strong> (MAE {f3(spatial_cv.ols.mae)} &rarr; {f3(spatial_cv.gwr.mae)}).
                    </p>
                  </div>
                )}

                {gwr.local_collinearity && (
                  <div className="card" style={{ background: '#fcfcfc', border: '1px solid rgba(0,0,0,0.08)' }}>
                    <span className="badge badge-success">Audit SVD Matriks Lokal</span>
                    <h3 className="h-xs mt-xs" style={{ color: 'var(--indigo)' }}>Local Condition Number (CN)</h3>
                    <p className="hint" style={{ marginTop: '4px', fontSize: '12px' }}>
                      Memeriksa stabilitas numerik tiap jendela lokal GWR (ambang aman klasik Belsley: CN &lt; 30).
                    </p>
                    <div className="stats-mini mt-sm" style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '8px' }}>
                      <div style={{ background: 'white', padding: '8px', borderRadius: '6px', border: '1px solid rgba(0,0,0,0.06)' }}>
                        <span className="stat-num-sm">{f2(gwr.local_collinearity.cn_min)}</span>
                        <small>CN Min</small>
                      </div>
                      <div style={{ background: 'white', padding: '8px', borderRadius: '6px', border: '1px solid rgba(0,0,0,0.06)' }}>
                        <span className="stat-num-sm">{f2(gwr.local_collinearity.cn_median)}</span>
                        <small>Median</small>
                      </div>
                      <div style={{ background: '#f1f8f2', padding: '8px', borderRadius: '6px', border: '1px solid #c8e6c9' }}>
                        <span className="stat-num-sm" style={{ color: '#1b5e20' }}>{f2(gwr.local_collinearity.cn_max)}</span>
                        <small>CN Max</small>
                      </div>
                    </div>
                    <p className="hint mt-sm" style={{ fontSize: '12px', marginTop: '8px' }}>
                      Titik berisiko (CN &ge; 30): <strong>{f1(gwr.local_collinearity.pct_over_30)}%</strong> ({gwr.local_collinearity.is_safe ? 'Aman di 100% kabupaten' : 'Perlu atensi lokal'}).
                    </p>
                  </div>
                )}

                {sensitivity_rucc && (
                  <div className="card" style={{ background: '#fcfcfc', border: '1px solid rgba(0,0,0,0.08)' }}>
                    <span className="badge badge-primary">Uji Ketahanan Metodologis</span>
                    <h3 className="h-xs mt-xs" style={{ color: 'var(--indigo)' }}>Sensitivitas RUCC 2023 &amp; Data Hygiene</h3>
                    <p className="hint" style={{ marginTop: '4px', fontSize: '12px' }}>
                      Menguji model dengan mengganti <code>Rurality_Score</code> memakai kode diskrit resmi <code>RUCC_2023</code> (1&ndash;9).
                    </p>
                    <p style={{ fontSize: '12.5px', lineHeight: 1.5, marginTop: '8px', color: '#333' }}>
                      OLS R² {f3(sensitivity_rucc.ols_r2)} &rarr; GWR R² <strong>{f3(sensitivity_rucc.gwr_r2)}</strong> (&Delta;AICc = <strong>{f2(sensitivity_rucc.delta_aicc)}</strong>, CN max {f2(sensitivity_rucc.cn_max)}).
                    </p>
                    {data_hygiene && (
                      <p className="hint mt-sm" style={{ fontSize: '11.5px', marginTop: '6px' }}>
                        Filter <em>data hygiene</em>: {data_hygiene.dropped_micro_outliers.length} kabupaten mikro (&lt;{data_hygiene.min_adult_pop_threshold} jiwa 25+) &amp; {data_hygiene.connecticut_planning_regions_dropped} Planning Regions CT dikeluarkan &rarr; <strong>{data_hygiene.final_clean_rows.toLocaleString()}</strong> kabupaten bersih.
                      </p>
                    )}
                  </div>
                )}
              </div>
            )}
          </div>
        </div>
      </section>

      {/* Parameter OLS vs GWR */}
      <section className="section" id="parameter-model">
        <div className="container">
          <h2 className="h-md">Parameter & Koefisien Model</h2>
          <p className="lead narrow" style={{ marginLeft: 0, marginRight: 'auto', textAlign: 'left' }}>Model Biasa memiliki satu nilai koefisien konstan untuk seluruh wilayah. Model GWR memiliki sebaran koefisien lokal yang menyesuaikan tiap kabupaten.</p>

          <div className="grid-2 mt" style={{ gap: '20px' }}>
            {/* Tabel Koefisien OLS Global */}
            <div className="card scroll-x">
              <h3 className="h-xs" style={{ color: 'var(--indigo)' }}>Koefisien Model Global (OLS)</h3>
              <table className="tbl tbl-compact mt-sm" style={{ width: '100%', fontSize: '12.5px' }}>
                <thead>
                  <tr>
                    <th>Variabel</th>
                    <th>Koefisien (β)</th>
                    <th>Std Error</th>
                    <th>t-stat</th>
                    <th>p-value</th>
                  </tr>
                </thead>
                <tbody>
                  {ols.coefficients.map((c) => (
                    <tr key={c.variable}>
                      <td><strong>{c.variable}</strong></td>
                      <td>{f4(c.coef)}</td>
                      <td>{f4(c.std_err)}</td>
                      <td>{f3(c.t_stat)}</td>
                      <td>
                        {f4(c.p_value)}{' '}
                        {c.p_value < 0.05 && <span className="badge badge-success" style={{ fontSize: '10px', padding: '2px 6px' }}>Sig</span>}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
              <p className="hint mt-sm" style={{ fontSize: '11.5px', lineHeight: 1.5, marginTop: '10px' }}>
                Uji Normalitas Residual OLS (Jarque-Bera p = {f4(ols.jarque_bera_p ?? 0)}): sebaran error miring ke kanan karena kota dengan tingkat sarjana sangat tinggi (mis. Falls Church 78.9%), menandakan ketidakcukupan asumsi global OLS.
              </p>
            </div>

            {/* Tabel Sebaran Koefisien GWR Lokal */}
            <div className="card scroll-x">
              <h3 className="h-xs" style={{ color: 'var(--indigo)' }}>Sebaran Koefisien Model Lokal (GWR: 5-Number Summary)</h3>
              <table className="tbl tbl-compact mt-sm" style={{ width: '100%', fontSize: '12.5px' }}>
                <thead>
                  <tr>
                    <th>Variabel</th>
                    <th>Min</th>
                    <th>Q1</th>
                    <th>Median</th>
                    <th>Q3</th>
                    <th>Max</th>
                    <th>Std</th>
                  </tr>
                </thead>
                <tbody>
                  {gwr.coefficients_summary.map((cs) => (
                    <tr key={cs.variable}>
                      <td><strong>{cs.variable}</strong></td>
                      <td>{f3(cs.min)}</td>
                      <td>{f3(cs.q1)}</td>
                      <td><strong>{f3(cs.median)}</strong></td>
                      <td>{f3(cs.q3)}</td>
                      <td>{f3(cs.max)}</td>
                      <td>{f4(cs.std)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
              <p className="hint mt-sm" style={{ fontSize: '11.5px', lineHeight: 1.5, marginTop: '10px' }}>
                <strong>Mengapa koefisien Min/Max lokal bisa berbalik positif?</strong> GWR melatih regresi lokal tanpa batasan tanda pada jendela 127 tetangga. Pada kantong wilayah homogen atau kota kampus (banyak mahasiswa berpenghasilan rendah bergelar/kuliah), slope kemiskinan lokal bisa mendekati nol atau positif, dan Local R² min mencapai {f3(gwr.local_r2_stats?.min ?? 0)} (median {f3(gwr.local_r2_stats?.median ?? 0.441)}).
              </p>
            </div>
          </div>

          {/* Catatan Pembelaan Akademis untuk Uji Sidang */}
          <div className="card mt" style={{ marginTop: '20px', background: '#fbf9f6', borderLeft: '5px solid var(--gold)' }}>
            <span className="badge badge-secondary">Transparansi Akademis &amp; Jawaban Kritis</span>
            <h3 className="h-sm mt-xs" style={{ color: 'var(--indigo)' }}>3 Pertanyaan Metodologis yang Wajar Diajukan Penguji</h3>
            <div className="grid-3 mt-sm" style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(260px, 1fr))', gap: '14px' }}>
              <div style={{ background: 'white', padding: '12px 14px', borderRadius: '6px', border: '1px solid rgba(0,0,0,0.06)', fontSize: '12.5px', lineHeight: 1.55 }}>
                <strong>1. Mengapa BIC GWR naik +{f1(gwr.bic - ols.bic)} sementara AICc turun {f1(comparison.delta_aicc)}?</strong>
                <p style={{ margin: '6px 0 0', color: '#444' }}>
                  BIC mengalikan jumlah parameter efektif (ENP = {f1(gwr.effective_parameters ?? 248.9)}) dengan ln(N) &approx; 8.04 sehingga menghukum model <em>local smoothing</em> secara berlebihan. Literatur kanonikal GWR (Fotheringham dkk., 2002) menetapkan <strong>AICc</strong> dan <strong>Spatial CV</strong> sebagai selektor resmi model spasial lokal.
                </p>
              </div>
              <div style={{ background: 'white', padding: '12px 14px', borderRadius: '6px', border: '1px solid rgba(0,0,0,0.06)', fontSize: '12.5px', lineHeight: 1.55 }}>
                <strong>2. Mengapa R² GWR in-sample (57.3%) lebih tinggi dari Spatial 5-Fold CV (34.3%)?</strong>
                <p style={{ margin: '6px 0 0', color: '#444' }}>
                  Pada Spatial Block CV, seluruh gugus wilayah contiguous disembunyikan sebagai data uji. GWR terpaksa memakai tetangga dari luar tepi blok uji (kehilangan tetangga inti terdekat). Meski dalam skenario terberat itu, RMSE GWR ({spatial_cv ? f3(spatial_cv.gwr.rmse) : '8.131'}) tetap mengalahkan OLS ({spatial_cv ? f3(spatial_cv.ols.rmse) : '8.435'}).
                </p>
              </div>
              <div style={{ background: 'white', padding: '12px 14px', borderRadius: '6px', border: '1px solid rgba(0,0,0,0.06)', fontSize: '12.5px', lineHeight: 1.55 }}>
                <strong>3. Mengapa Moran&apos;s I GWR (0.0675) masih p = 0.001?</strong>
                <p style={{ margin: '6px 0 0', color: '#444' }}>
                  Kekuatan autokorelasi residual sebenarnya anjlok <strong>{f1(moranReductionPct)}%</strong> (0.3126 &rarr; 0.0675). Namun karena sampel sangat besar (N = {data.meta.n_samples.toLocaleString()}), sisa korelasi kecil 0.068 tetap signifikan secara statistik dan mencerminkan variabel non-ekonomi (lokasi kampus/riset) serta keterbatasan <em>single bandwidth</em> GWR.
                </p>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Batasan & Risiko Metodologis GWR */}
      <section className="section" id="batasan-gwr" style={{ background: '#faf8f5', borderTop: '1px solid rgba(0,0,0,0.06)', borderBottom: '1px solid rgba(0,0,0,0.06)' }}>
        <div className="container">
          <div style={{ maxWidth: '820px', marginInline: 'auto', textAlign: 'center' }}>
            <span className="badge" style={{ background: '#fad2cf', color: '#8a1f11' }}>Kritik Metodologi & Kejujuran Ilmiah</span>
            <h2 className="h-md mt-xs">Batasan & Risiko Model GWR yang Wajib Diketahui</h2>
            <p className="lead" style={{ marginTop: '8px' }}>
              GWR bukan alat tanpa kompromi. Untuk penulisan karya ilmiah atau skripsi, 4 keterbatasan mendasar ini wajib dipaparkan secara objektif:
            </p>
          </div>

          <div className="grid-2 mt" style={{ gap: '20px' }}>
            <div className="card" style={{ background: 'white', borderTop: '4px solid var(--clay)' }}>
              <h3 className="h-xs" style={{ color: 'var(--clay)' }}>1. Multikolinearitas Lokal (Local Collinearity Hazard)</h3>
              <p style={{ fontSize: '13px', lineHeight: 1.6, marginTop: '8px', color: '#333' }}>
                Meskipun uji VIF global menyatakan seluruh variabel aman (VIF &lt; 2), pada radius geografis yang sempit di subset tetangga lokal, dua variabel bebas bisa berkorelasi lebih tinggi. Karena itu CivicScan mengaudit <em>Local Condition Number (CN)</em> via SVD dan memastikan seluruh {data.meta.n_samples.toLocaleString()} titik tetap di bawah ambang bahaya (CN max {gwr.local_collinearity ? f2(gwr.local_collinearity.cn_max) : '28.88'} &lt; 30).
              </p>
            </div>

            <div className="card" style={{ background: 'white', borderTop: '4px solid var(--clay)' }}>
              <h3 className="h-xs" style={{ color: 'var(--clay)' }}>2. Efek Batas Wilayah (Edge &amp; Boundary Effects)</h3>
              <p style={{ fontSize: '13px', lineHeight: 1.6, marginTop: '8px', color: '#333' }}>
                Kabupaten di pesisir pantai atau perbatasan negara bagian terluar hanya dikelilingi tetangga di satu sisi (asimetris). Akibatnya fungsi pembobot kernel tidak simetris 360 derajat, sehingga tingkat ketidakpastian estimasi parameter di daerah tepi cenderung lebih besar dibanding wilayah sentral.
              </p>
            </div>

            <div className="card" style={{ background: 'white', borderTop: '4px solid var(--clay)' }}>
              <h3 className="h-xs" style={{ color: 'var(--clay)' }}>3. Kompleksitas Komputasi Berat (O(n³))</h3>
              <p style={{ fontSize: '13px', lineHeight: 1.6, marginTop: '8px', color: '#333' }}>
                GWR harus melakukan dekomposisi matriks secara terpisah untuk setiap titik observasi n kali pada setiap iterasi optimasi bandwidth Golden Section. Saat data membesar hingga ribuan kabupaten (seperti n = {data.meta.n_samples.toLocaleString()}), formulasi perkalian matriks tervektorisasi (BLAS) dibutuhkan agar tetap cepat dan presisi.
              </p>
            </div>

            <div className="card" style={{ background: 'white', borderTop: '4px solid var(--clay)' }}>
              <h3 className="h-xs" style={{ color: 'var(--clay)' }}>4. Bahaya Ekstrapolasi di Luar Ruang (Spatial Boundary Restriction)</h3>
              <p style={{ fontSize: '13px', lineHeight: 1.6, marginTop: '8px', color: '#333' }}>
                Model GWR yang dilatih pada ruang geografis 48 negara bagian daratan AS + D.C. tidak boleh diekstrapolasi ke wilayah terpisah di luar domain studi (misalnya Alaska, Hawaii, atau negara lain), karena tidak memiliki matriks tetangga spasial terkalibrasi di luar poligon pelatihan.
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* Mengapa Analisis Wajib Dimulai dari OLS? */}
      <section className="section" id="hierarki-ols">
        <div className="container">
          <div className="card" style={{ borderLeft: '5px solid var(--indigo)', background: '#fbf9f6', padding: '24px' }}>
            <span className="badge badge-primary">Hierarki Diagnostik</span>
            <h2 className="h-sm mt-xs" style={{ color: 'var(--indigo)' }}>Mengapa Analisis Wajib Dimulai dari OLS Terlebih Dahulu?</h2>
            <p style={{ fontSize: '14px', lineHeight: 1.6, color: '#333', marginTop: '8px' }}>
              Sering muncul pertanyaan: <em>&ldquo;Jika GWR lebih pintar dan akurat, mengapa kita tidak langsung menjalankan GWR saja sejak awal?&rdquo;</em><br />
              Dalam statistika terapan, melompati OLS adalah pelanggaran metodologis karena 3 hal berikut:
            </p>

            <div className="grid-3 mt-sm" style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(260px, 1fr))', gap: '16px' }}>
              <div style={{ background: 'white', padding: '14px', borderRadius: '8px', border: '1px solid rgba(0,0,0,0.08)' }}>
                <strong style={{ color: 'var(--indigo)', fontSize: '13px' }}>1. Prinsip Parsimoni (Occam&apos;s Razor)</strong>
                <p style={{ fontSize: '13px', lineHeight: 1.5, marginTop: '6px', color: '#555' }}>
                  Ilmuwan wajib memilih model yang paling sederhana selama model tersebut cukup menjelaskan fakta. Jika residual OLS terbukti acak (tidak ada autokorelasi spasial), maka OLS-lah model terbaik dan GWR dianggap membuang derajat bebas secara mubazir (*over-parameterization*).
                </p>
              </div>

              <div style={{ background: 'white', padding: '14px', borderRadius: '8px', border: '1px solid rgba(0,0,0,0.08)' }}>
                <strong style={{ color: 'var(--indigo)', fontSize: '13px' }}>2. Uji Moran&apos;s I Sebagai Pintu Masuk</strong>
                <p style={{ fontSize: '13px', lineHeight: 1.5, marginTop: '6px', color: '#555' }}>
                  GWR baru boleh secara sah digunakan jika dan hanya jika residual OLS terbukti gagal uji Moran&apos;s I (p &lt; 0.05). Kegagalan OLS inilah yang menjadi justifikasi ilmiah perlunya pemodelan lokal.
                </p>
              </div>

              <div style={{ background: 'white', padding: '14px', borderRadius: '8px', border: '1px solid rgba(0,0,0,0.08)' }}>
                <strong style={{ color: 'var(--indigo)', fontSize: '13px' }}>3. Prasyarat Uji ANOVA F-Test</strong>
                <p style={{ fontSize: '13px', lineHeight: 1.5, marginTop: '6px', color: '#555' }}>
                  Uji signifikansi non-stasioneritas spasial membandingkan selisih variansi kuadrat galat (RSS OLS - RSS GWR). Tanpa model OLS yang berjalan penuh, F-statistic ANOVA tidak dapat dihitung.
                </p>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Ekspor Tabel LaTeX */}
      <section className="section" id="ekspor-laporan">
        <div className="container">
          <div className="card">
            <div className="split-header" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '14px' }}>
              <div>
                <h2 className="h-sm">Ekspor Tabel untuk Makalah / Laporan Skripsi</h2>
                <p className="hint">Salin kode tabel LaTeX di bawah ini untuk langsung ditempelkan pada dokumen tugas akhir atau publikasi jurnal Anda.</p>
              </div>
              <div className="btn-row" style={{ display: 'flex', gap: '10px' }}>
                <button
                  type="button"
                  className="btn btn-outline"
                  onClick={handleCopyLatex}
                  style={{ display: 'inline-flex', alignItems: 'center', gap: '6px' }}
                >
                  {copied ? <Check size={16} color="#2e7d32" /> : <Copy size={16} />}
                  <span>{copied ? 'Berhasil Disalin!' : 'Salin Kode LaTeX'}</span>
                </button>
                <a
                  className="btn btn-fill"
                  href="/api/download-latex"
                  download="ols_vs_gwr_table.tex"
                  style={{ display: 'inline-flex', alignItems: 'center', gap: '6px' }}
                >
                  <Download size={16} />
                  <span>Unduh File .tex</span>
                </a>
              </div>
            </div>

            <div className="code-box mt-sm" style={{ background: '#1e1e1e', padding: '16px', borderRadius: '8px', overflowX: 'auto', marginTop: '14px' }}>
              <pre style={{ margin: 0, color: '#f8f8f2', fontFamily: 'monospace', fontSize: '12px', lineHeight: 1.5 }}>
                {latexCode}
              </pre>
            </div>
          </div>
        </div>
      </section>

      {/* 22 Paper Ilmiah Acuan (Literature Benchmarking) */}
      <section className="section" id="paper-acuan">
        <div className="container">
          <div className="split-header" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-end', flexWrap: 'wrap', gap: '16px', marginBottom: '16px' }}>
            <div>
              <span className="badge badge-primary">Tinjauan Pustaka Kanonikal</span>
              <h2 className="h-md mt-xs">22 Paper Ilmiah Acuan (Literature Benchmarks)</h2>
              <p className="lead narrow" style={{ marginLeft: 0, marginRight: 'auto', textAlign: 'left' }}>
                Daftar publikasi peer-reviewed bereputasi internasional yang menjadi dasar metodologi komparasi OLS vs GWR, seleksi bandwidth, dan pengujian autokorelasi spasial.
              </p>
            </div>

            <div className="search-box" style={{ minWidth: '320px', position: 'relative' }}>
              <Search size={16} style={{ position: 'absolute', left: '12px', top: '50%', transform: 'translateY(-50%)', color: '#888' }} />
              <input
                type="text"
                className="input-field"
                placeholder="Cari judul paper, penulis, atau topik..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                style={{ paddingLeft: '36px', fontSize: '13px', width: '100%' }}
              />
            </div>
          </div>

          {/* 3 Paper Fondasi Utama yang Paling Digunakan */}
          <div style={{ marginBottom: '24px' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '12px' }}>
              <Star size={16} color="#d97706" />
              <h3 style={{ fontSize: '14px', fontWeight: 700, margin: 0, textTransform: 'uppercase', letterSpacing: '0.04em', color: 'var(--indigo)' }}>
                3 Paper Acuan Fondasi Paling Utama dalam CivicScan
              </h3>
            </div>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: '14px' }}>
              {/* Paper 2: Kanonikal Metodologi & Dataset */}
              <div
                style={{
                  background: 'white',
                  borderRadius: '8px',
                  padding: '16px',
                  border: '1px solid rgba(26, 86, 219, 0.25)',
                  boxShadow: '0 2px 6px rgba(0,0,0,0.03)',
                  display: 'flex',
                  flexDirection: 'column',
                  justifyContent: 'space-between',
                }}
              >
                <div>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
                    <span className="badge badge-primary" style={{ fontSize: '10px' }}>Pilar 1 &bull; Standar Metodologi GWR</span>
                    <span style={{ fontSize: '11px', fontWeight: 700, color: 'var(--indigo)' }}>#2 (Buku Kanonikal)</span>
                  </div>
                  <h4 style={{ fontSize: '13.5px', fontWeight: 700, color: '#1a202c', margin: '0 0 4px', lineHeight: 1.4 }}>
                    Geographically Weighted Regression: The Analysis of Spatially Varying Relationships
                  </h4>
                  <p style={{ fontSize: '11.5px', color: '#666', margin: '0 0 10px' }}>
                    Fotheringham, A. S., Brunsdon, C., &amp; Charlton, M. (2002) &bull; <em>John Wiley &amp; Sons</em>
                  </p>
                  <p style={{ fontSize: '12px', lineHeight: 1.5, color: '#4a5568', margin: 0 }}>
                    <strong>Peran Utama:</strong> Referensi standar GWR &amp; inspirasi benchmark pendidikan (Bab 5 kasus Georgia yang kini diperluas ke 3.097 kabupaten AS). Menetapkan Adaptive Bi-square Kernel dan optimasi bandwidth Golden Section berbasis AICc.
                  </p>
                </div>
              </div>

              {/* Paper 1: Penemu Teori GWR */}
              <div
                style={{
                  background: 'white',
                  borderRadius: '8px',
                  padding: '16px',
                  border: '1px solid rgba(180, 83, 9, 0.25)',
                  boxShadow: '0 2px 6px rgba(0,0,0,0.03)',
                  display: 'flex',
                  flexDirection: 'column',
                  justifyContent: 'space-between',
                }}
              >
                <div>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
                    <span className="badge badge-secondary" style={{ fontSize: '10px' }}>Pilar 2 &bull; Penemu Teori Matematika</span>
                    <span style={{ fontSize: '11px', fontWeight: 700, color: '#b45309' }}>#1 (Paper Penemu)</span>
                  </div>
                  <h4 style={{ fontSize: '13.5px', fontWeight: 700, color: '#1a202c', margin: '0 0 4px', lineHeight: 1.4 }}>
                    Geographically Weighted Regression: A Method for Exploring Spatial Nonstationarity
                  </h4>
                  <p style={{ fontSize: '11.5px', color: '#666', margin: '0 0 10px' }}>
                    Brunsdon, C., Fotheringham, A. S., &amp; Charlton, M. E. (1996) &bull; <em>Geographical Analysis</em>
                  </p>
                  <p style={{ fontSize: '12px', lineHeight: 1.5, color: '#4a5568', margin: 0 }}>
                    <strong>Peran Utama:</strong> Publikasi pertama yang merumuskan konsep matematis GWR lokal vs OLS global, bobot matriks jarak spasial kernel, dan uji F ANOVA non-stasioneritas.
                  </p>
                </div>
              </div>

              {/* Paper 7: Engine Pustaka mgwr */}
              <div
                style={{
                  background: 'white',
                  borderRadius: '8px',
                  padding: '16px',
                  border: '1px solid rgba(46, 125, 50, 0.25)',
                  boxShadow: '0 2px 6px rgba(0,0,0,0.03)',
                  display: 'flex',
                  flexDirection: 'column',
                  justifyContent: 'space-between',
                }}
              >
                <div>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
                    <span className="badge badge-success" style={{ fontSize: '10px' }}>Pilar 3 &bull; Spesifikasi Diagnostik</span>
                    <span style={{ fontSize: '11px', fontWeight: 700, color: '#2e7d32' }}>#7 (Acuan ENP &amp; CN)</span>
                  </div>
                  <h4 style={{ fontSize: '13.5px', fontWeight: 700, color: '#1a202c', margin: '0 0 4px', lineHeight: 1.4 }}>
                    mgwr: A Python implementation of multiscale geographically weighted regression
                  </h4>
                  <p style={{ fontSize: '11.5px', color: '#666', margin: '0 0 10px' }}>
                    Oshan, T. M., Li, Z., Kang, W., Wolf, L. J., &amp; Fotheringham, A. S. (2019) &bull; <em>ISPRS IJGI</em>
                  </p>
                  <p style={{ fontSize: '12px', lineHeight: 1.5, color: '#4a5568', margin: 0 }}>
                    <strong>Peran Utama:</strong> Acuan rumus formal hat-matrix ENP, AICc, dan audit Local Condition Number (SVD) yang diimplementasikan ulang dari nol berbasis NumPy di <code>spatial_gwr_ml/spatial_models.py</code> (tanpa memanggil pustaka hitam-kotak).
                  </p>
                </div>
              </div>
            </div>
          </div>

          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
            <span className="hint" style={{ fontSize: '12px' }}>
              Menampilkan <strong>{filteredPapers.length}</strong> dari {papers.length} paper acuan
            </span>
            {searchQuery && (
              <button
                type="button"
                className="btn-link"
                onClick={() => setSearchQuery('')}
                style={{ fontSize: '12px', color: 'var(--indigo)', background: 'none', border: 'none', cursor: 'pointer' }}
              >
                Reset Pencarian
              </button>
            )}
          </div>

          <div className="card scroll-x" style={{ padding: 0, overflow: 'hidden', border: '1px solid rgba(0,0,0,0.08)' }}>
            <table className="tbl tbl-compact" style={{ width: '100%', fontSize: '12.5px', margin: 0 }}>
              <thead>
                <tr style={{ background: '#f8f6f0' }}>
                  <th style={{ width: '45px', textAlign: 'center' }}>No</th>
                  <th style={{ width: '300px' }}>Judul Paper & Penulis</th>
                  <th style={{ width: '200px' }}>Jurnal & DOI</th>
                  <th>Temuan Kunci / Komparasi OLS vs GWR</th>
                </tr>
              </thead>
              <tbody>
                {filteredPapers.map((p) => {
                  const pNum = Number(p.number);
                  const isTopPaper = pNum === 1 || pNum === 2 || pNum === 7;
                  return (
                    <tr
                      key={p.number}
                      style={{
                        borderBottom: '1px solid rgba(0,0,0,0.05)',
                        background: isTopPaper ? 'rgba(26, 86, 219, 0.025)' : 'inherit',
                      }}
                    >
                      <td style={{ textAlign: 'center', fontWeight: 600, color: isTopPaper ? 'var(--indigo)' : '#888' }}>
                        {p.number}
                      </td>
                      <td>
                        <div style={{ display: 'flex', alignItems: 'center', flexWrap: 'wrap', gap: '6px', marginBottom: '3px' }}>
                          <span style={{ fontWeight: 600, color: 'var(--indigo)' }}>{p.title}</span>
                          {pNum === 2 && (
                            <span className="badge badge-primary" style={{ fontSize: '10px', padding: '1px 6px' }}>
                              Standar Metodologi
                            </span>
                          )}
                          {pNum === 1 && (
                            <span className="badge badge-secondary" style={{ fontSize: '10px', padding: '1px 6px' }}>
                              Penemu Teori GWR
                            </span>
                          )}
                          {pNum === 7 && (
                            <span className="badge badge-success" style={{ fontSize: '10px', padding: '1px 6px' }}>
                              Engine mgwr Python
                            </span>
                          )}
                        </div>
                        <div style={{ fontSize: '11.5px', color: '#666' }}>
                          {p.authors}
                        </div>
                      </td>
                      <td>
                        <div style={{ fontStyle: 'italic', marginBottom: '4px', color: '#444' }}>
                          {p.journal}
                        </div>
                        {p.doi_url ? (
                          <a
                            href={p.doi_url}
                            target="_blank"
                            rel="noopener noreferrer"
                            style={{
                              display: 'inline-flex',
                              alignItems: 'center',
                              gap: '4px',
                              fontSize: '11px',
                              color: '#1a56db',
                              textDecoration: 'none',
                              fontWeight: 600,
                            }}
                          >
                            <span>DOI: {p.doi}</span>
                            <ExternalLink size={12} />
                          </a>
                        ) : (
                          <span style={{ fontSize: '11px', color: '#888' }}>{p.doi}</span>
                        )}
                      </td>
                      <td style={{ lineHeight: 1.5, color: '#2d3748' }}>
                        {p.focus_comparison}
                      </td>
                    </tr>
                  );
                })}
                {filteredPapers.length === 0 && (
                  <tr>
                    <td colSpan={4} style={{ textAlign: 'center', padding: '32px', color: '#888' }}>
                      Tidak ada paper yang cocok dengan kata kunci &ldquo;{searchQuery}&rdquo;.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>
      </section>
    </main>
  );
};
