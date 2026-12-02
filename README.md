# CivicScan — Spatial Regression Engine (Model Biasa vs. Model GWR)

Studi Komparasi Pengaruh Heterogenitas Spasial: **Model Biasa (Global OLS)** versus **Geographically Weighted Regression (GWR)** terhadap **Persentase Lulusan Sarjana (S1+)** di **3.097 Kabupaten Amerika Serikat** (Data **Census ACS 2022 &amp; USDA RUCC 2023**).

---

## 1. Ringkasan Eksekutif

Proyek ini memperluas studi kanonikal disparitas pendidikan tinggi dari 159 kabupaten Georgia (1990) menjadi **3.097 kabupaten valid di 48 negara bagian daratan AS + D.C. (2022&ndash;2023)** (mengeluarkan 3 kabupaten mikro &lt;200 penduduk dewasa 25+ serta 9 Planning Regions transisi FIPS Connecticut). Seluruh algoritma regresi spasial di `spatial_gwr_ml/` ditulis **from scratch menggunakan NumPy &amp; Pandas murni** tanpa library GWR hitam-kotak (`mgwr`/`scikit-learn`/`statsmodels`).

Fokus utamanya menguji bagaimana **kemiskinan (`Pct_Poverty`)**, **isolasi pedesaan resmi (`Rurality_Score`)**, dan **tingkat pengangguran (`Unemployment_Rate`)** memengaruhi capaian kelulusan sarjana (`Pct_Bachelor_Degree`).

### Metrik Komparasi Utama (3.097 Kabupaten, 2022&ndash;2023):
1. **Koefisien Determinasi ($R^2$)**: Peningkatan varians yang dapat dijelaskan dari OLS ke GWR ($0.3303 \rightarrow 0.5728$, kenaikan **$+73.4\%$**).
2. **Corrected Akaike Information Criterion ($\text{AICc}$)**: Penurunan **$\Delta \text{AICc} = -858.65$** ($21,840.79 \rightarrow 20,982.14$).
3. **Uji Moran's I Residual**:
   - Residual OLS: Moran's I = $0.3126$ ($p = 0.001$) &rarr; Autokorelasi spasial kuat.
   - Residual GWR: Moran's I turun drastis **78.4%** ke $0.0675$ ($p = 0.001$).
4. **Uji ANOVA / F-Test**: $F = 6.602$ ($p < 0.0001$), membuktikan signifikansi non-stasioneritas spasial lokal.
5. **5-Fold Spatial Block Cross-Validation**: Out-of-sample RMSE turun dari OLS **$8.435$** ($R^2_{\text{CV}} = 0.293$) menjadi GWR **$8.131$** ($R^2_{\text{CV}} = 0.343$, reduksi galat **$3.60\%$**).
6. **Audit Local Condition Number &amp; Sensitivitas `RUCC_2023`**: Seluruh 3.097 titik memiliki $\text{CN}_{\max} = 28.88 < 30$ (0% kolinearitas berbahaya). Uji sensitivitas mengganti `Rurality_Score` dengan `RUCC_2023` tetap mempertahankan keunggulan GWR ($\Delta\text{AICc} = -670.62$, $\text{CN}_{\max} = 21.69$).

---

## 2. Struktur Direktori Proyek

```
CivicScan/
├── spatial_gwr_ml/           # Paket ML Spasial Standalone (Pure NumPy & Pandas, tanpa mgwr/sklearn)
│   ├── preprocess_data.py    # ETL + proyeksi Albers EPSG:5070 + filter outlier <200 dewasa
│   ├── spatial_models.py     # OLS, GWR (Golden Section AICc, Local CN SVD), Moran's I, Spatial 5-Fold CV
│   ├── run_experiment.py     # Orkestrator eksperimen utama, uji sensitivitas RUCC_2023, ekspor NPZ/JSON/LaTeX
│   └── output/               # Artefak keluaran standalone (models_bundle.npz, summary.json, dll.)
├── pipeline.py               # Wrapper yang mendelegasikan CLI audit/run ke spatial_gwr_ml
├── app.py                    # Server web Flask REST API & SPA static server
├── requirements.txt          # Dependensi Python (numpy, pandas, Flask, pytest)
├── PAPERS_REFERENCE.md       # 22 Paper ilmiah peer-reviewed acuan komparasi OLS vs GWR
├── data/
│   ├── us_counties_education_2023.csv     # Dataset olahan 3.097 kabupaten (2022-2023)
│   ├── DATASET_DICTIONARY.md              # Kamus data, sumber resmi, & ringkasan statistik
│   └── raw/                               # Berkas mentah asli tanpa pemrosesan (ACS 2022 & RUCC 2023)
├── frontend/                 # Klien SPA Modern (React 19 + TypeScript + Vite 6)
│   ├── src/
│   │   ├── components/       # Studio peta Canvas, inspektor pinpoint dinamis, hasil & 22 paper, dataset paginasi
│   │   ├── services/         # REST API client
│   │   ├── types/            # Kontrak tipe ketat (Spatial, Summary, Dataset)
│   │   └── utils/            # Pinpoint intelligence engine & scientific formatters
│   └── dist/                 # Production bundle yang disajikan langsung oleh Flask
├── results/
│   ├── summary.json          # Ringkasan seluruh metrik komparasi, Spatial CV, Local CN, Sensitivitas RUCC
│   ├── spatial_points.json   # Data titik spasial 3.097 kabupaten untuk peta Leaflet
│   ├── models_bundle.npz     # Model OLS & GWR terlatih (NumPy compressed archive)
│   └── comparison_table.tex  # Tabel LaTeX siap pakai untuk skripsi/paper
└── tests/
    ├── test_spatial_engine.py  # Unit test matematis OLS, GWR, Moran's I, ANOVA, Spatial CV, Local CN
    └── test_api.py             # Integration test REST API Flask
```

---

## 3. Instalasi & Menjalankan Pipeline

```bash
pip install -r requirements.txt
python3 spatial_gwr_ml/run_experiment.py   # Bangun dataset bersih, latih OLS vs GWR, Spatial CV, & sensitivitas
python3 pipeline.py audit                  # Opsional: uji multikolinearitas VIF
PORT=5005 python3 app.py                   # Jalankan Web Dashboard di http://127.0.0.1:5005
python3 -m unittest discover tests         # Jalankan seluruh automated tests
```

Untuk pengembangan frontend:
```bash
cd frontend && npm install && npm run build
```
