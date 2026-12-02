"""Generate 300-DPI publication figures for CivicScan LaTeX report."""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np


ROOT = Path(__file__).resolve().parent.parent
FIG_DIR = Path(__file__).resolve().parent / "figures"
FIG_DIR.mkdir(parents=True, exist_ok=True)


def set_pub_style() -> None:
    plt.rcParams.update(
        {
            "font.family": "serif",
            "font.size": 9.5,
            "axes.titlesize": 10.5,
            "axes.titleweight": "bold",
            "axes.labelsize": 9.5,
            "xtick.labelsize": 8.5,
            "ytick.labelsize": 8.5,
            "legend.fontsize": 8.5,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "figure.facecolor": "white",
            "axes.facecolor": "white",
        }
    )


def main() -> None:
    set_pub_style()

    with open(ROOT / "results" / "summary.json", "r", encoding="utf-8") as f:
        summary = json.load(f)
    with open(ROOT / "results" / "spatial_points.json", "r", encoding="utf-8") as f:
        pts = json.load(f)

    lon = np.array([p["lon"] for p in pts])
    lat = np.array([p["lat"] for p in pts])
    coords = np.array([[p["x"], p["y"]] for p in pts], dtype=float)
    obs = np.array([p["observed"] for p in pts])
    pred_ols = np.array([p["pred_ols"] for p in pts])
    pred_gwr = np.array([p["pred_gwr"] for p in pts])
    diff_ols = pred_ols - obs
    diff_gwr = pred_gwr - obs
    resid_ols = obs - pred_ols
    resid_gwr = obs - pred_gwr
    beta_pov = np.array([p["local_betas"]["Pct_Poverty"] for p in pts])
    local_cn = np.array([p["local_cn"] for p in pts])

    # Aspect ratio scaling for contiguous U.S. mid-latitude (~38 deg)
    aspect_us = 1.0 / np.cos(np.deg2rad(38.0))

    # ------------------------------------------------------------------
    # Figure 1: Three-Panel Spatial Maps (Observed, OLS Diff, GWR Diff)
    # ------------------------------------------------------------------
    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.1), dpi=300, constrained_layout=True)

    sc0 = axes[0].scatter(lon, lat, c=obs, cmap="viridis", s=5.5, alpha=0.88, linewidths=0)
    axes[0].set_title("(a) Observasi Riil: % Sarjana S1+")
    axes[0].set_xlabel("Garis Bujur (Longitude)")
    axes[0].set_ylabel("Garis Lintang (Latitude)")
    axes[0].set_aspect(aspect_us)
    cb0 = fig.colorbar(sc0, ax=axes[0], shrink=0.78, pad=0.02)
    cb0.set_label("% Penduduk 25+ S1+")

    vmax_res = 42.0
    sc1 = axes[1].scatter(lon, lat, c=diff_ols, cmap="RdBu", vmin=-vmax_res, vmax=vmax_res, s=5.5, alpha=0.88, linewidths=0)
    axes[1].set_title(r"(b) Simpangan OLS ($\hat{y}_{\mathrm{OLS}} - y$)")
    axes[1].set_xlabel("Garis Bujur (Longitude)")
    axes[1].set_aspect(aspect_us)
    cb1 = fig.colorbar(sc1, ax=axes[1], shrink=0.78, pad=0.02)
    cb1.set_label("Simpangan (Poin %)")

    sc2 = axes[2].scatter(lon, lat, c=diff_gwr, cmap="RdBu", vmin=-vmax_res, vmax=vmax_res, s=5.5, alpha=0.88, linewidths=0)
    axes[2].set_title(r"(c) Simpangan GWR ($\hat{y}_{\mathrm{GWR}} - y$)")
    axes[2].set_xlabel("Garis Bujur (Longitude)")
    axes[2].set_aspect(aspect_us)
    cb2 = fig.colorbar(sc2, ax=axes[2], shrink=0.78, pad=0.02)
    cb2.set_label("Simpangan (Poin %)")

    for ax in axes:
        ax.grid(True, linestyle=":", alpha=0.35, linewidth=0.5)

    fig.savefig(FIG_DIR / "fig1_spatial_maps.png", dpi=300, bbox_inches="tight")
    plt.close(fig)

    # ------------------------------------------------------------------
    # Figure 2: Pred vs Obs + Moran's I Spatial Lag Scatterplot
    # ------------------------------------------------------------------
    n = len(pts)
    k = 6
    dmat = np.sqrt(np.sum((coords[:, None, :] - coords[None, :, :]) ** 2, axis=2))
    np.fill_diagonal(dmat, np.inf)
    nn_idx = np.argpartition(dmat, k, axis=1)[:, :k]

    def lag_z(vals: np.ndarray) -> tuple[np.ndarray, np.ndarray, float]:
        z = (vals - np.mean(vals)) / np.std(vals)
        wz = np.mean(z[nn_idx], axis=1)
        slope = float(np.polyfit(z, wz, 1)[0])
        return z, wz, slope

    z_ols, wz_ols, _ = lag_z(resid_ols)
    z_gwr, wz_gwr, _ = lag_z(resid_gwr)

    fig, axes = plt.subplots(1, 2, figsize=(11.2, 4.5), dpi=300, constrained_layout=True)

    # Panel (a): Observed vs Predicted
    axes[0].scatter(obs, pred_ols, s=6, alpha=0.25, color="#c0392b", label=f"OLS Global (R² = {summary['ols']['r2']:.3f})")
    axes[0].scatter(obs, pred_gwr, s=6, alpha=0.30, color="#1d4ed8", label=f"GWR Lokal (R² = {summary['gwr']['r2']:.3f})")
    axes[0].plot([0, 82], [0, 82], color="#111827", linestyle="--", linewidth=1.2, label="Garis Ideal (ŷ = y)")
    axes[0].axhline(0.0, color="#991b1b", linestyle=":", linewidth=1.1, label="Batas Fisik 0% (6 Titik OLS < 0)")
    axes[0].set_xlim(3, 82)
    axes[0].set_ylim(-10, 82)
    axes[0].set_xlabel("Nilai Observasi Riil: % Sarjana S1+ (%)")
    axes[0].set_ylabel("Nilai Prediksi Model (%)")
    axes[0].set_title("(a) Perbandingan Prediksi vs Observasi (n = 3.097)")
    axes[0].legend(loc="upper left", frameon=True, framealpha=0.92)
    axes[0].grid(True, linestyle=":", alpha=0.4)

    # Panel (b): Moran's I Scatterplot Comparison
    axes[1].scatter(z_ols, wz_ols, s=6, alpha=0.22, color="#c0392b", label=f"Residual OLS (I = {summary['moran']['ols_moran_i']:.4f})")
    axes[1].scatter(z_gwr, wz_gwr, s=6, alpha=0.22, color="#0f766e", label=f"Residual GWR (I = {summary['moran']['gwr_moran_i']:.4f})")
    xs = np.linspace(-3.5, 4.5, 100)
    axes[1].plot(xs, summary["moran"]["ols_moran_i"] * xs, color="#991b1b", linewidth=1.8, linestyle="-")
    axes[1].plot(xs, summary["moran"]["gwr_moran_i"] * xs, color="#065f46", linewidth=1.8, linestyle="--")
    axes[1].axhline(0, color="#6b7280", linewidth=0.7)
    axes[1].axvline(0, color="#6b7280", linewidth=0.7)
    axes[1].set_xlim(-3.5, 4.5)
    axes[1].set_ylim(-2.5, 3.2)
    axes[1].set_xlabel("Residual Terstandarisasi (z)")
    axes[1].set_ylabel("Spatial Lag Residual (W·z, k = 6)")
    axes[1].set_title("(b) Plot Sebaran Autokorelasi Spasial Moran's I")
    axes[1].legend(loc="upper left", frameon=True, framealpha=0.92)
    axes[1].grid(True, linestyle=":", alpha=0.4)

    fig.savefig(FIG_DIR / "fig2_pred_and_moran.png", dpi=300, bbox_inches="tight")
    plt.close(fig)

    # ------------------------------------------------------------------
    # Figure 3: Spatial Heterogeneity of Beta_Poverty & Local CN Audit
    # ------------------------------------------------------------------
    fig, axes = plt.subplots(1, 2, figsize=(11.6, 4.3), dpi=300, constrained_layout=True)

    sc_b = axes[0].scatter(lon, lat, c=beta_pov, cmap="coolwarm_r", vmin=-1.6, vmax=0.4, s=6.5, alpha=0.9, linewidths=0)
    axes[0].set_title(r"(a) Variasi Spasial Koefisien Kemiskinan $\hat{\beta}_{\mathrm{Pov}}(u_i, v_i)$")
    axes[0].set_xlabel("Garis Bujur (Longitude)")
    axes[0].set_ylabel("Garis Lintang (Latitude)")
    axes[0].set_aspect(aspect_us)
    axes[0].grid(True, linestyle=":", alpha=0.35, linewidth=0.5)
    cb_b = fig.colorbar(sc_b, ax=axes[0], shrink=0.78, pad=0.02)
    cb_b.set_label(r"Nilai $\hat{\beta}_1$ Lokal (OLS = -0.58)")

    cn_stats = summary["gwr"]["local_collinearity"]
    axes[1].hist(local_cn, bins=38, color="#1d4ed8", alpha=0.78, edgecolor="white", linewidth=0.6)
    axes[1].axvline(cn_stats["cn_median"], color="#0f766e", linestyle="-", linewidth=1.6, label=f"Median CN = {cn_stats['cn_median']:.2f}")
    axes[1].axvline(cn_stats["cn_max"], color="#d97706", linestyle="-.", linewidth=1.5, label=f"Maksimum CN = {cn_stats['cn_max']:.2f}")
    axes[1].axvline(30.0, color="#dc2626", linestyle="--", linewidth=1.8, label="Batas Bahaya Belsley (CN = 30)")
    axes[1].set_xlim(5, 33)
    axes[1].set_xlabel("Local Condition Number (CN) SVD")
    axes[1].set_ylabel("Jumlah Kabupaten (Frekuensi)")
    axes[1].set_title("(b) Distribusi Audit Kolinearitas Lokal (0% > 30)")
    axes[1].legend(loc="upper right", frameon=True, framealpha=0.92)
    axes[1].grid(True, axis="y", linestyle=":", alpha=0.4)

    fig.savefig(FIG_DIR / "fig3_gwr_heterogeneity_cn.png", dpi=300, bbox_inches="tight")
    plt.close(fig)

    # ------------------------------------------------------------------
    # Figure 4: Spatial 5-Fold CV & RUCC_2023 Sensitivity Comparison
    # ------------------------------------------------------------------
    fig, axes = plt.subplots(1, 2, figsize=(11.0, 4.1), dpi=300, constrained_layout=True)

    in_rmse_ols = float(np.sqrt(np.mean(resid_ols ** 2)))
    in_rmse_gwr = float(np.sqrt(np.mean(resid_gwr ** 2)))
    in_mae_ols = float(np.mean(np.abs(resid_ols)))
    in_mae_gwr = float(np.mean(np.abs(resid_gwr)))

    cv = summary["spatial_cv"]
    labels_a = ["RMSE\nIn-Sample", "RMSE\n5-Fold CV", "MAE\nIn-Sample", "MAE\n5-Fold CV"]
    ols_vals_a = [in_rmse_ols, cv["ols"]["rmse"], in_mae_ols, cv["ols"]["mae"]]
    gwr_vals_a = [in_rmse_gwr, cv["gwr"]["rmse"], in_mae_gwr, cv["gwr"]["mae"]]

    x_a = np.arange(len(labels_a))
    w = 0.34
    b1 = axes[0].bar(x_a - w / 2, ols_vals_a, width=w, color="#dc2626", alpha=0.85, label="OLS Global")
    b2 = axes[0].bar(x_a + w / 2, gwr_vals_a, width=w, color="#1d4ed8", alpha=0.88, label="GWR Lokal (bw=127)")
    for bars in (b1, b2):
        for bar in bars:
            h = bar.get_height()
            axes[0].text(bar.get_x() + bar.get_width() / 2, h + 0.14, f"{h:.2f}", ha="center", va="bottom", fontsize=7.8)
    axes[0].set_xticks(x_a)
    axes[0].set_xticklabels(labels_a)
    axes[0].set_ylim(0, 10.6)
    axes[0].set_ylabel("Kesalahan Prediksi (% Poin Sarjana)")
    axes[0].set_title("(a) Galat In-Sample vs 5-Fold Spatial Block CV")
    axes[0].legend(loc="upper right", frameon=True)
    axes[0].grid(True, axis="y", linestyle=":", alpha=0.4)

    sens = summary["sensitivity_rucc"]
    labels_b = ["Spesifikasi Utama\n(Rurality_Score 0-100)", "Uji Sensitivitas\n(USDA RUCC_2023 1-9)"]
    ols_r2s = [summary["ols"]["r2"], sens["ols_r2"]]
    gwr_r2s = [summary["gwr"]["r2"], sens["gwr_r2"]]
    x_b = np.arange(len(labels_b))
    c1 = axes[1].bar(x_b - w / 2, ols_r2s, width=w, color="#dc2626", alpha=0.85, label="OLS Global (R²)")
    c2 = axes[1].bar(x_b + w / 2, gwr_r2s, width=w, color="#0f766e", alpha=0.88, label="GWR Lokal (R²)")
    for bars in (c1, c2):
        for bar in bars:
            h = bar.get_height()
            axes[1].text(bar.get_x() + bar.get_width() / 2, h + 0.015, f"{h:.3f}", ha="center", va="bottom", fontsize=8.5, fontweight="bold")
    axes[1].text(0.17, summary["gwr"]["r2"] + 0.065, f"ΔAICc = {summary['comparison']['delta_aicc']:.1f}",
                 ha="center", fontsize=8.2, color="#065f46", fontweight="bold")
    axes[1].text(1.17, sens["gwr_r2"] + 0.065, f"ΔAICc = {sens['delta_aicc']:.1f}",
                 ha="center", fontsize=8.2, color="#065f46", fontweight="bold")
    axes[1].set_xticks(x_b)
    axes[1].set_xticklabels(labels_b)
    axes[1].set_ylim(0, 0.80)
    axes[1].set_ylabel("Koefisien Determinasi (R²)")
    axes[1].set_title("(b) Ketahanan Model: Skor Komposit vs RUCC Resmi")
    axes[1].legend(loc="upper left", frameon=True)
    axes[1].grid(True, axis="y", linestyle=":", alpha=0.4)

    fig.savefig(FIG_DIR / "fig4_cv_and_sensitivity.png", dpi=300, bbox_inches="tight")
    plt.close(fig)

    # ------------------------------------------------------------------
    # Figure 5: Adaptive Bi-square Weight Decay + Empirical AICc vs Bandwidth
    # ------------------------------------------------------------------
    fig, axes = plt.subplots(1, 2, figsize=(10.6, 3.8), dpi=300, constrained_layout=True)
    fig.patch.set_facecolor("#F8F7F4")

    # (a) Kernel Weight Decay
    r = np.linspace(0, 1.35, 300)
    w_bisq = np.where(r < 1.0, (1.0 - r * r) ** 2, 0.0)
    w_ols = np.ones_like(r)
    axes[0].set_facecolor("#FFFFFF")
    axes[0].plot(r, w_ols, color="#B84A2E", linestyle="--", linewidth=1.7, label="OLS Global (bobot konstan = 1)")
    axes[0].plot(r, w_bisq, color="#1B365D", linewidth=2.3, label="GWR Adaptive Bi-square")
    axes[0].fill_between(r, 0, w_bisq, where=(r < 1.0), color="#1B365D", alpha=0.08)
    axes[0].axvline(1.0, color="#1F6E58", linestyle=":", linewidth=1.6, label="Batas Tetangga ke-127 (h_i)")
    axes[0].set_xlim(0, 1.35)
    axes[0].set_ylim(-0.04, 1.14)
    axes[0].set_xlabel("Rasio Jarak Relatif (d_ij / h_i)")
    axes[0].set_ylabel("Bobot Spasial (w_ij)")
    axes[0].set_title("(a) Pembobotan Lokal vs Global Konstan")
    axes[0].legend(loc="center right", frameon=True, fontsize=8.0)
    axes[0].grid(True, linestyle=":", alpha=0.4)

    # (b) Real AICc vs Bandwidth sweep (kembalikan diagonal dmat = 0.0 untuk GWR!)
    import sys
    sys.path.insert(0, str(ROOT / "spatial_gwr_ml"))
    from spatial_models import _solve_local_wls_batched, compute_aicc  # noqa: E402
    np.fill_diagonal(dmat, 0.0)
    X_raw = np.array([[p["features"][k] for k in ["Pct_Poverty", "Rurality_Score", "Unemployment_Rate"]] for p in pts], dtype=float)
    X_design = np.column_stack([np.ones(n), X_raw])
    d_sorted = np.sort(dmat, axis=1)
    xx_outer = X_design[:, :, None] * X_design[:, None, :]
    xy_prod = X_design * obs[:, None]
    cand_bws = [55, 75, 95, 110, 127, 150, 190, 260, 400, 700]
    aiccs = []
    for bw_c in cand_bws:
        _, pr_c, sd_c = _solve_local_wls_batched(X_design, obs, dmat, d_sorted, bw_c, xx_outer, xy_prod)
        rss_c = float(np.sum((obs - pr_c) ** 2))
        _, aicc_c, _ = compute_aicc(n, rss_c, float(np.sum(sd_c)))
        aiccs.append(aicc_c)

    axes[1].set_facecolor("#FFFFFF")
    axes[1].plot(cand_bws, aiccs, marker="o", color="#1B365D", linewidth=2.0, markersize=5)
    opt_idx = cand_bws.index(127)
    axes[1].scatter([127], [aiccs[opt_idx]], color="#1F6E58", s=70, zorder=5, label=f"Bandwidth Optimal b* = 127 (AICc = {aiccs[opt_idx]:,.1f})")
    axes[1].axhline(summary["ols"]["aicc"], color="#B84A2E", linestyle="--", linewidth=1.4, label=f"OLS Global (AICc = {summary['ols']['aicc']:,.1f})")
    axes[1].set_ylim(20910, 21960)
    axes[1].set_xlabel("Jumlah Tetangga Terdekat (Bandwidth b)")
    axes[1].set_ylabel("Nilai AICc (Lebih Kecil Lebih Baik)")
    axes[1].set_title("(b) Kurva Pencarian Bandwidth (n = 3.097)")
    axes[1].legend(loc="center right", frameon=True, fontsize=8.0)
    axes[1].grid(True, linestyle=":", alpha=0.4)

    fig.savefig(FIG_DIR / "fig5_bisquare_kernel.png", dpi=300, bbox_inches="tight", facecolor="#F8F7F4")
    plt.close(fig)

    print("Generated 5 figures in", FIG_DIR)


if __name__ == "__main__":
    main()
