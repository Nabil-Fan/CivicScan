import React, { useState } from 'react';
import { SpatialPoint, LayerType } from '../../types/spatial';
import { LeafletMap } from './LeafletMap';
import { PinpointInspector } from './PinpointInspector';

interface MapStudioProps {
  points: SpatialPoint[];
  selectedPoint: SpatialPoint | null;
  onSelectPoint: (p: SpatialPoint) => void;
  olsBetas: Record<string, number>;
  gwrBw?: number;
}

export const MapStudio: React.FC<MapStudioProps> = ({
  points,
  selectedPoint,
  onSelectPoint,
  olsBetas,
  gwrBw = 127,
}) => {
  const [activeLayer, setActiveLayer] = useState<LayerType>('observed');
  const [flyTarget, setFlyTarget] = useState<{ lat: number; lon: number; zoom?: number } | null>(null);

  const handleTour = (countyQuery: string) => {
    const target = points.find((p) => p.name.toLowerCase().includes(countyQuery.toLowerCase()));
    if (target) {
      onSelectPoint(target);
      setFlyTarget({ lat: target.lat, lon: target.lon, zoom: 7 });
    }
  };

  const handleSelectCountyName = (name: string) => {
    const target = points.find((p) => p.name === name);
    if (target) {
      onSelectPoint(target);
      setFlyTarget({ lat: target.lat, lon: target.lon, zoom: 7 });
    }
  };

  return (
    <section id="studio" className="section" style={{ paddingTop: '20px' }}>
      <div className="container">
        {/* BANNER PANDUAN UTAMA */}
        <div className="card mb" style={{ borderLeft: '6px solid var(--gold)', background: '#fffcf4', padding: '22px 24px', boxShadow: 'var(--shadow-card)' }}>
          <div>
            <h3 className="h-xs" style={{ color: 'var(--indigo)', fontSize: '15px', marginBottom: '6px', letterSpacing: '0.05em' }}>
              PANDUAN PEMAHAMAN: APA SEBENARNYA YANG SEDANG DIHITUNG DI PETA INI?
            </h3>
            <p style={{ fontSize: '14px', lineHeight: 1.65, color: '#222', margin: 0 }}>
              <strong>Target yang Dihitung &amp; Ditebak:</strong> Persentase warga dewasa (usia 25+) yang <strong>lulus kuliah Sarjana (S1+)</strong> di {points.length ? points.length.toLocaleString() : '3.097'} kabupaten AS (Census ACS 2022).<br />
              <strong>Faktor Penentu (100% Kausal Konsisten):</strong> Model menguji pengaruh <em>kemiskinan keluarga</em>, <em>indeks ruralitas resmi USDA RUCC 2023</em>, dan <em>tingkat pengangguran</em> (dihitung dari nol dengan aljabar NumPy murni).<br />
              <strong>Pertarungan Dua Model:</strong>{' '}
              <strong>Model Global (OLS)</strong> memaksa satu rumus nasional hingga memprediksi angka sarjana negatif mustahil (<code>-5.77%</code> di pelosok South Dakota).
              <strong>Model Lokal (GWR)</strong> beradaptasi per {Math.round(gwrBw)} tetangga terdekat hingga R&sup2; naik dari <strong>33.0% &rarr; 57.3%</strong>, bebas prediksi negatif, dan memangkas galat Spatial 5-Fold CV.
            </p>
          </div>
        </div>

        {/* Studio Header & Layer Pills */}
        <div className="studio-header">
          <div>
            <span className="badge badge-primary">Eksplorasi Spasial {points.length ? points.length.toLocaleString() : '3.097'} Kabupaten</span>
            <h2 className="h-md mt-xs">Peta Capaian Kelulusan Sarjana &amp; Simpangan Model</h2>
            <p className="lead narrow" style={{ marginLeft: 0, marginRight: 'auto', textAlign: 'left' }}>
              Pilih layer warna untuk melihat data sensus ACS 2022 riil, kecocokan lokal GWR (Local R²), atau seberapa jauh prediksi OLS vs GWR melenceng (ŷ &minus; y).
            </p>
          </div>

          <div className="map-controls">
            <span className="label">Layer Pewarnaan Titik:</span>
            <div className="pill-row" role="radiogroup">
              <button
                type="button"
                className={`pill ${activeLayer === 'observed' ? 'active' : ''}`}
                onClick={() => setActiveLayer('observed')}
              >
                Data Riil Sensus (%)
              </button>
              <button
                type="button"
                className={`pill ${activeLayer === 'local_r2' ? 'active' : ''}`}
                onClick={() => setActiveLayer('local_r2')}
              >
                Kecocokan Lokal (R²)
              </button>
              <button
                type="button"
                className={`pill ${activeLayer === 'resid_ols' ? 'active' : ''}`}
                onClick={() => setActiveLayer('resid_ols')}
              >
                Simpangan Global OLS
              </button>
              <button
                type="button"
                className={`pill ${activeLayer === 'resid_gwr' ? 'active' : ''}`}
                onClick={() => setActiveLayer('resid_gwr')}
              >
                Simpangan Lokal GWR
              </button>
            </div>
          </div>
        </div>

        {/* Tur Terpandu 4 Wilayah Kunci */}
        <div className="card mt-sm mb" style={{ background: '#fbf9f6', borderLeft: '4px solid var(--indigo)', padding: '18px 20px' }}>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '8px' }}>
              <div>
                <strong style={{ color: 'var(--indigo)', fontSize: '14px' }}>Tur Terpandu: Jelajahi 4 Wilayah dengan Karakter Ekstrem</strong>
                <p className="hint" style={{ marginTop: '2px' }}>
                  Pilih salah satu kartu wilayah di bawah untuk memusatkan kamera peta dan membedah kalkulasi OLS vs GWR:
                </p>
              </div>
              <span className="badge badge-secondary" style={{ fontSize: '11px' }}>Navigasi Cepat</span>
            </div>

            <div className="btn-row" style={{ marginTop: '6px', display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: '10px' }}>
              <button
                type="button"
                className="btn btn-outline btn-sm"
                onClick={() => handleTour('Hinsdale County, CO')}
                style={{ borderColor: '#2e7d32', color: '#2e7d32', fontWeight: 600, textAlign: 'left', padding: '10px 14px', borderRadius: '8px' }}
              >
                <strong>1. Hinsdale, CO (Pegunungan)</strong><br />
                <small style={{ fontSize: '11px', textTransform: 'none', opacity: 0.85 }}>Riil 44.6% &bull; GWR 43.5% (Selisih -1.1 poin)</small>
              </button>

              <button
                type="button"
                className="btn btn-outline btn-sm"
                onClick={() => handleTour('Mellette County, SD')}
                style={{ borderColor: 'var(--clay)', color: 'var(--clay)', fontWeight: 600, textAlign: 'left', padding: '10px 14px', borderRadius: '8px' }}
              >
                <strong>2. Mellette, SD (Pelosok)</strong><br />
                <small style={{ fontSize: '11px', textTransform: 'none', opacity: 0.85 }}>Riil 11.9% &bull; OLS Prediksi -5.8% (Minus!)</small>
              </button>

              <button
                type="button"
                className="btn btn-outline btn-sm"
                onClick={() => handleTour('Falls Church')}
                style={{ borderColor: 'var(--indigo)', color: 'var(--indigo)', fontWeight: 600, textAlign: 'left', padding: '10px 14px', borderRadius: '8px' }}
              >
                <strong>3. Falls Church, VA (Metro D.C.)</strong><br />
                <small style={{ fontSize: '11px', textTransform: 'none', opacity: 0.85 }}>Riil 78.9% Sarjana &bull; OLS Kerendahan -41.9 poin</small>
              </button>

              <button
                type="button"
                className="btn btn-outline btn-sm"
                onClick={() => handleTour('Los Alamos')}
                style={{ borderColor: '#d97706', color: '#b45309', fontWeight: 600, textAlign: 'left', padding: '10px 14px', borderRadius: '8px' }}
              >
                <strong>4. Los Alamos, NM (Lab Riset)</strong><br />
                <small style={{ fontSize: '11px', textTransform: 'none', opacity: 0.85 }}>Non-Metro 69.7% Sarjana (Galat GWR -46% lebih kecil)</small>
              </button>
            </div>
          </div>
        </div>

        {/* Studio Utama 2-Kolom: Peta Kiri + Inspektor Kanan */}
        <div className="studio">
          <LeafletMap
            points={points}
            activeLayer={activeLayer}
            selectedPoint={selectedPoint}
            onSelectPoint={onSelectPoint}
            flyTarget={flyTarget}
            olsBetas={olsBetas}
          />
          <PinpointInspector
            point={selectedPoint}
            allPoints={points}
            onSelectCountyName={handleSelectCountyName}
            olsBetas={olsBetas}
            gwrBw={gwrBw}
          />
        </div>
      </div>
    </section>
  );
};
