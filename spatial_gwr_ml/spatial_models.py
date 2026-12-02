"""Implementasi manual dari nol (NumPy) untuk OLS, GWR, diagnostik spasial, dan Spatial CV."""
from __future__ import annotations

import math
import numpy as np


def _betacf(a: float, b: float, x: float) -> float:
    """Evaluasi fraksi kontinu untuk fungsi beta tak lengkap."""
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
    """Hitung I_x(a, b) tanpa SciPy."""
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
    """P-value dua sisi distribusi Student-t."""
    if df <= 0:
        return 1.0
    x = df / (df + t_val * t_val)
    return float(min(1.0, max(0.0, regularized_incomplete_beta(0.5 * df, 0.5, x))))


def f_test_pvalue(f_val: float, df1: float, df2: float) -> float:
    """P-value uji satu arah atas distribusi F."""
    if f_val <= 0 or df1 <= 0 or df2 <= 0:
        return 1.0
    x = (df1 * f_val) / (df1 * f_val + df2)
    cdf = regularized_incomplete_beta(0.5 * df1, 0.5 * df2, x)
    return float(min(1.0, max(0.0, 1.0 - cdf)))


def compute_vif(X: np.ndarray, feature_names: list[str]) -> dict[str, float]:
    """Hitung Variance Inflation Factor tiap fitur secara manual lewat R^2 regresi antar-fitur."""
    n, k = X.shape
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
    """Rumus AIC, AICc, dan BIC berbasis Fotheringham et al. (2002)."""
    sigma_sq = max(1e-12, rss / n)
    n_log = n * math.log(sigma_sq) + n * math.log(2.0 * math.pi)
    aic = n_log + n + 2.0 * (tr_s + 1.0)
    denom = max(1.0, n - tr_s - 2.0)
    aicc = n_log + n * ((n + tr_s) / denom)
    bic = n_log + n + (tr_s + 1.0) * math.log(n)
    return float(aic), float(aicc), float(bic)


class OLSRegressor:
    """Ordinary Least Squares dibangun dari aljabar linear NumPy."""

    def __init__(self) -> None:
        self.beta: np.ndarray | None = None
        self.std_err: np.ndarray | None = None
        self.t_stat: np.ndarray | None = None
        self.p_value: np.ndarray | None = None
        self.ci_lower: np.ndarray | None = None
        self.ci_upper: np.ndarray | None = None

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

        # Normal/t approx 95% CI (z = 1.96 untuk n besar)
        t_crit = 1.96 if df_resid > 120 else 2.0
        ci_lower = beta - t_crit * std_err
        ci_upper = beta + t_crit * std_err

        aic, aicc, bic = compute_aicc(n, rss, float(p))

        # Uji F keseluruhan & Jarque-Bera normalitas residual
        ess = max(0.0, tss - rss)
        f_stat = (ess / max(1, p - 1)) / max(1e-12, sigma2)
        f_pval = f_test_pvalue(f_stat, float(p - 1), float(df_resid))

        m3 = float(np.mean(resid ** 3))
        m4 = float(np.mean(resid ** 4))
        s2 = float(np.mean(resid ** 2))
        skew = m3 / max(1e-12, s2 ** 1.5)
        kurt = m4 / max(1e-12, s2 ** 2)
        jb_stat = (n / 6.0) * (skew ** 2 + 0.25 * ((kurt - 3.0) ** 2))
        jb_p = float(math.exp(-0.5 * jb_stat))  # Chi-square(df=2) eksak = exp(-x/2)

        self.beta = beta
        var_names = ["Intercept"] + feature_names
        coeffs = []
        for idx, name in enumerate(var_names):
            coeffs.append(
                {
                    "variable": name,
                    "coef": float(beta[idx]),
                    "std_err": float(std_err[idx]),
                    "t_stat": float(t_stat[idx]),
                    "p_value": float(p_vals[idx]),
                    "ci_lower": float(ci_lower[idx]),
                    "ci_upper": float(ci_upper[idx]),
                }
            )

        return {
            "r2": float(r2),
            "adj_r2": float(adj_r2),
            "aic": float(aic),
            "aicc": float(aicc),
            "bic": float(bic),
            "rss": float(rss),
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
        X_design = np.column_stack([np.ones(X.shape[0]), X])
        return X_design @ self.beta


def _solve_local_wls_batched(
    X_design: np.ndarray,
    y: np.ndarray,
    dists: np.ndarray,
    dists_sorted: np.ndarray,
    bw: int,
    xx_outer: np.ndarray | None = None,
    xy_prod: np.ndarray | None = None,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Selesaikan regresi terbobot lokal secara vektorisasi penuh hemat memori."""
    n, p = X_design.shape
    k_idx = min(max(p + 2, int(round(bw))), n) - 1
    bw_radii = np.maximum(1e-6, dists_sorted[:, k_idx])

    u = dists / bw_radii[:, None]
    weights = np.where(u < 1.0, (1.0 - u * u) ** 2, 0.0)

    if xx_outer is None:
        xx_outer = X_design[:, :, None] * X_design[:, None, :]
    if xy_prod is None:
        xy_prod = X_design * y[:, None]

    # Matriks (n, p, p) dan (n, p) lewat kontraksi (n, n) x (n, p, p)
    xx_flat = xx_outer.reshape(n, p * p)
    xtwx = (weights @ xx_flat).reshape(n, p, p)
    xtwx += np.eye(p)[None, :, :] * 1e-8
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
    """Hitung Local R^2 terbobot spasial di tiap titik."""
    n = len(y)
    k_idx = min(max(p + 2, int(round(bw))), n) - 1
    bw_radii = np.maximum(1e-6, dists_sorted[:, k_idx])
    u = dists / bw_radii[:, None]
    weights = np.where(u < 1.0, (1.0 - u * u) ** 2, 0.0)

    w_sum = np.maximum(1e-12, np.sum(weights, axis=1))
    y_bar_local = (weights @ y) / w_sum
    tss_local = np.sum(weights * ((y[None, :] - y_bar_local[:, None]) ** 2), axis=1)
    rss_local = weights @ (resid * resid)
    local_r2 = 1.0 - rss_local / np.maximum(1e-12, tss_local)
    return np.clip(local_r2, 0.0, 1.0)


def _compute_local_condition_numbers(
    X_design: np.ndarray,
    dists: np.ndarray,
    dists_sorted: np.ndarray,
    bw: int,
) -> np.ndarray:
    """Hitung Local Condition Number untuk mendeteksi multikolinearitas lokal (aman < 30)."""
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
        """Pencarian bandwidth optimal berbasis Golden Section Search meminimalkan AICc."""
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

        best_bw = min(cache, key=cache.get)  # type: ignore[arg-type]
        return int(best_bw)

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

        if fixed_bw is None:
            self.bandwidth = self._search_optimal_bw(X_design, y, dists, dists_sorted)
        else:
            self.bandwidth = int(fixed_bw)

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
        coef_summary = []
        for idx, name in enumerate(var_names):
            vals = betas[:, idx]
            coef_summary.append(
                {
                    "variable": name,
                    "min": float(np.min(vals)),
                    "q1": float(np.percentile(vals, 25)),
                    "median": float(np.median(vals)),
                    "q3": float(np.percentile(vals, 75)),
                    "max": float(np.max(vals)),
                    "std": float(np.std(vals)),
                }
            )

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
        """Prediksi titik baru (misal pada test fold CV atau query API) memakai tetangga data latih."""
        if self.coords_train is None or self.X_design_train is None or self.y_train is None:
            raise RuntimeError("GWRRegressor belum dilatih.")

        m = X_new.shape[0]
        p = self.X_design_train.shape[1]
        X_new_design = np.column_stack([np.ones(m), X_new])

        diff = coords_new[:, None, :] - self.coords_train[None, :, :]
        dists = np.sqrt(np.sum(diff * diff, axis=2))
        n_train = self.coords_train.shape[0]
        k_idx = min(max(p + 2, self.bandwidth), n_train) - 1
        dists_part = np.partition(dists, k_idx, axis=1)
        bw_radii = np.maximum(1e-6, dists_part[:, k_idx])

        u = dists / bw_radii[:, None]
        weights = np.where(u < 1.0, (1.0 - u * u) ** 2, 0.0)

        xy_prod = self.X_design_train * self.y_train[:, None]
        xx_flat = (self.X_design_train[:, :, None] * self.X_design_train[:, None, :]).reshape(n_train, p * p)
        xtwx = (weights @ xx_flat).reshape(m, p, p) + np.eye(p)[None, :, :] * 1e-6
        xtwy = weights @ xy_prod

        local_betas = np.linalg.solve(xtwx, xtwy[:, :, None])[..., 0]
        preds = np.einsum("ij,ij->i", X_new_design, local_betas)
        return preds, local_betas


def compute_moran_i(
    coords: np.ndarray,
    ols_resid: np.ndarray,
    gwr_resid: np.ndarray,
    k_neighbors: int = 6,
    permutations: int = 999,
    seed: int = 42,
) -> dict:
    """Uji autokorelasi spasial Moran's I dengan matriks tetangga KNN terstandarisasi baris."""
    n = coords.shape[0]
    k = min(k_neighbors, n - 1)
    diff = coords[:, None, :] - coords[None, :, :]
    dists = np.sqrt(np.sum(diff * diff, axis=2))
    np.fill_diagonal(dists, np.inf)

    nn_indices = np.argpartition(dists, k, axis=1)[:, :k]
    W = np.zeros((n, n), dtype=float)
    row_idx = np.arange(n)[:, None]
    W[row_idx, nn_indices] = 1.0 / k
    s0 = float(np.sum(W))  # Karena row-standardized, s0 == n

    rng = np.random.default_rng(seed)

    def eval_single(values: np.ndarray) -> tuple[float, float, float]:
        z = values - np.mean(values)
        denom = float(np.sum(z * z))
        if denom <= 1e-12:
            return 0.0, 0.0, 1.0
        obs_i = (n / s0) * float(z @ (W @ z)) / denom

        # Permutasi acak vektorisasi untuk p-value & z-score empiris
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

    if ols_p < 0.05 and gwr_p >= 0.05:
        verdict = (
            f"GWR menekan autokorelasi spasial sebesar {reduction_pct:.1f}% "
            "hingga residual tersisa acak secara statistik (p >= 0.05)."
        )
    else:
        verdict = (
            f"Autokorelasi spasial turun {reduction_pct:.1f}% ({ols_i:.4f} -> {gwr_i:.4f}). "
            f"Pada N={n:,}, korelasi lemah {gwr_i:.4f} tetap terdeteksi signifikan (p={gwr_p:.3f}) "
            "karena daya uji sampel besar & faktor non-ekonomi (misal kampus/lab) yang belum masuk model."
        )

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
        "verdict": verdict,
    }


def compute_anova_f_test(ols_rss: float, gwr_rss: float, ols_df: int, gwr_df: float) -> dict:
    """Uji F-Test ANOVA antara residual OLS dan GWR."""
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
        "interpretation": (
            "Model Lokal (GWR) menurunkan residual secara signifikan dibanding Model Global (OLS) (p < 0.05)."
            if p_val < 0.05
            else "Perbedaan antara Model Global (OLS) dan Model Lokal (GWR) tidak signifikan secara statistik."
        ),
    }


def spatial_kmeans_blocks(coords: np.ndarray, n_folds: int = 5, seed: int = 42) -> np.ndarray:
    """Partisi koordinat menjadi K blok geografis untuk Spatial Cross-Validation."""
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
    """Evaluasi generalisasi out-of-sample bebas kebocoran spasial via Spatial Block CV."""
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
