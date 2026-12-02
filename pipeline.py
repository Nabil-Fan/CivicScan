"""CivicScan Pipeline Bridge — Mendelegasikan analisis ke paket from-scratch spatial_gwr_ml."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
RESULTS_DIR = ROOT / "results"
MODELS_PATH = RESULTS_DIR / "models_bundle.npz"
SUMMARY_PATH = RESULTS_DIR / "summary.json"
DEFAULT_DATASET = DATA_DIR / "us_counties_education_2023.csv"

SPATIAL_PKG_DIR = ROOT / "spatial_gwr_ml"
if str(SPATIAL_PKG_DIR) not in sys.path:
    sys.path.insert(0, str(SPATIAL_PKG_DIR))

from preprocess_data import prepare_clean_dataset  # noqa: E402
from run_experiment import MAIN_FEATURES, TARGET_COL, run_full_experiment  # noqa: E402
from spatial_models import (  # noqa: E402
    GWRRegressor,
    OLSRegressor,
    compute_anova_f_test,
    compute_moran_i,
    compute_vif,
)


DATASET_SPECS = {
    "us_counties_education_2023.csv": {
        "name": "US County Higher Education Spatial Benchmark (ACS 2022 & USDA RUCC 2023)",
        "description": "Dataset kelulusan sarjana (S1+) di kabupaten daratan AS memakai kemiskinan, ruralitas (RUCC 2023), dan pengangguran.",
        "target": TARGET_COL,
        "features": MAIN_FEATURES,
        "coords": ["Albers_X_meters", "Albers_Y_meters"],
        "lat_lon": ["Latitude", "Longitude"],
        "id_col": "Full_County_Label",
    },
}


class SpatialRegressionEngine:
    """Wrapper kompatibilitas untuk menjalankan engine NumPy murni dari spatial_gwr_ml."""

    def __init__(self, data_path: Path | str = DEFAULT_DATASET, target_col: str | None = None):
        self.data_path = Path(data_path)
        if not self.data_path.exists():
            prepare_clean_dataset(data_dir=SPATIAL_PKG_DIR, save_csv=True)
        self.df = pd.read_csv(self.data_path)
        self.target_name = target_col or TARGET_COL
        self.feature_names = MAIN_FEATURES
        self.coords = self.df[["Albers_X_meters", "Albers_Y_meters"]].to_numpy(dtype=float)
        self.y = self.df[self.target_name].to_numpy(dtype=float)
        self.X = self.df[self.feature_names].to_numpy(dtype=float)
        self.n = len(self.df)
        self.k = len(self.feature_names)

    def audit(self) -> Dict[str, Any]:
        vifs = compute_vif(self.X, self.feature_names)
        return {
            "dataset_name": DATASET_SPECS["us_counties_education_2023.csv"]["name"],
            "observations": self.n,
            "target": self.target_name,
            "features": self.feature_names,
            "vif": vifs,
            "vif_status": "Lolos (Semua VIF < 5)" if all(v < 5.0 for v in vifs.values()) else "Peringatan VIF",
            "coordinates": {
                "x_min": float(self.coords[:, 0].min()),
                "x_max": float(self.coords[:, 0].max()),
                "y_min": float(self.coords[:, 1].min()),
                "y_max": float(self.coords[:, 1].max()),
            },
        }

    def fit_ols(self) -> Dict[str, Any]:
        return OLSRegressor().fit(self.X, self.y, self.feature_names)

    def fit_gwr(self) -> Dict[str, Any]:
        return GWRRegressor().fit(self.coords, self.X, self.y, self.feature_names, compute_cn=True)

    def compute_spatial_autocorrelation(
        self, ols_resid: np.ndarray, gwr_resid: np.ndarray, k_neighbors: int = 6
    ) -> Dict[str, Any]:
        return compute_moran_i(self.coords, ols_resid, gwr_resid, k_neighbors=k_neighbors)

    def anova_comparison(self, ols_rss: float, gwr_rss: float, ols_df: int, gwr_df: float) -> Dict[str, Any]:
        return compute_anova_f_test(ols_rss, gwr_rss, ols_df, gwr_df)

    def run_all(self) -> Dict[str, Any]:
        return run_full_experiment(results_dir=RESULTS_DIR)


def main() -> None:
    parser = argparse.ArgumentParser(description="CivicScan Spatial Regression Engine (From-Scratch NumPy)")
    parser.add_argument("command", choices=["audit", "run", "all", "compare"], default="run", nargs="?")
    args = parser.parse_args()

    if args.command == "audit":
        engine = SpatialRegressionEngine()
        print(json.dumps(engine.audit(), indent=2))
    elif args.command in ("run", "all"):
        run_full_experiment(results_dir=RESULTS_DIR)
    elif args.command == "compare":
        if not SUMMARY_PATH.exists():
            print("Belum ada hasil. Jalankan: python pipeline.py run")
            sys.exit(1)
        summary = json.loads(SUMMARY_PATH.read_text(encoding="utf-8"))
        print(
            f"OLS R2={summary['ols']['r2']:.4f} (AICc={summary['ols']['aicc']:.2f}) | "
            f"GWR R2={summary['gwr']['r2']:.4f} (AICc={summary['gwr']['aicc']:.2f}) | "
            f"CV RMSE: {summary['spatial_cv']['ols']['rmse']:.3f} -> {summary['spatial_cv']['gwr']['rmse']:.3f}"
        )


if __name__ == "__main__":
    main()
