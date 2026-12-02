# Graph Report - CivicScan  (2026-12-02)

## Corpus Check
- 44 files · ~704,986 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 352 nodes · 586 edges · 16 communities (15 shown, 1 thin omitted)
- Extraction: 98% EXTRACTED · 2% INFERRED · 0% AMBIGUOUS · INFERRED: 14 edges (avg confidence: 0.87)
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
- prepare_clean_dataset
- TestAppAPI
- Kamus Data & Dokumentasi Dataset Pendidikan Tinggi AS (2022–2023)
- spatial_models.py
- PinpointInspector.tsx
- generate_slide_visuals.py

## God Nodes (most connected - your core abstractions)
1. `Daftar Lengkap 22 Paper Acuan` - 23 edges
2. `compilerOptions` - 17 edges
3. `SpatialRegressionEngine` - 15 edges
4. `TestAppAPI` - 15 edges
5. `run_full_experiment()` - 14 edges
6. `f2()` - 12 edges
7. `GWRRegressor` - 12 edges
8. `OLSRegressor` - 11 edges
9. `PinpointInspector()` - 10 edges
10. `SpatialPoint` - 10 edges

## Surprising Connections (you probably didn't know these)
- `SpatialRegressionEngine` --uses--> `GWRRegressor`  [INFERRED]
  pipeline.py → spatial_gwr_ml/spatial_models.py
- `SpatialRegressionEngine` --uses--> `OLSRegressor`  [INFERRED]
  pipeline.py → spatial_gwr_ml/spatial_models.py
- `main()` --calls--> `run_full_experiment()`  [INFERRED]
  pipeline.py → spatial_gwr_ml/run_experiment.py
- `TestSpatialRegressionEngine` --uses--> `SpatialRegressionEngine`  [INFERRED]
  tests/test_spatial_engine.py → pipeline.py
- `main()` --calls--> `compute_aicc()`  [INFERRED]
  report/generate_figures.py → spatial_gwr_ml/spatial_models.py

## Import Cycles
- None detected.

## Communities (16 total, 1 thin omitted)

### Community 0 - "App.tsx"
Cohesion: 0.08
Nodes (31): App(), getInitialPage(), CaraKerjaPage(), DatasetPage(), SortKey, SortOrder, HeroCentered(), HeroCenteredProps (+23 more)

### Community 1 - "SpatialRegressionEngine"
Cohesion: 0.12
Nodes (7): main(), Any, ndarray, CivicScan Pipeline Bridge — Mendelegasikan analisis ke paket from-scratch…, Wrapper kompatibilitas untuk menjalankan engine NumPy murni dari spatial_gwr_ml., SpatialRegressionEngine, TestSpatialRegressionEngine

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

### Community 9 - "prepare_clean_dataset"
Cohesion: 0.19
Nodes (11): Path, prepare_clean_dataset(), project_conus_albers(), DataFrame, ndarray, Path, Pemrosesan data sensus AS (ACS 2022) dan klasifikasi pedesaan USDA (RUCC 2023)., Cari folder data di dalam paket ini dulu, lalu fallback ke parent repo. (+3 more)

### Community 12 - "Kamus Data & Dokumentasi Dataset Pendidikan Tinggi AS (2022–2023)"
Cohesion: 0.40
Nodes (4): 1. Identitas & Asal-Usul Dataset, 2. Struktur Kolom & Kamus Variabel, 3. Validitas Statistik (3.097 Kabupaten, 2022&ndash;2023), Kamus Data & Dokumentasi Dataset Pendidikan Tinggi AS (2022–2023)

### Community 13 - "spatial_models.py"
Cohesion: 0.06
Nodes (47): main(), Generate 300-DPI publication figures for CivicScan LaTeX report., set_pub_style(), export_latex_table(), DataFrame, ndarray, Path, Skrip utama eksperimen komparasi OLS vs GWR (dari nol dengan NumPy & Pandas). (+39 more)

### Community 14 - "PinpointInspector.tsx"
Cohesion: 0.16
Nodes (27): ResultsPage(), formatTermSign(), LAYER_HINTS, LAYER_LABELS, LeafletMap(), LeafletMapProps, US_LANDMARKS, MapStudioProps (+19 more)

### Community 15 - "generate_slide_visuals.py"
Cohesion: 0.43
Nodes (7): main(), make_cv_visual(), make_kernel_visual(), make_local_effects_visual(), make_map_visual(), make_negative_fix_visual(), Generate ultra-clean, presentation-ready visualizations for CivicScan.

## Knowledge Gaps
- **81 isolated node(s):** `name`, `private`, `version`, `type`, `dev` (+76 more)
  These have ≤1 connection - possible missing edges or undocumented components.
- **1 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `SpatialRegressionEngine` connect `SpatialRegressionEngine` to `prepare_clean_dataset`, `spatial_models.py`?**
  _High betweenness centrality (0.029) - this node is a cross-community bridge._
- **Why does `TestAppAPI` connect `TestAppAPI` to `SpatialRegressionEngine`?**
  _High betweenness centrality (0.028) - this node is a cross-community bridge._
- **Why does `GWRRegressor` connect `spatial_models.py` to `SpatialRegressionEngine`?**
  _High betweenness centrality (0.016) - this node is a cross-community bridge._
- **Are the 3 inferred relationships involving `SpatialRegressionEngine` (e.g. with `GWRRegressor` and `OLSRegressor`) actually correct?**
  _`SpatialRegressionEngine` has 3 INFERRED edges - model-reasoned connections that need verification._
- **What connects `name`, `private`, `version` to the rest of the system?**
  _81 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `App.tsx` be split into smaller, more focused modules?**
  _Cohesion score 0.08181818181818182 - nodes in this community are weakly interconnected._
- **Should `SpatialRegressionEngine` be split into smaller, more focused modules?**
  _Cohesion score 0.1225296442687747 - nodes in this community are weakly interconnected._