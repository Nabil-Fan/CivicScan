import React from 'react';

export const VariablesSection: React.FC = () => {
  return (
    <section id="konteks-masalah" className="section" style={{ background: '#faf8f5', borderTop: '1px solid rgba(0,0,0,0.06)', borderBottom: '1px solid rgba(0,0,0,0.06)', textAlign: 'center' }}>
      <div className="container">
        <div style={{ maxWidth: '820px', marginInline: 'auto', textAlign: 'center' }}>
          <span className="badge badge-secondary">Konteks Nyata Ketimpangan Pendidikan Tinggi (2022&ndash;2023)</span>
          <h2 className="h-md mt-xs">Apa Sebenarnya yang Sedang Dianalisis di Sini?</h2>
          <p className="lead" style={{ margin: '12px auto 0', maxWidth: '68ch', fontSize: '15px', lineHeight: 1.65, color: '#333' }}>
            Data ini memadukan <strong>U.S. Census Bureau ACS 2022</strong> dan{' '}
            <strong>USDA Rural-Urban Continuum Codes (RUCC) 2023</strong> di <strong>3.097 kabupaten valid AS daratan</strong> (setelah membersihkan 3 outlier populasi mikro &lt; 200 dewasa) untuk menguji pengaruh{' '}
            <strong>kemiskinan, isolasi pedesaan, dan pengangguran</strong> terhadap lulusan <strong>Sarjana (S1+)</strong>.
          </p>
        </div>

        {/* Bento Grid Kamus Variabel */}
        <div className="grid-4 mt" style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(240px, 1fr))', gap: '18px', textAlign: 'left' }}>
          <div className="card" style={{ borderTop: '4px solid var(--gold)', background: 'var(--white)' }}>
            <div className="label-sm" style={{ color: 'var(--gold)', fontWeight: 700 }}>VARIABEL TARGET (Y)</div>
            <h3 className="h-xs mt-xs">Persentase Lulusan Sarjana (S1+)</h3>
            <p className="hint" style={{ fontFamily: 'monospace', fontSize: '11px', marginTop: '2px' }}>Kolom: Pct_Bachelor_Degree</p>
            <p style={{ fontSize: '13px', lineHeight: 1.5, marginTop: '8px' }}>
              Persentase penduduk dewasa usia 25+ yang menamatkan gelar sarjana ke atas (ACS Tabel <code>B15003</code>). Kisarannya sangat lebar: dari <strong>5.2%</strong> di pelosok hingga <strong>78.9%</strong> di metro D.C.
            </p>
          </div>

          <div className="card" style={{ borderTop: '4px solid var(--indigo)', background: 'var(--white)' }}>
            <div className="label-sm" style={{ color: 'var(--indigo)', fontWeight: 700 }}>FAKTOR PENYEBAB 1 (X₁)</div>
            <h3 className="h-xs mt-xs">Tingkat Kemiskinan Resmi</h3>
            <p className="hint" style={{ fontFamily: 'monospace', fontSize: '11px', marginTop: '2px' }}>Kolom: Pct_Poverty</p>
            <p style={{ fontSize: '13px', lineHeight: 1.5, marginTop: '8px' }}>
              Persentase penduduk di bawah garis kemiskinan federal (ACS Tabel <code>C17002</code>). Menguji tekanan biaya langsung terhadap peluang warga menyelesaikan pendidikan tinggi.
            </p>
          </div>

          <div className="card" style={{ borderTop: '4px solid var(--clay)', background: 'var(--white)' }}>
            <div className="label-sm" style={{ color: 'var(--clay)', fontWeight: 700 }}>FAKTOR PENYEBAB 2 (X₂)</div>
            <h3 className="h-xs mt-xs">Skor Ruralitas Resmi (RUCC 2023)</h3>
            <p className="hint" style={{ fontFamily: 'monospace', fontSize: '11px', marginTop: '2px' }}>Kolom: Rurality_Score (uji: RUCC_2023)</p>
            <p style={{ fontSize: '13px', lineHeight: 1.5, marginTop: '8px' }}>
              Indeks ruralitas (0&ndash;100) berdasar kode resmi <strong>USDA RUCC 2023</strong>, kepadatan, dan jarak ke metro. Juga diuji sensitivitasnya langsung terhadap <code>RUCC_2023</code> (1&ndash;9).
            </p>
          </div>

          <div className="card" style={{ borderTop: '4px solid var(--teal)', background: 'var(--white)' }}>
            <div className="label-sm" style={{ color: 'var(--teal)', fontWeight: 700 }}>FAKTOR PENYEBAB 3 (X₃)</div>
            <h3 className="h-xs mt-xs">Tingkat Pengangguran Daerah</h3>
            <p className="hint" style={{ fontFamily: 'monospace', fontSize: '11px', marginTop: '2px' }}>Kolom: Unemployment_Rate</p>
            <p style={{ fontSize: '13px', lineHeight: 1.5, marginTop: '8px' }}>
              Persentase angkatan kerja menganggur (ACS Tabel <code>B23025</code>). Dipilih menggantikan Gini agar arah hubungan global kausalnya bersih &amp; bebas <em>reverse causality</em> (koefisien OLS global konsisten negatif).
            </p>
          </div>
        </div>

        {/* Pertanyaan Riset Utama */}
        <div className="notice mt" style={{ background: '#fffdf9', borderLeft: '5px solid var(--gold)', padding: '18px 24px', borderRadius: '8px', textAlign: 'left' }}>
          <strong style={{ color: 'var(--indigo)', fontSize: '15px' }}>Pertanyaan Inti yang Dijawab:</strong>
          <p style={{ fontSize: '14px', marginTop: '6px', lineHeight: 1.6, color: '#333' }}>
            <em>&quot;Apakah kemiskinan, tingkat ruralitas, dan pengangguran memengaruhi kelulusan sarjana secara seragam di seluruh 3.097 kabupaten AS?&quot;</em><br />
            <strong>Model Global (OLS) menjawab:</strong> Ya, satu rumus kaku untuk semua &mdash; hasilnya R&sup2; = <strong>0.330</strong>, menghasilkan prediksi negatif mustahil di 6 kabupaten termiskin (hingga <code>-7.50%</code>), dan menyisakan autokorelasi spasial kuat (Moran&apos;s I = 0.313).<br />
            <strong>Model Lokal (GWR) membuktikan:</strong> Hubungan ini bervariasi menurut geografi! GWR menaikkan R&sup2; ke <strong>0.573</strong> (<em>&Delta;AICc = -858.65</em>), meniadakan 100% prediksi negatif mustahil, lolos <em>Local Condition Number &lt; 30</em>, serta memangkas RMSE pada <em>Spatial 5-Fold CV</em>.
          </p>
        </div>
      </div>
    </section>
  );
};
