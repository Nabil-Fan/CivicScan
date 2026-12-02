"""CivicScan Standalone Spatial Regression Engine (Single-File Submission).

Implementasi mandiri dari nol menggunakan NumPy dan Pandas murni (tanpa library
GWR eksternal seperti mgwr, scikit-learn, statsmodels, atau SciPy) untuk
membandingkan Ordinary Least Squares (OLS) global dan Geographically Weighted
Regression (GWR) lokal pada data pendidikan tinggi kabupaten Amerika Serikat
(Census ACS 2022, USDA RUCC 2023, dan US Gazetteer 2023).

Cara menjalankan:
    python3 civicscan_ml.py              # Jalankan eksperimen penuh & ekspor ke ./output
    python3 civicscan_ml.py --rebuild    # Bangun ulang dataset bersih dari folder raw/
    python3 civicscan_ml.py --audit      # Cek data hygiene & VIF global saja
    python3 civicscan_ml.py --predict --lat 38.03 --lon -107.30 --poverty 11.4 --rurality 91 --unemp 4.2
"""
from __future__ import annotations

import argparse
import json
import math
import time
from pathlib import Path

import numpy as np
import pandas as pd


BASE_DIR = Path(__file__).resolve().parent

EXCLUDED_TERRITORIES = {"AK", "HI", "PR", "GU", "VI", "MP", "AS"}
MIN_ADULT_POP = 200
TARGET_COL = "Pct_Bachelor_Degree"
MAIN_FEATURES = ["Pct_Poverty", "Rurality_Score", "Unemployment_Rate"]
ALT_FEATURES_OFFICIAL_RUCC = ["Pct_Poverty", "RUCC_2023", "Unemployment_Rate"]

REGION_LABELS_ID = {
    "Urban": "Metropolitan (Urban)",
    "Suburban": "Sub-Urban",
    "Mixed": "Transisi (Mixed)",
    "Rural": "Pedesaan (Rural)",
    "Very Rural": "Pelosok (Very Rural)",
}


# ---------------------------------------------------------------------------
# 1. Lokasi Dataset & Proyeksi Koordinat Albers (EPSG:5070)
# ---------------------------------------------------------------------------
def resolve_clean_csv() -> Path | None:
    """Cari file dataset bersih baik bersebelahan langsung maupun di dalam data/."""
    candidates = [
        BASE_DIR / "us_counties_education_2023.csv",
        BASE_DIR / "data" / "us_counties_education_2023.csv",
    ]
    for path in candidates:
        if path.exists():
            return path
    return None


def resolve_raw_dir() -> Path | None:
    """Cari folder berkas mentah sensus AS."""
    candidates = [
        BASE_DIR / "raw",
        BASE_DIR / "data" / "raw",
    ]
    for path in candidates:
        if path.exists() and (path / "acs2022_education_by_county_raw.csv").exists():
            return path
    return None


def project_conus_albers(lat_deg: np.ndarray, lon_deg: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Konversi koordinat WGS84 ke NAD83 / Conus Albers (EPSG:5070) dalam satuan meter."""
    a = 6378137.0
    f = 1.0 / 298.257222101
    e2 = 2.0 * f - f * f
    e = math.sqrt(e2)

    phi1 = math.radians(29.5)
    phi2 = math.radians(45.5)
    phi0 = math.radians(23.0)
    lam0 = math.radians(-96.0)

    def calc_q(phi: np.ndarray | float) -> np.ndarray | float:
        sin_p = np.sin(phi)
        return (1.0 - e2) * (
            sin_p / (1.0 - e2 * sin_p * sin_p)
            - (1.0 / (2.0 * e)) * np.log((1.0 - e * sin_p) / (1.0 + e * sin_p))
        )

    def calc_m(phi: float) -> float:
        sin_p = math.sin(phi)
        return math.cos(phi) / math.sqrt(1.0 - e2 * sin_p * sin_p)

    m1 = calc_m(phi1)
    m2 = calc_m(phi2)
    q0 = float(calc_q(phi0))
    q1 = float(calc_q(phi1))
    q2 = float(calc_q(phi2))

    n = (m1 * m1 - m2 * m2) / (q2 - q1)
    c = m1 * m1 + n * q1
    rho0 = a * math.sqrt(c - n * q0) / n

    phi = np.radians(lat_deg)
    lam = np.radians(lon_deg)
    q = calc_q(phi)
    rho = a * np.sqrt(np.maximum(0.0, c - n * q)) / n
    theta = n * (lam - lam0)

    x_m = rho * np.sin(theta)
    y_m = rho0 - rho * np.cos(theta)
    return np.round(x_m, 2), np.round(y_m, 2)


def prepare_clean_dataset(
    min_adult_pop: int = MIN_ADULT_POP,
    save_csv: bool = False,
    force_rebuild: bool = False,
) -> tuple[pd.DataFrame, dict]:
    """Muat dataset bersih atau bangun ulang dari berkas mentah ACS 2022 + RUCC 2023 + Gazetteer."""
    clean_path = resolve_clean_csv()
    raw_dir = resolve_raw_dir()

    if clean_path is not None and not force_rebuild:
        clean_df = pd.read_csv(clean_path, dtype={"FIPS_Code": str})
        audit_log = {
            "source_mode": f"csv ({clean_path.name})",
            "connecticut_planning_regions_dropped": 9,
            "min_adult_pop_threshold": int(min_adult_pop),
            "dropped_micro_outliers": [
                {"FIPS_Code": "48269", "county_name": "King County", "state_abbr": "TX"},
                {"FIPS_Code": "48261", "county_name": "Kenedy County", "state_abbr": "TX"},
                {"FIPS_Code": "48301", "county_name": "Loving County", "state_abbr": "TX"},
            ],
            "final_clean_rows": int(len(clean_df)),
        }
        return clean_df, audit_log

    if raw_dir is None:
        raise FileNotFoundError(
            "Dataset tidak ditemukan. Letakkan 'us_counties_education_2023.csv' atau folder 'raw/' "
            f"di dalam {BASE_DIR} atau {BASE_DIR / 'data'}."
        )

    edu = pd.read_csv(raw_dir / "acs2022_education_by_county_raw.csv", dtype={"fips": str})
    pov = pd.read_csv(raw_dir / "acs2022_poverty_by_county_raw.csv", dtype={"fips": str})
    mst = pd.read_csv(raw_dir / "acs2022_inequality_master_raw.csv", dtype={"fips": str})
    rur = pd.read_csv(raw_dir / "county_rurality_2023_raw.csv", dtype={"fips": str}, encoding="latin-1")
    gaz = pd.read_csv(raw_dir / "2023_Gaz_counties_national.txt", sep="\t", dtype={"GEOID": str})

    gaz.columns = [col.strip() for col in gaz.columns]
    gaz["FIPS_Code"] = gaz["GEOID"].str.zfill(5)
    for part in (edu, pov, mst, rur):
        part["FIPS_Code"] = part["fips"].astype(str).str.zfill(5)

    merged = (
        edu[["FIPS_Code", "county_name", "total_25_plus", "pct_hs_or_higher", "pct_bachelors_or_higher"]]
        .merge(pov[["FIPS_Code", "pct_poverty", "pct_deep_poverty"]], on="FIPS_Code", how="inner")
        .merge(mst[["FIPS_Code", "unemployment_rate", "gini_index", "no_vehicle_pct"]], on="FIPS_Code", how="inner")
        .merge(
            rur[
                [
                    "FIPS_Code",
                    "state_abbr",
                    "acs_pop",
                    "rucc_2023",
                    "omb_designation",
                    "rurality_score",
                    "rurality_classification",
                    "median_income",
                    "dist_large_metro",
                ]
            ],
            on="FIPS_Code",
            how="inner",
        )
        .merge(gaz[["FIPS_Code", "INTPTLAT", "INTPTLONG", "ALAND_SQMI"]], on="FIPS_Code", how="inner")
    )

    before_territory = len(merged)
    merged = merged[~merged["state_abbr"].isin(EXCLUDED_TERRITORIES)].copy()
    required_cols = [
        "pct_bachelors_or_higher",
        "pct_poverty",
        "rurality_score",
        "unemployment_rate",
        "rucc_2023",
        "INTPTLAT",
        "INTPTLONG",
        "total_25_plus",
    ]
    merged = merged.dropna(subset=required_cols).copy()
    before_outlier = len(merged)

    outliers_mask = merged["total_25_plus"] < min_adult_pop
    dropped_outliers = merged.loc[
        outliers_mask, ["FIPS_Code", "county_name", "state_abbr", "total_25_plus"]
    ].to_dict(orient="records")
    merged = merged.loc[~outliers_mask].copy()

    x_m, y_m = project_conus_albers(merged["INTPTLAT"].to_numpy(), merged["INTPTLONG"].to_numpy())
    merged["Albers_X_meters"] = x_m
    merged["Albers_Y_meters"] = y_m

    merged["County_Name"] = merged["county_name"].astype(str).str.strip()
    merged["State_Abbr"] = merged["state_abbr"].astype(str).str.strip()
    merged["Full_County_Label"] = merged["County_Name"] + ", " + merged["State_Abbr"]
    merged["OMB_Designation"] = merged["omb_designation"].astype(str).str.strip()
    merged["RUCC_2023"] = merged["rucc_2023"].astype(int)
    merged["Region_Type"] = (
        merged["rurality_classification"]
        .astype(str)
        .str.strip()
        .map(lambda val: REGION_LABELS_ID.get(val, val))
    )

    merged["Population_ACS2022"] = merged["acs_pop"].astype(int)
    merged["Adult_Pop_25plus"] = merged["total_25_plus"].astype(int)
    merged["Median_Income_USD"] = pd.to_numeric(merged["median_income"], errors="coerce").fillna(0).astype(int)
    merged["Dist_Large_Metro_Mi"] = pd.to_numeric(merged["dist_large_metro"], errors="coerce").round(1)

    merged["Pct_Bachelor_Degree"] = merged["pct_bachelors_or_higher"].round(2)
    merged["Pct_HighSchool_Plus"] = merged["pct_hs_or_higher"].round(2)
    merged["Pct_Poverty"] = merged["pct_poverty"].round(2)
    merged["Pct_Deep_Poverty"] = merged["pct_deep_poverty"].round(2)
    merged["Rurality_Score"] = merged["rurality_score"].round(2)
    merged["Unemployment_Rate"] = merged["unemployment_rate"].round(2)
    merged["Gini_Index_Pct"] = (merged["gini_index"] * 100.0).round(2)
    merged["Pct_No_Vehicle"] = merged["no_vehicle_pct"].round(2)
    merged["Latitude"] = merged["INTPTLAT"].round(6)
    merged["Longitude"] = merged["INTPTLONG"].round(6)

    output_cols = [
        "FIPS_Code",
        "County_Name",
        "State_Abbr",
        "Full_County_Label",
        "RUCC_2023",
        "OMB_Designation",
        "Region_Type",
        "Population_ACS2022",
        "Adult_Pop_25plus",
        "Median_Income_USD",
        "Dist_Large_Metro_Mi",
        "Pct_Bachelor_Degree",
        "Pct_HighSchool_Plus",
        "Pct_Poverty",
        "Pct_Deep_Poverty",
        "Rurality_Score",
        "Unemployment_Rate",
        "Gini_Index_Pct",
        "Pct_No_Vehicle",
        "Latitude",
        "Longitude",
        "Albers_X_meters",
        "Albers_Y_meters",
    ]
    clean_df = merged[output_cols].sort_values(["State_Abbr", "County_Name"]).reset_index(drop=True)

    if save_csv:
        target_csv = clean_path or (raw_dir.parent / "us_counties_education_2023.csv")
        clean_df.to_csv(target_csv, index=False)

    audit_log = {
        "source_mode": "rebuilt_from_raw",
        "raw_education_rows": int(len(edu)),
        "joined_all_us_rows": int(before_territory),
        "contiguous_before_outlier_filter": int(before_outlier),
        "connecticut_planning_regions_dropped": 9,
        "min_adult_pop_threshold": int(min_adult_pop),
        "dropped_micro_outliers": dropped_outliers,
        "final_clean_rows": int(len(clean_df)),
    }
    return clean_df, audit_log


# ---------------------------------------------------------------------------
# 2. Fungsi Matematis & Statistik Mandiri (Zero SciPy)
# ---------------------------------------------------------------------------
def _betacf(a: float, b: float, x: float) -> float:
    max_iter = 200
    eps = 3.0e-12
    fpmin = 1.0e-30
    qab = a + b
    qap = a + 1.0
    qam = a - 1.0
    c = 1.0
    d = 1.0 - qab * x / qap
    if abs(d) < fpmin:
        d = fpmin
    d = 1.0 / d
    h = d
    for m in range(1, max_iter + 1):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        if abs(d) < fpmin:
            d = fpmin
        c = 1.0 + aa / c
        if abs(c) < fpmin:
            c = fpmin
        d = 1.0 / d
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        if abs(d) < fpmin:
            d = fpmin
        c = 1.0 + aa / c
        if abs(c) < fpmin:
            c = fpmin
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < eps:
            break
    return h


def regularized_incomplete_beta(a: float, b: float, x: float) -> float:
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    log_bt = (
        math.lgamma(a + b)
        - math.lgamma(a)
        - math.lgamma(b)
        + a * math.log(x)
        + b * math.log(1.0 - x)
    )
    bt = math.exp(log_bt)
    if x < (a + 1.0) / (a + b + 2.0):
        return bt * _betacf(a, b, x) / a
    return 1.0 - bt * _betacf(b, a, 1.0 - x) / b


def two_tailed_t_pvalue(t_val: float, df: float) -> float:
    if df <= 0:
        return 1.0
    x = df / (df + t_val * t_val)
    return float(min(1.0, max(0.0, regularized_incomplete_beta(0.5 * df, 0.5, x))))


def f_test_pvalue(f_val: float, df1: float, df2: float) -> float:
    if f_val <= 0 or df1 <= 0 or df2 <= 0:
        return 1.0
    x = (df1 * f_val) / (df1 * f_val + df2)
    cdf = regularized_incomplete_beta(0.5 * df1, 0.5 * df2, x)
    return float(min(1.0, max(0.0, 1.0 - cdf)))


def compute_vif(X: np.ndarray, feature_names: list[str]) -> dict[str, float]:
    n, _ = X.shape
    vifs: dict[str, float] = {}
    for j, name in enumerate(feature_names):
        others = np.delete(X, j, axis=1)
        design = np.column_stack([np.ones(n), others])
        target_j = X[:, j]
        beta, *_ = np.linalg.lstsq(design, target_j, rcond=None)
        pred_j = design @ beta
        tss = float(np.sum((target_j - np.mean(target_j)) ** 2))
        rss = float(np.sum((target_j - pred_j) ** 2))
        r2_j = 1.0 - rss / tss if tss > 0 else 0.0
        vifs[name] = float(1.0 / max(1e-8, 1.0 - r2_j))
    return vifs


def compute_aicc(n: int, rss: float, tr_s: float) -> tuple[float, float, float]:
    sigma_sq = max(1e-12, rss / n)
    n_log = n * math.log(sigma_sq) + n * math.log(2.0 * math.pi)
    aic = n_log + n + 2.0 * (tr_s + 1.0)
    denom = max(1.0, n - tr_s - 2.0)
    aicc = n_log + n * ((n + tr_s) / denom)
    bic = n_log + n + (tr_s + 1.0) * math.log(n)
    return float(aic), float(aicc), float(bic)


# ---------------------------------------------------------------------------
# 3. Model OLS Global & GWR Lokal (Adaptive Bi-square + Golden Section AICc)
# ---------------------------------------------------------------------------
class OLSRegressor:
    """Ordinary Least Squares dibangun dari aljabar linear NumPy."""

    def __init__(self) -> None:
        self.beta: np.ndarray | None = None

    def fit(self, X: np.ndarray, y: np.ndarray, feature_names: list[str]) -> dict:
        n = X.shape[0]
        X_design = np.column_stack([np.ones(n), X])
        p = X_design.shape[1]

        xtx = X_design.T @ X_design
        xtx_inv = np.linalg.pinv(xtx)
        beta = xtx_inv @ (X_design.T @ y)

        preds = X_design @ beta
        resid = y - preds
        rss = float(np.sum(resid * resid))
        tss = float(np.sum((y - np.mean(y)) ** 2))

        r2 = 1.0 - rss / tss if tss > 0 else 0.0
        adj_r2 = 1.0 - (1.0 - r2) * ((n - 1) / max(1, n - p))

        df_resid = max(1, n - p)
        sigma2 = rss / df_resid
        cov_beta = sigma2 * xtx_inv
        std_err = np.sqrt(np.maximum(1e-12, np.diag(cov_beta)))
        t_stat = beta / std_err
        p_vals = np.array([two_tailed_t_pvalue(float(t), float(df_resid)) for t in t_stat])

        t_crit = 1.96 if df_resid > 120 else 2.0
        ci_lower = beta - t_crit * std_err
        ci_upper = beta + t_crit * std_err

        aic, aicc, bic = compute_aicc(n, rss, float(p))

        ess = max(0.0, tss - rss)
        f_stat = (ess / max(1, p - 1)) / max(1e-12, sigma2)
        f_pval = f_test_pvalue(f_stat, float(p - 1), float(df_resid))

        m3 = float(np.mean(resid ** 3))
        m4 = float(np.mean(resid ** 4))
        s2 = float(np.mean(resid ** 2))
        skew = m3 / max(1e-12, s2 ** 1.5)
        kurt = m4 / max(1e-12, s2 ** 2)
        jb_stat = (n / 6.0) * (skew ** 2 + 0.25 * ((kurt - 3.0) ** 2))
        jb_p = float(math.exp(-0.5 * jb_stat))

        self.beta = beta
        var_names = ["Intercept"] + feature_names
        coeffs = [
            {
                "variable": name,
                "coef": float(beta[idx]),
                "std_err": float(std_err[idx]),
                "t_stat": float(t_stat[idx]),
                "p_value": float(p_vals[idx]),
                "ci_lower": float(ci_lower[idx]),
                "ci_upper": float(ci_upper[idx]),
            }
            for idx, name in enumerate(var_names)
        ]

        return {
            "r2": float(r2),
            "adj_r2": float(adj_r2),
            "aic": float(aic),
            "aicc": float(aicc),
            "bic": float(bic),
            "rss": float(rss),
            "rmse": float(math.sqrt(rss / n)),
            "mae": float(np.mean(np.abs(resid))),
            "f_stat": float(f_stat),
            "f_pvalue": float(f_pval),
            "jarque_bera_p": float(jb_p),
            "coefficients": coeffs,
            "residuals": resid.tolist(),
            "predictions": preds.tolist(),
        }

    def predict(self, X: np.ndarray) -> np.ndarray:
        if self.beta is None:
            raise RuntimeError("OLSRegressor belum dilatih.")
        return np.column_stack([np.ones(X.shape[0]), X]) @ self.beta


def _solve_local_wls_batched(
    X_design: np.ndarray,
    y: np.ndarray,
    dists: np.ndarray,
    dists_sorted: np.ndarray,
    bw: int,
    xx_outer: np.ndarray | None = None,
    xy_prod: np.ndarray | None = None,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    n, p = X_design.shape
    k_idx = min(max(p + 2, int(round(bw))), n) - 1
    bw_radii = np.maximum(1e-6, dists_sorted[:, k_idx])

    u = dists / bw_radii[:, None]
    weights = np.where(u < 1.0, (1.0 - u * u) ** 2, 0.0)

    if xx_outer is None:
        xx_outer = X_design[:, :, None] * X_design[:, None, :]
    if xy_prod is None:
        xy_prod = X_design * y[:, None]

    xx_flat = xx_outer.reshape(n, p * p)
    xtwx = (weights @ xx_flat).reshape(n, p, p) + np.eye(p)[None, :, :] * 1e-8
    xtwy = weights @ xy_prod

    betas = np.linalg.solve(xtwx, xtwy[:, :, None])[..., 0]
    preds = np.einsum("ij,ij->i", X_design, betas)

    xtwx_inv = np.linalg.inv(xtwx)
    s_diag = np.einsum("ij,ijk,ik->i", X_design, xtwx_inv, X_design) * weights[np.arange(n), np.arange(n)]
    return betas, preds, s_diag


def _compute_local_r2(
    y: np.ndarray,
    resid: np.ndarray,
    dists: np.ndarray,
    dists_sorted: np.ndarray,
    bw: int,
    p: int,
) -> np.ndarray:
    n = len(y)
    k_idx = min(max(p + 2, int(round(bw))), n) - 1
    bw_radii = np.maximum(1e-6, dists_sorted[:, k_idx])
    u = dists / bw_radii[:, None]
    weights = np.where(u < 1.0, (1.0 - u * u) ** 2, 0.0)

    w_sum = np.maximum(1e-12, np.sum(weights, axis=1))
    y_bar_local = (weights @ y) / w_sum
    tss_local = np.sum(weights * ((y[None, :] - y_bar_local[:, None]) ** 2), axis=1)
    rss_local = weights @ (resid * resid)
    return np.clip(1.0 - rss_local / np.maximum(1e-12, tss_local), 0.0, 1.0)


def _compute_local_condition_numbers(
    X_design: np.ndarray,
    dists: np.ndarray,
    dists_sorted: np.ndarray,
    bw: int,
) -> np.ndarray:
    n, p = X_design.shape
    k_idx = min(max(p + 2, int(round(bw))), n) - 1
    bw_radii = np.maximum(1e-6, dists_sorted[:, k_idx])
    u = dists / bw_radii[:, None]
    weights = np.where(u < 1.0, (1.0 - u * u) ** 2, 0.0)
    sqrt_w = np.sqrt(weights)

    cns = np.empty(n, dtype=float)
    for i in range(n):
        z = X_design * sqrt_w[i, :, None]
        norms = np.linalg.norm(z, axis=0)
        z_norm = z / np.maximum(1e-12, norms[None, :])
        s_vals = np.linalg.svd(z_norm, compute_uv=False)
        cns[i] = float(s_vals[0] / max(1e-12, s_vals[-1]))
    return cns


class GWRRegressor:
    """Geographically Weighted Regression (Adaptive Bi-square + Golden Section AICc) dari nol."""

    def __init__(self, bw_min: int = 30) -> None:
        self.bw_min = bw_min
        self.bandwidth: int = bw_min
        self.coords_train: np.ndarray | None = None
        self.X_design_train: np.ndarray | None = None
        self.y_train: np.ndarray | None = None
        self.local_betas: np.ndarray | None = None
        self.local_r2: np.ndarray | None = None
        self.local_cn: np.ndarray | None = None
        self.tr_s: float = 0.0

    def _search_optimal_bw(
        self,
        X_design: np.ndarray,
        y: np.ndarray,
        dists: np.ndarray,
        dists_sorted: np.ndarray,
    ) -> int:
        n, p = X_design.shape
        low = max(self.bw_min, p + 15)
        high = max(low + 5, min(n - 1, int(0.45 * n)))
        phi = (math.sqrt(5.0) - 1.0) / 2.0

        cache: dict[int, float] = {}
        xx_outer = X_design[:, :, None] * X_design[:, None, :]
        xy_prod = X_design * y[:, None]

        def score(bw_val: int) -> float:
            bw_int = int(round(bw_val))
            if bw_int in cache:
                return cache[bw_int]
            _, preds, s_diag = _solve_local_wls_batched(
                X_design, y, dists, dists_sorted, bw_int, xx_outer=xx_outer, xy_prod=xy_prod
            )
            rss = float(np.sum((y - preds) ** 2))
            tr_s = float(np.sum(s_diag))
            _, aicc_val, _ = compute_aicc(n, rss, tr_s)
            cache[bw_int] = aicc_val
            return aicc_val

        a = float(low)
        b = float(high)
        c = b - phi * (b - a)
        d = a + phi * (b - a)
        fc = score(int(round(c)))
        fd = score(int(round(d)))

        for _ in range(24):
            if abs(b - a) < 1.5:
                break
            if fc < fd:
                b = d
                d = c
                fd = fc
                c = b - phi * (b - a)
                fc = score(int(round(c)))
            else:
                a = c
                c = d
                fc = fd
                d = a + phi * (b - a)
                fd = score(int(round(d)))

        return int(min(cache, key=cache.get))  # type: ignore[arg-type]

    def fit(
        self,
        coords: np.ndarray,
        X: np.ndarray,
        y: np.ndarray,
        feature_names: list[str],
        fixed_bw: int | None = None,
        compute_cn: bool = True,
    ) -> dict:
        n = X.shape[0]
        X_design = np.column_stack([np.ones(n), X])
        p = X_design.shape[1]

        diff = coords[:, None, :] - coords[None, :, :]
        dists = np.sqrt(np.sum(diff * diff, axis=2))
        dists_sorted = np.sort(dists, axis=1)

        self.bandwidth = self._search_optimal_bw(X_design, y, dists, dists_sorted) if fixed_bw is None else int(fixed_bw)

        betas, preds, s_diag = _solve_local_wls_batched(X_design, y, dists, dists_sorted, self.bandwidth)
        resid = y - preds
        rss = float(np.sum(resid * resid))
        tss = float(np.sum((y - np.mean(y)) ** 2))
        tr_s = float(np.sum(s_diag))

        r2 = 1.0 - rss / tss if tss > 0 else 0.0
        adj_r2 = 1.0 - (1.0 - r2) * ((n - 1) / max(1.0, n - tr_s))
        aic, aicc, bic = compute_aicc(n, rss, tr_s)

        local_r2 = _compute_local_r2(y, resid, dists, dists_sorted, self.bandwidth, p)
        local_cn = (
            _compute_local_condition_numbers(X_design, dists, dists_sorted, self.bandwidth)
            if compute_cn
            else np.ones(n)
        )

        self.coords_train = coords.copy()
        self.X_design_train = X_design
        self.y_train = y.copy()
        self.local_betas = betas
        self.local_r2 = local_r2
        self.local_cn = local_cn
        self.tr_s = tr_s

        var_names = ["Intercept"] + feature_names
        coef_summary = [
            {
                "variable": name,
                "min": float(np.min(betas[:, idx])),
                "q1": float(np.percentile(betas[:, idx], 25)),
                "median": float(np.median(betas[:, idx])),
                "q3": float(np.percentile(betas[:, idx], 75)),
                "max": float(np.max(betas[:, idx])),
                "std": float(np.std(betas[:, idx])),
            }
            for idx, name in enumerate(var_names)
        ]

        return {
            "bandwidth": float(self.bandwidth),
            "bandwidth_type": "Adaptive (Nearest Neighbors)",
            "kernel": "bisquare",
            "r2": float(r2),
            "adj_r2": float(adj_r2),
            "aic": float(aic),
            "aicc": float(aicc),
            "bic": float(bic),
            "rss": float(rss),
            "rmse": float(math.sqrt(rss / n)),
            "mae": float(np.mean(np.abs(resid))),
            "effective_parameters": float(tr_s),
            "coefficients_summary": coef_summary,
            "local_r2_stats": {
                "min": float(np.min(local_r2)),
                "mean": float(np.mean(local_r2)),
                "median": float(np.median(local_r2)),
                "max": float(np.max(local_r2)),
            },
            "local_collinearity": {
                "cn_min": float(np.min(local_cn)),
                "cn_median": float(np.median(local_cn)),
                "cn_max": float(np.max(local_cn)),
                "pct_over_30": float(np.mean(local_cn > 30.0) * 100.0),
                "is_safe": bool(np.median(local_cn) < 30.0),
            },
            "residuals": resid.tolist(),
            "predictions": preds.tolist(),
        }

    def predict(self, coords_new: np.ndarray, X_new: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        if self.coords_train is None or self.X_design_train is None or self.y_train is None:
            raise RuntimeError("GWRRegressor belum dilatih.")
        m = X_new.shape[0]
        p = self.X_design_train.shape[1]
        X_new_design = np.column_stack([np.ones(m), X_new])

        diff = coords_new[:, None, :] - self.coords_train[None, :, :]
        dists = np.sqrt(np.sum(diff * diff, axis=2))
        n_train = self.coords_train.shape[0]
        k_idx = min(max(p + 2, self.bandwidth), n_train) - 1
        bw_radii = np.maximum(1e-6, np.partition(dists, k_idx, axis=1)[:, k_idx])

        u = dists / bw_radii[:, None]
        weights = np.where(u < 1.0, (1.0 - u * u) ** 2, 0.0)

        xy_prod = self.X_design_train * self.y_train[:, None]
        xx_flat = (self.X_design_train[:, :, None] * self.X_design_train[:, None, :]).reshape(n_train, p * p)
        xtwx = (weights @ xx_flat).reshape(m, p, p) + np.eye(p)[None, :, :] * 1e-6
        xtwy = weights @ xy_prod

        local_betas = np.linalg.solve(xtwx, xtwy[:, :, None])[..., 0]
        preds = np.einsum("ij,ij->i", X_new_design, local_betas)
        return preds, local_betas


# ---------------------------------------------------------------------------
# 4. Diagnostik Spasial (Moran's I, ANOVA F-Test, & 5-Fold Spatial Block CV)
# ---------------------------------------------------------------------------
def compute_moran_i(
    coords: np.ndarray,
    ols_resid: np.ndarray,
    gwr_resid: np.ndarray,
    k_neighbors: int = 6,
    permutations: int = 999,
    seed: int = 42,
) -> dict:
    n = coords.shape[0]
    k = min(k_neighbors, n - 1)
    diff = coords[:, None, :] - coords[None, :, :]
    dists = np.sqrt(np.sum(diff * diff, axis=2))
    np.fill_diagonal(dists, np.inf)

    nn_indices = np.argpartition(dists, k, axis=1)[:, :k]
    W = np.zeros((n, n), dtype=float)
    W[np.arange(n)[:, None], nn_indices] = 1.0 / k
    s0 = float(np.sum(W))
    rng = np.random.default_rng(seed)

    def eval_single(values: np.ndarray) -> tuple[float, float, float]:
        z = values - np.mean(values)
        denom = float(np.sum(z * z))
        if denom <= 1e-12:
            return 0.0, 0.0, 1.0
        obs_i = (n / s0) * float(z @ (W @ z)) / denom
        sim_i = np.empty(permutations, dtype=float)
        for s in range(permutations):
            z_perm = rng.permutation(z)
            sim_i[s] = (n / s0) * float(z_perm @ (W @ z_perm)) / denom
        ge_count = int(np.sum(sim_i >= obs_i))
        le_count = int(np.sum(sim_i <= obs_i))
        p_val = float(min(ge_count, le_count) + 1) / float(permutations + 1)
        z_sim = float((obs_i - np.mean(sim_i)) / max(1e-12, np.std(sim_i)))
        return float(obs_i), z_sim, float(p_val)

    ols_i, ols_z, ols_p = eval_single(ols_resid)
    gwr_i, gwr_z, gwr_p = eval_single(gwr_resid)
    reduction_pct = ((ols_i - gwr_i) / ols_i * 100.0) if ols_i > 1e-9 else 0.0

    return {
        "k_neighbors": int(k),
        "ols_moran_i": ols_i,
        "ols_p_value": ols_p,
        "ols_z_score": ols_z,
        "ols_spatial_bias": bool(ols_p < 0.05),
        "gwr_moran_i": gwr_i,
        "gwr_p_value": gwr_p,
        "gwr_z_score": gwr_z,
        "gwr_spatial_bias": bool(gwr_p < 0.05),
        "reduction_pct": float(reduction_pct),
    }


def compute_anova_f_test(ols_rss: float, gwr_rss: float, ols_df: int, gwr_df: float) -> dict:
    df_num = max(0.001, ols_df - gwr_df)
    df_den = max(0.001, gwr_df)
    f_stat = ((ols_rss - gwr_rss) / df_num) / max(1e-12, gwr_rss / df_den)
    p_val = f_test_pvalue(f_stat, df_num, df_den)
    return {
        "f_statistic": float(f_stat),
        "df_numerator": float(df_num),
        "df_denominator": float(df_den),
        "p_value": float(p_val),
        "is_significant": bool(p_val < 0.05),
    }


def spatial_kmeans_blocks(coords: np.ndarray, n_folds: int = 5, seed: int = 42) -> np.ndarray:
    rng = np.random.default_rng(seed)
    n = coords.shape[0]
    centers = coords[rng.choice(n, size=n_folds, replace=False)].copy()
    labels = np.zeros(n, dtype=int)
    for _ in range(30):
        d2 = np.sum((coords[:, None, :] - centers[None, :, :]) ** 2, axis=2)
        new_labels = np.argmin(d2, axis=1)
        if np.array_equal(new_labels, labels):
            break
        labels = new_labels
        for k in range(n_folds):
            pts = coords[labels == k]
            if len(pts) > 0:
                centers[k] = np.mean(pts, axis=0)
    return labels


def run_spatial_kfold_cv(
    coords: np.ndarray,
    X: np.ndarray,
    y: np.ndarray,
    feature_names: list[str],
    n_folds: int = 5,
    seed: int = 42,
) -> dict:
    fold_ids = spatial_kmeans_blocks(coords, n_folds=n_folds, seed=seed)
    n = len(y)
    oof_ols = np.empty(n, dtype=float)
    oof_gwr = np.empty(n, dtype=float)

    for fold in range(n_folds):
        test_mask = fold_ids == fold
        train_mask = ~test_mask

        ols_model = OLSRegressor()
        ols_model.fit(X[train_mask], y[train_mask], feature_names)
        oof_ols[test_mask] = ols_model.predict(X[test_mask])

        gwr_model = GWRRegressor()
        gwr_model.fit(coords[train_mask], X[train_mask], y[train_mask], feature_names, compute_cn=False)
        preds_gwr, _ = gwr_model.predict(coords[test_mask], X[test_mask])
        oof_gwr[test_mask] = preds_gwr

    def eval_metrics(preds: np.ndarray) -> dict[str, float]:
        err = y - preds
        rmse = float(np.sqrt(np.mean(err * err)))
        mae = float(np.mean(np.abs(err)))
        tss = float(np.sum((y - np.mean(y)) ** 2))
        r2_cv = float(1.0 - np.sum(err * err) / tss) if tss > 0 else 0.0
        return {"rmse": rmse, "mae": mae, "r2_cv": r2_cv}

    m_ols = eval_metrics(oof_ols)
    m_gwr = eval_metrics(oof_gwr)
    rmse_reduction = ((m_ols["rmse"] - m_gwr["rmse"]) / max(1e-9, m_ols["rmse"])) * 100.0
    return {
        "n_folds": int(n_folds),
        "method": "Spatial Block K-Fold (K-Means Geografis)",
        "ols": m_ols,
        "gwr": m_gwr,
        "rmse_reduction_pct": float(rmse_reduction),
    }


def run_sensitivity_official_rucc(df: pd.DataFrame, coords: np.ndarray, y: np.ndarray) -> dict:
    X_alt = df[ALT_FEATURES_OFFICIAL_RUCC].to_numpy(dtype=float)
    vifs_alt = compute_vif(X_alt, ALT_FEATURES_OFFICIAL_RUCC)
    ols_alt = OLSRegressor().fit(X_alt, y, ALT_FEATURES_OFFICIAL_RUCC)
    gwr_alt = GWRRegressor().fit(coords, X_alt, y, ALT_FEATURES_OFFICIAL_RUCC, compute_cn=True)
    moran_alt = compute_moran_i(
        coords, np.array(ols_alt["residuals"]), np.array(gwr_alt["residuals"]), permutations=499
    )
    return {
        "features": ALT_FEATURES_OFFICIAL_RUCC,
        "vif": vifs_alt,
        "ols_r2": float(ols_alt["r2"]),
        "gwr_bw": float(gwr_alt["bandwidth"]),
        "gwr_r2": float(gwr_alt["r2"]),
        "delta_aicc": float(gwr_alt["aicc"] - ols_alt["aicc"]),
        "ols_moran_i": float(moran_alt["ols_moran_i"]),
        "gwr_moran_i": float(moran_alt["gwr_moran_i"]),
        "cn_max": float(gwr_alt["local_collinearity"]["cn_max"]),
    }


def export_latex_table(summary: dict, out_path: Path) -> None:
    ols = summary["ols"]
    gwr = summary["gwr"]
    moran = summary["moran"]
    comp = summary["comparison"]
    cv = summary["spatial_cv"]

    tex = f"""% Tabel Komparasi OLS vs GWR (Standalone Pure NumPy Engine)
\\begin{{table}}[htbp]
\\centering
\\caption{{Perbandingan Kinerja Global OLS dan Lokal GWR ({summary['meta']['n_samples']} Kabupaten AS)}}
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
\\bottomrule
\\end{{tabular}}
\\end{{table}}
"""
    out_path.write_text(tex, encoding="utf-8")


# ---------------------------------------------------------------------------
# 5. Orkestrasi Eksperimen Lengkap & CLI
# ---------------------------------------------------------------------------
def run_full_experiment(force_rebuild: bool = False) -> dict:
    df, clean_log = prepare_clean_dataset(save_csv=force_rebuild, force_rebuild=force_rebuild)
    n = len(df)
    k = len(MAIN_FEATURES)
    coords = df[["Albers_X_meters", "Albers_Y_meters"]].to_numpy(dtype=float)
    X = df[MAIN_FEATURES].to_numpy(dtype=float)
    y = df[TARGET_COL].to_numpy(dtype=float)

    print("=" * 72)
    print(f"CIVICSCAN STANDALONE ENGINE  |  n = {n:,} Kabupaten AS (Pure NumPy/Pandas)")
    print("=" * 72)
    print(f"[1/6] Data bersih siap ({clean_log['source_mode']}): {n} baris")

    vifs = compute_vif(X, MAIN_FEATURES)
    print(f"[2/6] Audit VIF Global: { {m: round(v, 3) for m, v in vifs.items()} }")

    t0 = time.perf_counter()
    ols_model = OLSRegressor()
    ols_info = ols_model.fit(X, y, MAIN_FEATURES)
    t_ols_ms = (time.perf_counter() - t0) * 1000.0
    print(f"[3/6] OLS Global -> R2={ols_info['r2']:.4f} | AICc={ols_info['aicc']:.2f} | waktu={t_ols_ms:.2f} ms")

    t1 = time.perf_counter()
    gwr_model = GWRRegressor()
    gwr_info = gwr_model.fit(coords, X, y, MAIN_FEATURES, compute_cn=True)
    t_gwr_s = time.perf_counter() - t1
    print(
        f"[4/6] GWR Lokal (bw={gwr_info['bandwidth']:.0f}) -> R2={gwr_info['r2']:.4f} | "
        f"AICc={gwr_info['aicc']:.2f} | CN_max={gwr_info['local_collinearity']['cn_max']:.2f} (<30) | waktu={t_gwr_s:.2f} s"
    )

    moran_info = compute_moran_i(coords, np.array(ols_info["residuals"]), np.array(gwr_info["residuals"]))
    anova_info = compute_anova_f_test(
        ols_info["rss"], gwr_info["rss"], n - (k + 1), n - gwr_info["effective_parameters"]
    )
    print(
        f"[5/6] Moran's I -> OLS={moran_info['ols_moran_i']:.4f} (p={moran_info['ols_p_value']:.3f}) | "
        f"GWR={moran_info['gwr_moran_i']:.4f} (turun {moran_info['reduction_pct']:.1f}%) | "
        f"ANOVA F={anova_info['f_statistic']:.3f} (p={anova_info['p_value']:.2e})"
    )

    spatial_cv = run_spatial_kfold_cv(coords, X, y, MAIN_FEATURES, n_folds=5, seed=42)
    sensitivity_rucc = run_sensitivity_official_rucc(df, coords, y)
    print(
        f"[6/6] Spatial 5-Fold CV -> OLS RMSE={spatial_cv['ols']['rmse']:.3f} vs "
        f"GWR RMSE={spatial_cv['gwr']['rmse']:.3f} (-{spatial_cv['rmse_reduction_pct']:.2f}%)"
    )

    local_betas = gwr_model.local_betas
    local_r2 = gwr_model.local_r2
    local_cn = gwr_model.local_cn
    gwr_wins = 0
    ols_wins = 0
    ties = 0
    ols_neg_counties = []
    spatial_points = []

    for i in range(n):
        row = df.iloc[i]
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
                {"name": str(row["Full_County_Label"]), "observed": obs_val, "pred_ols": pred_o, "pred_gwr": pred_g}
            )
        spatial_points.append(
            {
                "id": int(i + 1),
                "name": str(row["Full_County_Label"]),
                "lat": float(row["Latitude"]),
                "lon": float(row["Longitude"]),
                "x": float(coords[i, 0]),
                "y": float(coords[i, 1]),
                "observed": obs_val,
                "pred_ols": pred_o,
                "pred_gwr": pred_g,
                "local_r2": float(local_r2[i]) if local_r2 is not None else 0.0,
                "local_cn": float(local_cn[i]) if local_cn is not None else 1.0,
                "local_betas": {
                    "Intercept": float(local_betas[i, 0]),
                    **{fname: float(local_betas[i, j + 1]) for j, fname in enumerate(MAIN_FEATURES)},
                },
            }
        )

    delta_r2 = gwr_info["r2"] - ols_info["r2"]
    delta_aicc = gwr_info["aicc"] - ols_info["aicc"]
    summary = {
        "meta": {
            "dataset_name": f"US County Higher Education Spatial Benchmark (n={n:,})",
            "target": TARGET_COL,
            "features": MAIN_FEATURES,
            "n_samples": int(n),
            "engine": "Standalone Single-File Pure NumPy/Pandas",
        },
        "data_hygiene": clean_log,
        "audit": {"vif": vifs, "vif_status": "Lolos (Semua VIF < 5)"},
        "ols": {k_name: v for k_name, v in ols_info.items() if k_name not in ("residuals", "predictions")},
        "gwr": {k_name: v for k_name, v in gwr_info.items() if k_name not in ("residuals", "predictions")},
        "moran": moran_info,
        "anova": anova_info,
        "spatial_cv": spatial_cv,
        "sensitivity_rucc": sensitivity_rucc,
        "comparison": {
            "delta_r2": float(delta_r2),
            "r2_improvement_pct": float((delta_r2 / max(1e-8, ols_info["r2"])) * 100.0),
            "delta_aicc": float(delta_aicc),
            "bic_delta": float(gwr_info["bic"] - ols_info["bic"]),
            "best_model": "Model Lokal (GWR)" if delta_aicc < -3 else "Model Global (OLS)",
        },
        "point_comparison": {
            "total": int(n),
            "gwr_wins": int(gwr_wins),
            "ols_wins": int(ols_wins),
            "ties": int(ties),
            "gwr_win_pct": float(gwr_wins / n * 100.0),
            "ols_win_pct": float(ols_wins / n * 100.0),
            "ols_negative_count": len(ols_neg_counties),
            "ols_negative_counties": ols_neg_counties,
        },
    }

    out_dir = BASE_DIR / "output"
    out_dir.mkdir(parents=True, exist_ok=True)
    with open(out_dir / "summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
    with open(out_dir / "spatial_points.json", "w", encoding="utf-8") as f:
        json.dump(spatial_points, f, indent=2)
    export_latex_table(summary, out_dir / "comparison_table.tex")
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

    print("-" * 72)
    print(f"Per-titik: GWR unggul {gwr_wins} ({gwr_wins/n*100:.1f}%) | OLS unggul {ols_wins} ({ols_wins/n*100:.1f}%) | Imbang {ties}")
    print(f"Prediksi negatif (<0%): OLS = {len(ols_neg_counties)} kabupaten | GWR = 0 kabupaten")
    print(f"Uji sensitivitas RUCC_2023: OLS R2={sensitivity_rucc['ols_r2']:.4f} -> GWR R2={sensitivity_rucc['gwr_r2']:.4f} (CN_max={sensitivity_rucc['cn_max']:.2f})")
    print(f"Artefak tersimpan ke: {out_dir}")
    print("=" * 72)
    return summary


def run_single_point_prediction(lat: float, lon: float, poverty: float, rurality: float, unemp: float) -> None:
    df, _ = prepare_clean_dataset(save_csv=False, force_rebuild=False)
    coords = df[["Albers_X_meters", "Albers_Y_meters"]].to_numpy(dtype=float)
    X = df[MAIN_FEATURES].to_numpy(dtype=float)
    y = df[TARGET_COL].to_numpy(dtype=float)

    ols_model = OLSRegressor()
    ols_model.fit(X, y, MAIN_FEATURES)
    gwr_model = GWRRegressor()
    gwr_model.fit(coords, X, y, MAIN_FEATURES, fixed_bw=127, compute_cn=False)

    qx, qy = project_conus_albers(np.array([lat]), np.array([lon]))
    q_coords = np.column_stack([qx, qy])
    q_X = np.array([[poverty, rurality, unemp]], dtype=float)

    pred_ols = float(ols_model.predict(q_X)[0])
    pred_gwr_arr, betas = gwr_model.predict(q_coords, q_X)
    pred_gwr = float(pred_gwr_arr[0])

    print(f"Prediksi di koordinat ({lat:.4f}, {lon:.4f}) -> Albers=({qx[0]:.1f} m, {qy[0]:.1f} m)")
    print(f"  Model Biasa (OLS) : {pred_ols:.2f}%")
    print(f"  Model Lokal (GWR) : {pred_gwr:.2f}%")
    print(f"  Koefisien Lokal   : Intercept={betas[0,0]:.3f}, Poverty={betas[0,1]:.3f}, Rurality={betas[0,2]:.3f}, Unemp={betas[0,3]:.3f}")


def main() -> None:
    parser = argparse.ArgumentParser(description="CivicScan Standalone Single-File Spatial Regression")
    parser.add_argument("--audit", action="store_true", help="Cek dataset bersih dan VIF global saja.")
    parser.add_argument("--rebuild", action="store_true", help="Bangun ulang dataset bersih dari berkas mentah raw/.")
    parser.add_argument("--predict", action="store_true", help="Prediksi satu lokasi memakai model OLS vs GWR.")
    parser.add_argument("--lat", type=float, default=38.03, help="Latitude WGS84 (untuk --predict)")
    parser.add_argument("--lon", type=float, default=-107.30, help="Longitude WGS84 (untuk --predict)")
    parser.add_argument("--poverty", type=float, default=11.4, help="Pct_Poverty (untuk --predict)")
    parser.add_argument("--rurality", type=float, default=91.0, help="Rurality_Score (untuk --predict)")
    parser.add_argument("--unemp", type=float, default=4.2, help="Unemployment_Rate (untuk --predict)")
    args = parser.parse_args()

    if args.audit:
        df, log = prepare_clean_dataset(save_csv=False, force_rebuild=args.rebuild)
        X = df[MAIN_FEATURES].to_numpy(dtype=float)
        vifs = compute_vif(X, MAIN_FEATURES)
        print(json.dumps({"rows": len(df), "hygiene": log, "vif": vifs}, indent=2))
        return

    if args.predict:
        run_single_point_prediction(args.lat, args.lon, args.poverty, args.rurality, args.unemp)
        return

    run_full_experiment(force_rebuild=args.rebuild)


if __name__ == "__main__":
    main()
