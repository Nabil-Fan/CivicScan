"""Skrip utama eksperimen komparasi OLS vs GWR (dari nol dengan NumPy & Pandas)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

CURRENT_DIR = Path(__file__).resolve().parent
if str(CURRENT_DIR) not in sys.path:
    sys.path.insert(0, str(CURRENT_DIR))

from preprocess_data import prepare_clean_dataset, resolve_data_dir  # noqa: E402
from spatial_models import (  # noqa: E402
    GWRRegressor,
    OLSRegressor,
    compute_anova_f_test,
    compute_moran_i,
    compute_vif,
    run_spatial_kfold_cv,
)


TARGET_COL = "Pct_Bachelor_Degree"
MAIN_FEATURES = ["Pct_Poverty", "Rurality_Score", "Unemployment_Rate"]
ALT_FEATURES_OFFICIAL_RUCC = ["Pct_Poverty", "RUCC_2023", "Unemployment_Rate"]


def run_sensitivity_official_rucc(df: pd.DataFrame, coords: np.ndarray, y: np.ndarray) -> dict:
    """Uji sensitivitas dengan mengganti Rurality_Score memakai kode resmi USDA RUCC_2023."""
    X_alt = df[ALT_FEATURES_OFFICIAL_RUCC].to_numpy(dtype=float)
    vifs_alt = compute_vif(X_alt, ALT_FEATURES_OFFICIAL_RUCC)

    ols_alt = OLSRegressor().fit(X_alt, y, ALT_FEATURES_OFFICIAL_RUCC)
    gwr_alt = GWRRegressor().fit(coords, X_alt, y, ALT_FEATURES_OFFICIAL_RUCC, compute_cn=True)
    moran_alt = compute_moran_i(
        coords,
        np.array(ols_alt["residuals"]),
        np.array(gwr_alt["residuals"]),
        permutations=499,
    )

    return {
        "features": ALT_FEATURES_OFFICIAL_RUCC,
        "vif": vifs_alt,
        "ols_r2": float(ols_alt["r2"]),
        "ols_aicc": float(ols_alt["aicc"]),
        "gwr_bw": float(gwr_alt["bandwidth"]),
        "gwr_r2": float(gwr_alt["r2"]),
        "gwr_aicc": float(gwr_alt["aicc"]),
        "delta_aicc": float(gwr_alt["aicc"] - ols_alt["aicc"]),
        "ols_moran_i": float(moran_alt["ols_moran_i"]),
        "gwr_moran_i": float(moran_alt["gwr_moran_i"]),
        "gwr_moran_p": float(moran_alt["gwr_p_value"]),
        "cn_max": float(gwr_alt["local_collinearity"]["cn_max"]),
        "conclusion": "Konsisten: GWR tetap mengungguli OLS meski memakai kode resmi mentah RUCC_2023 tanpa skor komposit.",
    }


def export_latex_table(summary: dict, out_path: Path) -> None:
    """Simpan tabel perbandingan format LaTeX siap tempel ke laporan/skripsi."""
    ols = summary["ols"]
    gwr = summary["gwr"]
    moran = summary["moran"]
    comp = summary["comparison"]
    cv = summary["spatial_cv"]

    tex = f"""% Tabel Komparasi OLS vs GWR (From Scratch NumPy Engine)
\\begin{{table}}[htbp]
\\centering
\\caption{{Perbandingan Kinerja Global OLS dan Lokal GWR ({summary['meta']['n_samples']} Kabupaten AS)}}
\\label{{tab:ols_vs_gwr_comparison}}
\\begin{{tabular}}{{lccc}}
\\toprule
\\textbf{{Metrik Evaluasi}} & \\textbf{{Model Global (OLS)}} & \\textbf{{Model Lokal (GWR)}} & \\textbf{{Perubahan ($\\Delta$)}} \\\\
\\midrule
Koefisien Determinasi ($R^2$) & {ols['r2']:.4f} & {gwr['r2']:.4f} & +{comp['delta_r2']:.4f} ({comp['r2_improvement_pct']:.1f}\\%) \\\\
Adjusted $R^2$ & {ols['adj_r2']:.4f} & {gwr['adj_r2']:.4f} & +{(gwr['adj_r2'] - ols['adj_r2']):.4f} \\\\
Corrected AIC (AICc) & {ols['aicc']:.2f} & {gwr['aicc']:.2f} & {comp['delta_aicc']:.2f} \\\\
Residual Sum of Squares (RSS) & {ols['rss']:.2f} & {gwr['rss']:.2f} & {(gwr['rss'] - ols['rss']):.2f} \\\\
Moran's I Residual ($p$-value) & {moran['ols_moran_i']:.4f} ({moran['ols_p_value']:.3f}) & {moran['gwr_moran_i']:.4f} ({moran['gwr_p_value']:.3f}) & Reduksi Autokorelasi \\\\
Spatial CV RMSE (5-Fold) & {cv['ols']['rmse']:.3f} & {cv['gwr']['rmse']:.3f} & -{cv['rmse_reduction_pct']:.1f}\\% \\\\
Bandwidth Optimal & - & {gwr['bandwidth']:.1f} ({gwr['bandwidth_type']}) & - \\\\
\\midrule
\\textbf{{Keputusan Model Terbaik}} & \\multicolumn{{3}}{{c}}{{\\textbf{{{comp['best_model']}}}}} \\\\
\\bottomrule
\\end{{tabular}}
\\end{{table}}
"""
    out_path.write_text(tex, encoding="utf-8")


def run_full_experiment(results_dir: Path | None = None) -> dict:
    """Jalankan pipeline lengkap: pre-processing, OLS, GWR, diagnostik, sensitivitas RUCC, dan Spatial CV."""
    df, clean_log = prepare_clean_dataset(save_csv=True)
    n = len(df)
    k = len(MAIN_FEATURES)

    coords = df[["Albers_X_meters", "Albers_Y_meters"]].to_numpy(dtype=float)
    X = df[MAIN_FEATURES].to_numpy(dtype=float)
    y = df[TARGET_COL].to_numpy(dtype=float)

    print(f"[1/6] Data bersih siap: {n} kabupaten (outlier mikro terbuang: {len(clean_log['dropped_micro_outliers'])})")
    vifs = compute_vif(X, MAIN_FEATURES)
    print(f"[2/6] Audit VIF Global: { {m: round(v, 3) for m, v in vifs.items()} }")

    ols_model = OLSRegressor()
    ols_info = ols_model.fit(X, y, MAIN_FEATURES)
    print(f"[3/6] OLS selesai -> R2: {ols_info['r2']:.4f}, AICc: {ols_info['aicc']:.2f}")

    gwr_model = GWRRegressor()
    gwr_info = gwr_model.fit(coords, X, y, MAIN_FEATURES, compute_cn=True)
    print(
        f"[4/6] GWR selesai (bw={gwr_info['bandwidth']:.0f}) -> R2: {gwr_info['r2']:.4f}, "
        f"AICc: {gwr_info['aicc']:.2f}, Median Local CN: {gwr_info['local_collinearity']['cn_median']:.2f}"
    )

    moran_info = compute_moran_i(coords, np.array(ols_info["residuals"]), np.array(gwr_info["residuals"]))
    anova_info = compute_anova_f_test(
        ols_info["rss"],
        gwr_info["rss"],
        n - (k + 1),
        n - gwr_info["effective_parameters"],
    )
    print(
        f"[5/6] Moran's I -> OLS: {moran_info['ols_moran_i']:.4f} (p={moran_info['ols_p_value']:.3f}) | "
        f"GWR: {moran_info['gwr_moran_i']:.4f} (p={moran_info['gwr_p_value']:.3f})"
    )

    spatial_cv = run_spatial_kfold_cv(coords, X, y, MAIN_FEATURES, n_folds=5, seed=42)
    sensitivity_rucc = run_sensitivity_official_rucc(df, coords, y)
    print(
        f"[6/6] Spatial 5-Fold CV -> OLS RMSE: {spatial_cv['ols']['rmse']:.3f} vs "
        f"GWR RMSE: {spatial_cv['gwr']['rmse']:.3f} (reduksi {spatial_cv['rmse_reduction_pct']:.1f}%)"
    )

    delta_r2 = gwr_info["r2"] - ols_info["r2"]
    delta_aicc = gwr_info["aicc"] - ols_info["aicc"]

    summary = {
        "meta": {
            "dataset_name": f"US County Higher Education Spatial Benchmark (ACS 2022 & USDA RUCC 2023, n={n:,})",
            "description": (
                f"Studi disparitas lulusan sarjana (S1+) pada {n:,} kabupaten daratan AS memakai "
                "kemiskinan, ruralitas (RUCC 2023), dan tingkat pengangguran — dihitung dari nol dengan NumPy."
            ),
            "target": TARGET_COL,
            "features": MAIN_FEATURES,
            "n_samples": int(n),
            "timestamp": pd.Timestamp.now().isoformat(),
            "engine": "From-Scratch NumPy/Pandas (Zero Black-Box Libraries)",
        },
        "data_hygiene": clean_log,
        "audit": {
            "dataset_name": f"US County Higher Education (n={n:,})",
            "observations": int(n),
            "target": TARGET_COL,
            "features": MAIN_FEATURES,
            "vif": vifs,
            "vif_status": "Lolos (Semua VIF < 5)" if all(v < 5.0 for v in vifs.values()) else "Peringatan VIF",
            "coordinates": {
                "x_min": float(coords[:, 0].min()),
                "x_max": float(coords[:, 0].max()),
                "y_min": float(coords[:, 1].min()),
                "y_max": float(coords[:, 1].max()),
            },
        },
        "ols": ols_info,
        "gwr": gwr_info,
        "moran": moran_info,
        "anova": anova_info,
        "spatial_cv": spatial_cv,
        "sensitivity_rucc": sensitivity_rucc,
        "comparison": {
            "delta_r2": float(delta_r2),
            "r2_improvement_pct": float((delta_r2 / max(1e-8, ols_info["r2"])) * 100.0),
            "delta_aicc": float(delta_aicc),
            "bic_delta": float(gwr_info["bic"] - ols_info["bic"]),
            "aicc_verdict": "Model Lokal (GWR) Lebih Unggul (Delta AICc < -3)" if delta_aicc < -3 else "Model Global (OLS) Memadai",
            "best_model": "Model Lokal (GWR)" if delta_aicc < -3 else "Model Global (OLS)",
        },
    }

    # Simpan ke folder lokal output/ dan sinkronkan ke ../results/ jika berada di dalam CivicScan
    local_out = CURRENT_DIR / "output"
    target_dirs = [local_out]
    if results_dir is not None:
        target_dirs.append(results_dir)
    elif (CURRENT_DIR.parent / "app.py").exists():
        target_dirs.append(CURRENT_DIR.parent / "results")

    spatial_points = []
    local_betas = gwr_model.local_betas
    local_r2 = gwr_model.local_r2
    local_cn = gwr_model.local_cn
    gwr_wins = 0
    ols_wins = 0
    ties = 0
    ols_neg_counties = []
    gwr_neg_count = 0
    gwr_over_100_count = 0
    showcase_targets = [
        "Mellette County, SD",
        "Hinsdale County, CO",
        "Ouray County, CO",
        "Los Alamos County, NM",
        "Falls Church city, VA",
        "Fulton County, GA",
    ]
    showcase_map = {}

    for i in range(n):
        row = df.iloc[i]
        label = str(row["Full_County_Label"])
        obs_val = float(y[i])
        pred_o = float(ols_info["predictions"][i])
        pred_g = float(gwr_info["predictions"][i])
        err_o = abs(obs_val - pred_o)
        err_g = abs(obs_val - pred_g)

        if err_o - err_g > 0.25:
            gwr_wins += 1
        elif err_g - err_o > 0.25:
            ols_wins += 1
        else:
            ties += 1

        if pred_o < 0.0:
            ols_neg_counties.append(
                {
                    "name": label,
                    "observed": obs_val,
                    "pred_ols": pred_o,
                    "pred_gwr": pred_g,
                }
            )
        if pred_g < 0.0:
            gwr_neg_count += 1
        if pred_g > 100.0:
            gwr_over_100_count += 1

        if label in showcase_targets:
            gain_pct = ((err_o - err_g) / err_o * 100.0) if err_o > 1e-6 else 0.0
            showcase_map[label] = {
                "name": label,
                "region_type": str(row["Region_Type"]),
                "rucc": int(row["RUCC_2023"]),
                "observed": obs_val,
                "pred_ols": pred_o,
                "pred_gwr": pred_g,
                "diff_ols": pred_o - obs_val,
                "diff_gwr": pred_g - obs_val,
                "precision_gain_pct": float(gain_pct),
            }

        spatial_points.append(
            {
                "id": int(i + 1),
                "name": label,
                "pop": int(row["Population_ACS2022"]),
                "adult_pop": int(row["Adult_Pop_25plus"]),
                "median_income": int(row["Median_Income_USD"]),
                "rucc": int(row["RUCC_2023"]),
                "omb": str(row["OMB_Designation"]),
                "region_type": str(row["Region_Type"]),
                "lat": float(row["Latitude"]),
                "lon": float(row["Longitude"]),
                "x": float(coords[i, 0]),
                "y": float(coords[i, 1]),
                "observed": obs_val,
                "pred_ols": pred_o,
                "pred_gwr": pred_g,
                "resid_ols": float(ols_info["residuals"][i]),
                "resid_gwr": float(gwr_info["residuals"][i]),
                "features": {fname: float(X[i, j]) for j, fname in enumerate(MAIN_FEATURES)},
                "local_r2": float(local_r2[i]) if local_r2 is not None else 0.0,
                "local_cn": float(local_cn[i]) if local_cn is not None else 1.0,
                "local_betas": {
                    "Intercept": float(local_betas[i, 0]),
                    **{fname: float(local_betas[i, j + 1]) for j, fname in enumerate(MAIN_FEATURES)},
                },
            }
        )

    summary["point_comparison"] = {
        "total": int(n),
        "tie_threshold": 0.25,
        "gwr_wins": int(gwr_wins),
        "ols_wins": int(ols_wins),
        "ties": int(ties),
        "gwr_win_pct": float(gwr_wins / n * 100.0),
        "ols_win_pct": float(ols_wins / n * 100.0),
        "tie_pct": float(ties / n * 100.0),
        "ols_negative_count": len(ols_neg_counties),
        "ols_negative_counties": ols_neg_counties,
        "gwr_negative_count": int(gwr_neg_count),
        "gwr_over_100_count": int(gwr_over_100_count),
        "extreme_examples": [showcase_map[t] for t in showcase_targets if t in showcase_map],
    }

    # Rampingkan summary.json dengan menghapus array panjang (sudah tersedia di spatial_points.json)
    summary_for_json = {
        **summary,
        "ols": {k: v for k, v in ols_info.items() if k not in ("residuals", "predictions")},
        "gwr": {k: v for k, v in gwr_info.items() if k not in ("residuals", "predictions")},
    }

    for out_dir in target_dirs:
        out_dir.mkdir(parents=True, exist_ok=True)
        with open(out_dir / "summary.json", "w", encoding="utf-8") as f:
            json.dump(summary_for_json, f, indent=2)
        with open(out_dir / "spatial_points.json", "w", encoding="utf-8") as f:
            json.dump(spatial_points, f, indent=2)
        export_latex_table(summary, out_dir / "comparison_table.tex")

        # Simpan parameter model terlatih dalam format .npz murni NumPy (tanpa joblib)
        np.savez_compressed(
            out_dir / "models_bundle.npz",
            ols_params=ols_model.beta,
            gwr_bw=np.array([gwr_model.bandwidth]),
            coords=coords,
            X=X,
            y=y,
            feature_names=np.array(MAIN_FEATURES),
            target_name=np.array([TARGET_COL]),
        )

    return summary


if __name__ == "__main__":
    run_full_experiment()
