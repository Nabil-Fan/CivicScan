# Graph Report - CivicScan  (2026-12-02)

## Corpus Check
- 42 files · ~647,533 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 394 nodes · 680 edges · 17 communities (16 shown, 1 thin omitted)
- Extraction: 98% EXTRACTED · 2% INFERRED · 0% AMBIGUOUS · INFERRED: 12 edges (avg confidence: 0.88)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `c5ca2d89`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- App.tsx
- SpatialRegressionEngine
- SlideCanvas
- app.py
- CivicScan — Spatial Regression Engine (Model Biasa vs. Model GWR)
- compilerOptions
- Daftar Lengkap 22 Paper Acuan
- devDependencies
- initStudio
- civicscan_ml.py
- TestAppAPI
- Kamus Data & Dokumentasi Dataset Pendidikan Tinggi AS (2022–2023)
- spatial_models.py
- PinpointInspector.tsx
- generate_slide_visuals.py
- generate_figures.py

## God Nodes (most connected - your core abstractions)
1. `Daftar Lengkap 22 Paper Acuan` - 23 edges
2. `compilerOptions` - 17 edges
3. `SpatialRegressionEngine` - 15 edges
4. `TestAppAPI` - 15 edges
5. `run_full_experiment()` - 13 edges
6. `f2()` - 12 edges
7. `run_full_experiment()` - 12 edges
8. `GWRRegressor` - 11 edges
9. `GWRRegressor` - 11 edges
10. `prepare_clean_dataset()` - 10 edges

## Surprising Connections (you probably didn't know these)
- `main()` --calls--> `run_full_experiment()`  [INFERRED]
  pipeline.py → civicscan_ml.py
- `SpatialRegressionEngine` --uses--> `GWRRegressor`  [INFERRED]
  pipeline.py → spatial_gwr_ml/spatial_models.py
- `SpatialRegressionEngine` --uses--> `OLSRegressor`  [INFERRED]
  pipeline.py → spatial_gwr_ml/spatial_models.py
- `TestSpatialRegressionEngine` --uses--> `SpatialRegressionEngine`  [INFERRED]
  tests/test_spatial_engine.py → pipeline.py
- `DatasetPage()` --calls--> `f1()`  [EXTRACTED]
  frontend/src/components/dataset/DatasetPage.tsx → frontend/src/utils/formatters.ts

## Import Cycles
- None detected.

## Communities (17 total, 1 thin omitted)

### Community 0 - "App.tsx"
Cohesion: 0.08
Nodes (30): App(), getInitialPage(), CaraKerjaPage(), DatasetPage(), SortKey, SortOrder, HeroCentered(), HeroCenteredProps (+22 more)

### Community 1 - "SpatialRegressionEngine"
Cohesion: 0.11
Nodes (8): main(), Any, ndarray, Path, CivicScan Pipeline Bridge — Mendelegasikan analisis ke paket from-scratch…, Wrapper kompatibilitas untuk menjalankan engine NumPy murni dari spatial_gwr_ml., SpatialRegressionEngine, TestSpatialRegressionEngine

### Community 2 - "SlideCanvas"
Cohesion: 0.18
Nodes (9): FreeTypeFont, Image, PP_ALIGN, Path, Generate a clean, modern, no-boxes PowerPoint presentation for CivicScan., Writes simultaneously to python-pptx Slide and a 1:1 PIL preview image., rgb_tuple(), SlideCanvas (+1 more)

### Community 3 - "app.py"
Cohesion: 0.15
Nodes (24): api_dataset(), api_papers(), api_results(), api_spatial_points(), api_status(), cara_kerja(), dataset(), download_dataset() (+16 more)

### Community 4 - "CivicScan — Spatial Regression Engine (Model Biasa vs. Model GWR)"
Cohesion: 0.33
Nodes (5): 1. Ringkasan Eksekutif, 2. Struktur Direktori Proyek, 3. Instalasi & Menjalankan Pipeline, CivicScan — Spatial Regression Engine (Model Biasa vs. Model GWR), Metrik Komparasi Utama (3.097 Kabupaten, 2022&ndash;2023):

### Community 5 - "compilerOptions"
Cohesion: 0.09
Nodes (22): compilerOptions, allowImportingTsExtensions, isolatedModules, jsx, lib, module, moduleDetection, moduleResolution (+14 more)

### Community 6 - "Daftar Lengkap 22 Paper Acuan"
Cohesion: 0.07
Nodes (26): 10. Gao & Wang (2021), 11. Zhao, Chow, Li, Ubaka, & Gan (2005), 12. Bocquier & Costa (2015), 13. Wang, Chen, & Kang (2019), 14. Mennis (2006), 15. Su, Xiao, Jiang, & Zhang (2012), 16. Chasco, García, & Vicéns (2007), 17. Gomes (2020) (+18 more)

### Community 7 - "devDependencies"
Cohesion: 0.06
Nodes (34): dependencies, katex, leaflet, lucide-react, react, react-dom, devDependencies, @types/katex (+26 more)

### Community 8 - "initStudio"
Cohesion: 0.23
Nodes (15): generatePinpointDiagnosis(), getColor(), initResults(), f1(), generateLatexPreview(), loadPapers(), renderPapersTable(), renderResults() (+7 more)

### Community 9 - "civicscan_ml.py"
Cohesion: 0.11
Nodes (34): _betacf(), compute_aicc(), compute_anova_f_test(), _compute_local_condition_numbers(), _compute_local_r2(), compute_moran_i(), compute_vif(), export_latex_table() (+26 more)

### Community 12 - "Kamus Data & Dokumentasi Dataset Pendidikan Tinggi AS (2022–2023)"
Cohesion: 0.40
Nodes (4): 1. Identitas & Asal-Usul Dataset, 2. Struktur Kolom & Kamus Variabel, 3. Validitas Statistik (3.097 Kabupaten, 2022&ndash;2023), Kamus Data & Dokumentasi Dataset Pendidikan Tinggi AS (2022–2023)

### Community 13 - "spatial_models.py"
Cohesion: 0.06
Nodes (54): prepare_clean_dataset(), project_conus_albers(), DataFrame, ndarray, Path, Pemrosesan data sensus AS (ACS 2022) dan klasifikasi pedesaan USDA (RUCC 2023)., Cari folder data di dalam paket ini dulu, lalu fallback ke parent repo., Konversi koordinat WGS84 ke NAD83 / Conus Albers (EPSG:5070) dalam satuan meter. (+46 more)

### Community 14 - "PinpointInspector.tsx"
Cohesion: 0.16
Nodes (28): ResultsPage(), formatTermSign(), LAYER_HINTS, LAYER_LABELS, LeafletMap(), LeafletMapProps, US_LANDMARKS, MapStudio() (+20 more)

### Community 15 - "generate_slide_visuals.py"
Cohesion: 0.43
Nodes (7): main(), make_cv_visual(), make_kernel_visual(), make_local_effects_visual(), make_map_visual(), make_negative_fix_visual(), Generate ultra-clean, presentation-ready visualizations for CivicScan.

### Community 16 - "generate_figures.py"
Cohesion: 0.67
Nodes (3): main(), Generate 300-DPI publication figures for CivicScan LaTeX report., set_pub_style()

## Knowledge Gaps
- **81 isolated node(s):** `name`, `private`, `version`, `type`, `dev` (+76 more)
  These have ≤1 connection - possible missing edges or undocumented components.
- **1 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `SpatialRegressionEngine` connect `SpatialRegressionEngine` to `spatial_models.py`?**
  _High betweenness centrality (0.062) - this node is a cross-community bridge._
- **Why does `run_full_experiment()` connect `civicscan_ml.py` to `SpatialRegressionEngine`?**
  _High betweenness centrality (0.033) - this node is a cross-community bridge._
- **Why does `main()` connect `SpatialRegressionEngine` to `civicscan_ml.py`?**
  _High betweenness centrality (0.031) - this node is a cross-community bridge._
- **Are the 3 inferred relationships involving `SpatialRegressionEngine` (e.g. with `GWRRegressor` and `OLSRegressor`) actually correct?**
  _`SpatialRegressionEngine` has 3 INFERRED edges - model-reasoned connections that need verification._
- **What connects `name`, `private`, `version` to the rest of the system?**
  _81 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `App.tsx` be split into smaller, more focused modules?**
  _Cohesion score 0.08456659619450317 - nodes in this community are weakly interconnected._
- **Should `SpatialRegressionEngine` be split into smaller, more focused modules?**
  _Cohesion score 0.11 - nodes in this community are weakly interconnected._