import unittest
from pipeline import SpatialRegressionEngine, DATA_DIR, RESULTS_DIR


class TestSpatialRegressionEngine(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dataset_path = DATA_DIR / "us_counties_education_2023.csv"
        cls.engine = SpatialRegressionEngine(data_path=cls.dataset_path)
        cls.summary = cls.engine.run_all()

    def test_audit_and_hygiene(self):
        info = self.summary["audit"]
        hygiene = self.summary["data_hygiene"]
        self.assertEqual(info["observations"], 3097)
        self.assertEqual(hygiene["final_clean_rows"], 3097)
        self.assertEqual(len(hygiene["dropped_micro_outliers"]), 3)
        self.assertEqual(info["target"], "Pct_Bachelor_Degree")
        self.assertEqual(info["features"], ["Pct_Poverty", "Rurality_Score", "Unemployment_Rate"])
        for _, vif in info["vif"].items():
            self.assertLess(vif, 5.0)

    def test_fit_ols(self):
        ols = self.summary["ols"]
        self.assertGreater(ols["r2"], 0.25)
        self.assertEqual(len(ols["coefficients"]), 4)
        # Seluruh koefisien prediktor harus bertanda negatif yang masuk akal secara kausal
        for c in ols["coefficients"]:
            if c["variable"] != "Intercept":
                self.assertLess(c["coef"], 0.0)
        self.assertEqual(len(ols["residuals"]), 3097)

    def test_fit_gwr_and_local_collinearity(self):
        gwr = self.summary["gwr"]
        self.assertGreater(gwr["r2"], 0.50)
        self.assertLess(gwr["aicc"], self.summary["ols"]["aicc"])
        self.assertGreater(gwr["bandwidth"], 0)
        self.assertIn("local_collinearity", gwr)
        self.assertTrue(gwr["local_collinearity"]["is_safe"])
        self.assertLess(gwr["local_collinearity"]["cn_max"], 30.0)

    def test_spatial_autocorrelation_and_anova(self):
        moran = self.summary["moran"]
        self.assertLess(moran["gwr_moran_i"], moran["ols_moran_i"])
        anova = self.summary["anova"]
        self.assertTrue(anova["is_significant"])

    def test_spatial_cv_and_sensitivity(self):
        cv = self.summary["spatial_cv"]
        self.assertEqual(cv["n_folds"], 5)
        self.assertLess(cv["gwr"]["rmse"], cv["ols"]["rmse"])
        self.assertLess(cv["gwr"]["mae"], cv["ols"]["mae"])

        sens = self.summary["sensitivity_rucc"]
        self.assertLess(sens["delta_aicc"], -500.0)
        self.assertGreater(sens["gwr_r2"], sens["ols_r2"])

    def test_artifacts_created(self):
        self.assertTrue((RESULTS_DIR / "summary.json").exists())
        self.assertTrue((RESULTS_DIR / "models_bundle.npz").exists())
        self.assertTrue((RESULTS_DIR / "spatial_points.json").exists())
        self.assertTrue((RESULTS_DIR / "comparison_table.tex").exists())


if __name__ == "__main__":
    unittest.main()
