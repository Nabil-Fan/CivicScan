"""Generate ultra-clean, presentation-ready visualizations for CivicScan."""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = Path(__file__).resolve().parent / "figures"
OUT_DIR.mkdir(parents=True, exist_ok=True)

BG = "#FAF9F6"
INK = "#16181C"
MUTED = "#6A6E75"
TERRACOTTA = "#C84B28"
PINE = "#1D6354"
LINE = "#DDDAD3"

plt.rcParams.update(
    {
        "font.family": "sans-serif",
        "font.sans-serif": ["Avenir Next", "Helvetica Neue", "Arial"],
        "axes.edgecolor": LINE,
        "axes.linewidth": 0.9,
        "text.color": INK,
        "axes.labelcolor": INK,
        "xtick.color": MUTED,
        "ytick.color": MUTED,
        "figure.facecolor": BG,
        "axes.facecolor": BG,
        "savefig.facecolor": BG,
    }
)


def make_kernel_visual() -> None:
    fig, axes = plt.subplots(1, 2, figsize=(11.2, 3.3), dpi=300)
    plt.subplots_adjust(wspace=0.28, top=0.80, bottom=0.22, left=0.07, right=0.97)

    # Panel A: Model Biasa (bobot datar untuk semua jarak)
    ax = axes[0]
    x = np.linspace(1, 200, 300)
    y_flat = np.ones_like(x) * 0.45
    ax.plot(x, y_flat, color=TERRACOTTA, lw=3.2)
    ax.fill_between(x, 0, y_flat, color=TERRACOTTA, alpha=0.10)
    ax.set_xlim(0, 200)
    ax.set_ylim(0, 1.12)
    ax.set_yticks([0, 0.5, 1.0])
    ax.set_yticklabels(["0%", "50%", "100%"], fontsize=10)
    ax.set_xticks([1, 50, 100, 150, 200])
    ax.set_xlabel("Urutan tetangga dari paling dekat ke paling jauh", fontsize=10.5, labelpad=8)
    ax.set_ylabel("Bobot pengaruh", fontsize=10.5)
    ax.set_title("Model Biasa: semua kabupaten disamaratakan", fontsize=12.5, fontweight="bold", loc="left", pad=12, color=TERRACOTTA)
    ax.text(100, 0.62, "Pengaruh daerah jauh\ndianggap sama persis\ndengan daerah sendiri", ha="center", fontsize=10.5, color=INK)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    # Panel B: Model Lokal (bobot mengecil halus hingga tetangga ke-127)
    ax = axes[1]
    u = np.clip(x / 127.0, 0, 1.5)
    w = np.where(x <= 127, (1.0 - (x / 127.0) ** 2) ** 2, 0.0)
    ax.plot(x, w, color=PINE, lw=3.4)
    ax.fill_between(x, 0, w, color=PINE, alpha=0.12)
    ax.axvline(127, color=INK, ls="--", lw=1.2, alpha=0.7)
    ax.scatter([1, 127], [1.0, 0.0], color=[PINE, INK], zorder=5, s=45)
    ax.text(132, 0.72, "Batas optimal:\n127 tetangga terdekat\n(di luar itu bobot = 0%)", fontsize=10, color=INK, va="top")
    ax.set_xlim(0, 200)
    ax.set_ylim(0, 1.12)
    ax.set_yticks([0, 0.5, 1.0])
    ax.set_yticklabels(["0%", "50%", "100%"], fontsize=10)
    ax.set_xticks([1, 50, 100, 127, 200])
    ax.set_xlabel("Urutan tetangga dari paling dekat ke paling jauh", fontsize=10.5, labelpad=8)
    ax.set_title("Model Lokal: fokus pada 127 tetangga terdekat", fontsize=12.5, fontweight="bold", loc="left", pad=12, color=PINE)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    fig.savefig(OUT_DIR / "slide_kernel_clean.png", dpi=300)
    plt.close(fig)


def make_map_visual(pts: list[dict]) -> None:
    lon = np.array([p["lon"] for p in pts])
    lat = np.array([p["lat"] for p in pts])
    err_ols = np.array([p["pred_ols"] - p["observed"] for p in pts])
    err_gwr = np.array([p["pred_gwr"] - p["observed"] for p in pts])

    fig, axes = plt.subplots(1, 2, figsize=(12.0, 3.9), dpi=300)
    plt.subplots_adjust(wspace=0.06, top=0.84, bottom=0.15, left=0.02, right=0.98)

    norm = TwoSlopeNorm(vmin=-35, vcenter=0, vmax=35)
    cmap = plt.get_cmap("RdBu")

    panels = [
        ("Model Biasa  |  Gumpalan error mencolok antarwilayah", err_ols, TERRACOTTA),
        ("Model Lokal  |  Sebaran error jauh lebih netral merata", err_gwr, PINE),
    ]
    for ax, (title, vals, tcolor) in zip(axes, panels):
        sc = ax.scatter(lon, lat, c=vals, cmap=cmap, norm=norm, s=8, alpha=0.86, linewidths=0)
        ax.set_xlim(-126, -66)
        ax.set_ylim(24, 50)
        ax.set_aspect(1.28)
        ax.axis("off")
        ax.set_title(title, fontsize=12.5, fontweight="bold", color=tcolor, loc="left", pad=8)

    cax = fig.add_axes([0.33, 0.09, 0.34, 0.032])
    cb = fig.colorbar(sc, cax=cax, orientation="horizontal")
    cb.outline.set_linewidth(0.6)
    cb.set_ticks([-35, 0, 35])
    cb.set_ticklabels(["Tebakan terlalu rendah (-35%)", "Tepat (0)", "Tebakan terlalu tinggi (+35%)"], fontsize=9.5)

    fig.savefig(OUT_DIR / "slide_map_clean.png", dpi=300)
    plt.close(fig)


def make_negative_fix_visual(pts: list[dict]) -> None:
    neg = sorted([p for p in pts if p["pred_ols"] < 0], key=lambda x: x["pred_ols"])
    names = [p["name"].replace(" County, ", ", ") for p in neg][::-1]
    actual = [p["observed"] for p in neg][::-1]
    ols = [p["pred_ols"] for p in neg][::-1]
    gwr = [p["pred_gwr"] for p in neg][::-1]

    fig, ax = plt.subplots(figsize=(7.6, 4.7), dpi=300)
    plt.subplots_adjust(left=0.28, right=0.96, top=0.82, bottom=0.14)
    y = np.arange(len(names))

    ax.axvline(0, color=INK, lw=1.2, ls="-", alpha=0.55)
    ax.axvspan(-12.5, 0, color=TERRACOTTA, alpha=0.07)

    for idx in range(len(names)):
        lo = min(ols[idx], gwr[idx], actual[idx])
        hi = max(ols[idx], gwr[idx], actual[idx])
        ax.plot([lo, hi], [y[idx], y[idx]], color=LINE, lw=2.6, zorder=1)

    ax.scatter(ols, y, color=TERRACOTTA, s=110, zorder=3, label="Model Biasa (negatif)")
    ax.scatter(gwr, y, color=PINE, s=110, zorder=4, label="Model Lokal (pulih)")
    ax.scatter(actual, y, color=INK, marker="D", s=65, zorder=5, label="Angka asli sensus")

    for idx in range(len(names)):
        ax.text(ols[idx] - 0.5, y[idx], f"{ols[idx]:.1f}%", va="center", ha="right", fontsize=9.5, fontweight="bold", color=TERRACOTTA)
        right_edge = max(gwr[idx], actual[idx])
        ax.text(right_edge + 0.65, y[idx], f"{gwr[idx]:.1f}%", va="center", ha="left", fontsize=9.5, fontweight="bold", color=PINE)

    ax.set_yticks(y)
    ax.set_yticklabels(names, fontsize=10.5, color=INK)
    ax.set_xlim(-12.5, 22.0)
    ax.set_ylim(-0.78, len(names) - 0.15)
    ax.set_xlabel("Persentase lulusan sarjana (%)", fontsize=10.5, labelpad=8)
    ax.text(-6.2, -0.53, "Zona mustahil (< 0%)", fontsize=8.8, color=TERRACOTTA, ha="center", fontweight="bold")
    ax.legend(
        loc="lower left",
        bbox_to_anchor=(-0.02, 1.03),
        ncol=3,
        frameon=False,
        fontsize=9.2,
        handletextpad=0.35,
        columnspacing=1.2,
    )
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0)

    fig.savefig(OUT_DIR / "slide_negative_fix.png", dpi=300)
    plt.close(fig)


def make_local_effects_visual(pts: list[dict], summary: dict) -> None:
    ols_map = {c["variable"]: c["coef"] for c in summary["ols"]["coefficients"]}

    labels = [
        ("Pengaruh Kemiskinan (per +1% warga miskin)", "Pct_Poverty", -1.6, 0.7),
        ("Pengaruh Pengangguran (per +1% pengangguran)", "Unemployment_Rate", -2.2, 1.4),
        ("Pengaruh Keterpencilan (per +1 poin skor desa)", "Rurality_Score", -0.55, 0.12),
    ]

    fig, axes = plt.subplots(3, 1, figsize=(6.8, 4.8), dpi=300)
    plt.subplots_adjust(hspace=0.78, left=0.04, right=0.96, top=0.91, bottom=0.09)

    for ax, (title, key, xmin, xmax) in zip(axes, labels):
        vals = np.array([p["local_betas"][key] for p in pts])
        g_ols = ols_map[key]
        med = float(np.median(vals))

        ax.hist(vals, bins=40, range=(xmin, xmax), color=PINE, alpha=0.28, edgecolor="none")
        ax.axvline(0, color=MUTED, lw=0.9, ls=":")
        ax.axvline(g_ols, color=TERRACOTTA, lw=2.3, ls="--", label=f"Rata-rata Model Biasa ({g_ols:+.2f})")
        ax.axvline(med, color=PINE, lw=2.3, ls="-", label=f"Median Lokal ({med:+.2f})")
        ax.set_xlim(xmin, xmax)
        ax.set_yticks([])
        ax.set_title(title, fontsize=11, fontweight="bold", loc="left", pad=6, color=INK)
        ax.legend(loc="upper left", frameon=False, fontsize=8.8)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_visible(False)

    fig.savefig(OUT_DIR / "slide_local_effects.png", dpi=300)
    plt.close(fig)


def make_cv_visual(summary: dict) -> None:
    cv = summary["spatial_cv"]
    sens = summary["sensitivity_rucc"]

    fig, axes = plt.subplots(2, 1, figsize=(6.8, 4.4), dpi=300)
    plt.subplots_adjust(hspace=0.72, left=0.24, right=0.92, top=0.88, bottom=0.12)

    # Panel 1: Error out-of-sample (lebih kecil lebih baik)
    ax = axes[0]
    vals1 = [cv["gwr"]["rmse"], cv["ols"]["rmse"]]
    labels1 = ["Model Lokal", "Model Biasa"]
    bars1 = ax.barh([0, 1], vals1, height=0.52, color=[PINE, TERRACOTTA])
    ax.set_yticks([0, 1])
    ax.set_yticklabels(labels1, fontsize=10.5, fontweight="bold")
    ax.set_xlim(0, 10.5)
    ax.set_title("Error di wilayah baru (lebih kecil lebih baik)", fontsize=11, fontweight="bold", loc="left", pad=10, color=INK)
    for bar, val in zip(bars1, vals1):
        ax.text(val + 0.2, bar.get_y() + bar.get_height() / 2, f"{val:.2f} poin", va="center", fontsize=10, fontweight="bold", color=INK)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0)

    # Panel 2: Varians terjelaskan saat skala desa diganti kode resmi mentah (lebih besar lebih baik)
    ax = axes[1]
    vals2 = [sens["gwr_r2"] * 100.0, sens["ols_r2"] * 100.0]
    bars2 = ax.barh([0, 1], vals2, height=0.52, color=[PINE, TERRACOTTA])
    ax.set_yticks([0, 1])
    ax.set_yticklabels(labels1, fontsize=10.5, fontweight="bold")
    ax.set_xlim(0, 68)
    ax.set_title("Akurasi saat faktor desa diganti (lebih tinggi lebih baik)", fontsize=11, fontweight="bold", loc="left", pad=10, color=INK)
    for bar, val in zip(bars2, vals2):
        ax.text(val + 1.2, bar.get_y() + bar.get_height() / 2, f"{val:.1f}%", va="center", fontsize=10, fontweight="bold", color=INK)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0)

    fig.savefig(OUT_DIR / "slide_cv_clean.png", dpi=300)
    plt.close(fig)


def main() -> None:
    with open(ROOT / "results" / "summary.json", "r", encoding="utf-8") as f:
        summary = json.load(f)
    with open(ROOT / "results" / "spatial_points.json", "r", encoding="utf-8") as f:
        pts = json.load(f)

    make_kernel_visual()
    make_map_visual(pts)
    make_negative_fix_visual(pts)
    make_local_effects_visual(pts, summary)
    make_cv_visual(summary)
    print("Generated 5 clean slide visuals in", OUT_DIR)


if __name__ == "__main__":
    main()
