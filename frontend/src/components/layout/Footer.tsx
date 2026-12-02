import React from 'react';

export const Footer: React.FC = () => {
  return (
    <footer className="footer">
      <svg className="sprig sprig-footer" aria-hidden="true">
        <use href="#sprig" />
      </svg>
      <div className="container footer-in">
        <div>
          <p className="brand brand-light">CivicScan</p>
          <p className="footer-text">
            Studi Komparasi Pengaruh Heterogenitas Spasial: Model Biasa (OLS) vs. Geographically
            Weighted Regression (GWR) pada Disparitas Kelulusan Sarjana (S1+) di 3.097 Kabupaten AS.
          </p>
        </div>
        <div className="footer-text">
          <p>
            Pustaka Analisis: Pure NumPy &amp; Pandas Spatial Engine (Tanpa Library GWR Hitam-Kotak).
            Sumber Data: U.S. Census ACS 2022 &amp; USDA ERS RUCC 2023.
          </p>
          <p>Modern React 19 + TypeScript SPA Client.</p>
        </div>
      </div>
    </footer>
  );
};
