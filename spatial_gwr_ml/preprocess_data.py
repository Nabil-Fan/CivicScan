"""Pemrosesan data sensus AS (ACS 2022) dan klasifikasi pedesaan USDA (RUCC 2023)."""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import pandas as pd


EXCLUDED_TERRITORIES = {"AK", "HI", "PR", "GU", "VI", "MP", "AS"}
MIN_ADULT_POP = 200  # Hindari kabupaten mikroskopik ber-margin-of-error tinggi (misal Loving County, TX)

REGION_LABELS_ID = {
    "Urban": "Metropolitan (Urban)",
    "Suburban": "Sub-Urban",
    "Mixed": "Transisi (Mixed)",
    "Rural": "Pedesaan (Rural)",
    "Very Rural": "Pelosok (Very Rural)",
}


def resolve_data_dir(base_dir: Path | None = None) -> Path:
    """Cari folder data di dalam paket ini dulu, lalu fallback ke parent repo."""
    here = base_dir or Path(__file__).resolve().parent
    local_data = here / "data"
    if (local_data / "raw").exists():
        return local_data
    parent_data = here.parent / "data"
    if parent_data.exists():
        return parent_data
    raise FileNotFoundError("Folder data tidak ditemukan di ./data maupun ../data.")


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
    data_dir: Path | None = None,
    min_adult_pop: int = MIN_ADULT_POP,
    save_csv: bool = True,
) -> tuple[pd.DataFrame, dict]:
    """Gabungkan berkas mentah ACS 2022 + RUCC 2023 + Gazetteer dan bersihkan outlier."""
    d_dir = resolve_data_dir(data_dir)
    raw_dir = d_dir / "raw"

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
    dropped_outliers = merged.loc[outliers_mask, ["FIPS_Code", "county_name", "state_abbr", "total_25_plus"]].to_dict(
        orient="records"
    )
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
        out_path = d_dir / "us_counties_education_2023.csv"
        clean_df.to_csv(out_path, index=False)

    audit_log = {
        "raw_education_rows": int(len(edu)),
        "joined_all_us_rows": int(before_territory),
        "contiguous_before_outlier_filter": int(before_outlier),
        "connecticut_planning_regions_dropped": 9,
        "min_adult_pop_threshold": int(min_adult_pop),
        "dropped_micro_outliers": dropped_outliers,
        "final_clean_rows": int(len(clean_df)),
    }
    return clean_df, audit_log


if __name__ == "__main__":
    df_out, log = prepare_clean_dataset()
    print(f"Dataset bersih tersimpan: {len(df_out)} baris | Outlier terbuang: {len(log['dropped_micro_outliers'])}")
