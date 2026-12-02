# Kamus Data & Dokumentasi Dataset Pendidikan Tinggi AS (2022–2023)

## 1. Identitas & Asal-Usul Dataset
- **Nama Dataset**: US County Higher Education Spatial Benchmark (Census ACS 2022 & USDA RUCC 2023, 3.097 Kabupaten Valid)
- **Berkas Mentah Asli (Tanpa Pemrosesan)** — tersedia utuh di `data/raw/`:
  1. [`data/raw/acs2022_education_by_county_raw.csv`](raw/acs2022_education_by_county_raw.csv) — **U.S. Census Bureau ACS 5-Year 2022 Tabel `B15003`** (persentase lulusan Sarjana S1 ke atas & SMA usia 25+).
  2. [`data/raw/acs2022_poverty_by_county_raw.csv`](raw/acs2022_poverty_by_county_raw.csv) — **U.S. Census Bureau ACS 5-Year 2022 Tabel `C17002`** (persentase kemiskinan di bawah garis federal).
  3. [`data/raw/acs2022_inequality_master_raw.csv`](raw/acs2022_inequality_master_raw.csv) — Kompilasi indikator **ACS 2022 Tabel `B23025` (Tingkat Pengangguran)**, `B19083` (Gini), dan mobilitas kendaraan.
  4. [`data/raw/usda_rucc_2023_raw.csv`](raw/usda_rucc_2023_raw.csv) — **USDA Economic Research Service (ERS) Rural-Urban Continuum Codes 2023** (kode resmi 1&ndash;9).
  5. [`data/raw/county_rurality_2023_raw.csv`](raw/county_rurality_2023_raw.csv) — Paket `cwimpy/rurality` (menggabungkan **USDA RUCC 2023**, status OMB Metropolitan/Nonmetro, jarak ke kota metropolitan, dan **Skor Ruralitas Komposit 0&ndash;100**).
  6. [`data/raw/2023_Gaz_counties_national.txt`](raw/2023_Gaz_counties_national.txt) — **U.S. Census Bureau 2023 National Counties Gazetteer** (titik centroid resmi WGS84 & luas daratan).
- **Berkas Olahan Terstandarisasi & Reproducibility ETL**:
  - [`data/us_counties_education_2023.csv`](us_counties_education_2023.csv) — dihasilkan secara deterministik melalui [`spatial_gwr_ml/preprocess_data.py`](../spatial_gwr_ml/preprocess_data.py).
- **Tautan Sumber Kanonikal**:
  - Census ACS 2022 (`us-inequality-dataset`, MIT License): [github.com/data-poems/us-inequality-dataset](https://github.com/data-poems/us-inequality-dataset)
  - USDA RUCC 2023 & Indeks Ruralitas (`cwimpy/rurality`): [github.com/cwimpy/rurality](https://github.com/cwimpy/rurality)
  - U.S. Census Bureau 2023 Gazetteer: [www2.census.gov/geo/docs/maps-data/data/gazetteer/2023_Gazetteer/](https://www2.census.gov/geo/docs/maps-data/data/gazetteer/2023_Gazetteer/)
- **Cakupan Geografis & Data Hygiene**: **3.097 kabupaten (*county / parish / independent city*)** di **48 negara bagian daratan AS + Washington D.C.** (*Contiguous U.S.*). 9 Planning Regions Connecticut gugur saat join transisi FIPS 2022&ndash;2023, dan 3 kabupaten mikro dengan populasi dewasa 25+ &lt; 200 jiwa (Loving 63, Kenedy 87, King 160 di Texas) disaring keluar untuk mencegah noise rasio sampel kecil.

---

## 2. Struktur Kolom & Kamus Variabel

| Nama Kolom | Tipe Data | Satuan | Deskripsi & Makna Lapangan | Peran dalam Model |
| :--- | :---: | :---: | :--- | :--- |
| `FIPS_Code` | String | - | Kode unik identifikasi federal 5-digit. | Identifikasi |
| `County_Name` / `State_Abbr` | String | - | Nama resmi kabupaten & singkatan negara bagian. | Label Wilayah |
| `RUCC_2023` | Integer | 1&ndash;9 | Kode resmi *USDA Rural-Urban Continuum Codes 2023* (1 = Metro &gt;1 juta jiwa; 9 = Pelosok non-metro terpencil). | Klasifikasi Resmi |
| `OMB_Designation` | String | Kategori | Penetapan resmi OMB: *Metropolitan* vs *Nonmetro*. | Segmentasi Resmi |
| `Region_Type` | String | Kategori | Klasifikasi ruralitas komposit 5 kelas (*Metropolitan Urban*, *Sub-Urban*, *Transisi Mixed*, *Pedesaan Rural*, *Pelosok Very Rural*). | Segmentasi Pedesaan |
| `Population_ACS2022` | Integer | Jiwa | Total populasi kabupaten (ACS 2022). | Demografi |
| `Median_Income_USD` | Integer | USD | Pendapatan rumah tangga median tahunan. | Konteks Ekonomi |
| `Pct_Bachelor_Degree` | Float | % | Persentase penduduk usia 25+ yang menamatkan gelar **Sarjana (S1) ke atas** (ACS `B15003`). | **Variabel Target ($Y$)** |
| `Pct_Poverty` | Float | % | Persentase penduduk yang hidup di **bawah garis kemiskinan federal** (ACS `C17002`). | **Prediktor Kemiskinan ($X_1$)** |
| `Rurality_Score` | Float | 0&ndash;100 | **Indeks Ruralitas Komposit 2023** gabungan skor RUCC 2023, kepadatan, &amp; jarak ke metro besar/menengah/kecil. Semakin tinggi = semakin terisolasi di pelosok. | **Prediktor Pedesaan ($X_2$)** |
| `Unemployment_Rate` | Float | % | **Tingkat Pengangguran (ACS `B23025`)** sebagai proksi tekanan pasar kerja tanpa *reverse causality* Gini. | **Prediktor Pasar Kerja ($X_3$)** |
| `Latitude` / `Longitude` | Float | Derajat | Titik centroid WGS84 resmi (Census 2023 Gazetteer). | Peta Web |
| `Albers_X_meters` / `Albers_Y_meters` | Float | Meter | Koordinat proyeksi planar Conus Albers (`EPSG:5070`). | Matriks Jarak GWR |

---

## 3. Validitas Statistik (3.097 Kabupaten, 2022&ndash;2023)
1. **Multikolinearitas Global & Lokal Aman**: VIF global rendah (`Pct_Poverty`: `1.599`, `Rurality_Score`: `1.090`, `Unemployment_Rate`: `1.538`). Kondisi lokal (Local Condition Number SVD) di seluruh 3.097 titik tetap di bawah ambang batas bahaya (`CN_max = 28.88 < 30`, 0% kabupaten bermasalah).
2. **Kelemahan OLS Global ($R^2 = 0.3303$, AICc = 21,840.79)**: Model global memprediksi angka sarjana **negatif mustahil** (`-5.77%` di Mellette County, SD), serta menyisakan bias ruang signifikan (Moran's I = `0.3126`, $p = 0.001$).
3. **Keunggulan GWR ($R^2 = 0.5728$, $\Delta \text{AICc} = -858.65$)**: Dengan *Adaptive Bi-square Kernel* (`bw = 127` tetangga terdekat), GWR meningkatkan $R^2$ sebesar **+73.4%**, menghilangkan prediksi negatif mustahil (Mellette menjadi `12.31%` vs observasi `11.94%`), menurunkan Moran's I residual dari `0.3126` menjadi `0.0675`, dan unggul pada uji generalisasi luar-sampel **5-Fold Spatial Block CV** (RMSE `8.131` vs `8.435`).
4. **Uji Sensitivitas `RUCC_2023` Resmi**: Mengganti `Rurality_Score` dengan kode resmi `RUCC_2023` tetap mempertahankan keunggulan GWR ($\Delta \text{AICc} = -670.62$, $R^2$: `0.3189` &rarr; `0.5387`, `CN_max = 21.69`).
