import React from 'react';

export const ThreeLevelsSection: React.FC = () => {
  return (
    <section id="tiga-tingkat" className="section">
      <div className="container">
        <div style={{ textAlign: 'center', maxWidth: '800px', marginInline: 'auto' }}>
          <span className="badge badge-primary">Tiga Tingkat Pemahaman</span>
          <h2 className="h-md mt-xs">Dari Data Lapangan Menuju Model Lokal Adaptif</h2>
          <p className="lead" style={{ margin: '12px auto 0', maxWidth: '64ch' }}>
            Bandingkan fakta sensus ACS 2022 di lapangan, Model Global (OLS) yang kaku satu rumus nasional, dan Model Lokal (GWR) yang dibangun dari nol dengan NumPy.
          </p>
        </div>

        <div className="grid-3 mt" style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: '24px' }}>
          {/* Tingkat 1: Data Riil */}
          <div className="card" style={{ border: '2px solid rgba(0,0,0,0.08)', position: 'relative' }}>
            <span className="badge badge-secondary" style={{ position: 'absolute', top: '16px', right: '16px' }}>Tahap 1</span>
            <h3 className="h-sm" style={{ color: 'var(--indigo)' }}>Kondisi Nyata Lapangan</h3>
            <p className="script" style={{ fontSize: '14px' }}>Ground Truth Data Sensus ACS 2022</p>
            <p style={{ fontSize: '14px', lineHeight: 1.6, marginTop: '12px' }}>
              Fakta empiris dari 3.097 kabupaten valid menunjukkan jurang lulusan sarjana (S1+) lintas wilayah:
            </p>
            <ul className="warn-list mt-sm" style={{ fontSize: '13px' }}>
              <li><strong>Metro D.C. (Falls Church, VA):</strong> 78.87% penduduk dewasa lulusan sarjana.</li>
              <li><strong>Kota Riset (Los Alamos, NM):</strong> 69.67% sarjana meski berada di daerah non-metro.</li>
              <li><strong>Pegunungan (Hinsdale, CO):</strong> 44.60% sarjana di kawasan ber-ruralitas tinggi.</li>
              <li><strong>Pelosok Pedalaman (Mellette, SD):</strong> 11.94% sarjana (kemiskinan 49.1%).</li>
            </ul>
            <div className="notice mt-sm" style={{ padding: '10px', fontSize: '12px', background: '#f4f6fa' }}>
              &bull; Variasi capaian sarjana terklaster jelas antara koridor metropolitan, wilayah riset/kampus, dan pelosok.
            </div>
          </div>

          {/* Tingkat 2: Model Biasa OLS */}
          <div className="card" style={{ border: '2px solid var(--clay)', position: 'relative', background: '#fffdfb' }}>
            <span className="badge" style={{ position: 'absolute', top: '16px', right: '16px', background: '#fad2cf', color: '#8a1f11' }}>Tahap 2</span>
            <h3 className="h-sm" style={{ color: 'var(--clay)' }}>Model Global (OLS)</h3>
            <p className="script" style={{ fontSize: '14px' }}>Asumsi &quot;Satu Rumus Nasional&quot;</p>
            <p style={{ fontSize: '14px', lineHeight: 1.6, marginTop: '12px' }}>
              Regresi linier standar memaksakan satu persamaan tunggal ke seluruh 3.097 kabupaten AS:
            </p>
            <div style={{ background: '#fff', padding: '8px 12px', borderRadius: '6px', fontFamily: 'monospace', fontSize: '11.5px', border: '1px solid #ebd4cb', margin: '8px 0' }}>
              Y = 41.80 - 0.58(Pov) - 0.16(Rural) - 0.24(Unemp)
            </div>
            <ul className="warn-list mt-sm" style={{ fontSize: '13px' }}>
              <li><strong>Prediksi Minus Mustahil (Mellette, SD):</strong> Riil 11.94%, OLS memprediksi <strong>-5.77%</strong> (terlalu rendah 17.71 poin) akibat kemiringan kemiskinan global terlalu kaku.</li>
              <li><strong>Meleset di Pegunungan (Hinsdale, CO):</strong> Riil 44.60%, OLS memprediksi 22.10% (<strong>selisih -22.50 poin</strong>).</li>
              <li><strong>Meremehkan Kota Riset (Los Alamos, NM):</strong> Riil 69.67%, OLS memprediksi 29.91% (selisih -39.76 poin).</li>
            </ul>
            <div className="notice mt-sm" style={{ padding: '10px', fontSize: '12px', background: '#fef0ee', color: '#8a1f11' }}>
              &bull; Residual OLS memiliki <strong>Moran&apos;s I = 0.3126 (p = 0.001)</strong> &mdash; autokorelasi spasial kuat!
            </div>
          </div>

          {/* Tingkat 3: Model Lokal GWR */}
          <div className="card" style={{ border: '2px solid var(--gold)', position: 'relative', background: '#fcfbf7' }}>
            <span className="badge badge-primary" style={{ position: 'absolute', top: '16px', right: '16px' }}>Tahap 3</span>
            <h3 className="h-sm" style={{ color: 'var(--indigo)' }}>Model Lokal (GWR)</h3>
            <p className="script" style={{ fontSize: '14px' }}>Kalibrasi Bobot Tetangga Adaptif</p>
            <p style={{ fontSize: '14px', lineHeight: 1.6, marginTop: '12px' }}>
              GWR memusatkan regresi terbobot di setiap 127 tetangga terdekat sehingga koefisien β(u, v) menyesuaikan struktur wilayah:
            </p>
            <div style={{ background: '#fff', padding: '8px 12px', borderRadius: '6px', fontFamily: 'monospace', fontSize: '11.5px', border: '1px solid #eedeb5', margin: '8px 0' }}>
              Y(u, v) = β₀(u, v) + β₁(u, v)&middot;Pov + ...
            </div>
            <ul className="warn-list mt-sm" style={{ fontSize: '13px' }}>
              <li><strong>Bebas Prediksi Minus (Mellette, SD):</strong> GWR memprediksi <strong>12.31%</strong> vs riil 11.94% (selisih +0.37 poin, jauh lebih realistis).</li>
              <li><strong>Lebih Akurat di Mayoritas Wilayah:</strong> Unggul di 61.1% kabupaten, R² naik 0.330 &rarr; <strong>0.573</strong>, &amp; RMSE Spatial CV turun ke 8.131.</li>
              <li><strong>Aman Kolinearitas Lokal:</strong> 100% kabupaten lolos <strong>Local CN &lt; 30</strong> (maksimum 28.88).</li>
            </ul>
            <div className="notice mt-sm" style={{ padding: '10px', fontSize: '12px', background: '#edf7ed', color: '#1e4620' }}>
              &bull; <strong>Δ AICc = -858.65 poin</strong> &amp; autokorelasi spasial residual tereduksi 78.4%.
            </div>
          </div>
        </div>
      </div>
    </section>
  );
};
