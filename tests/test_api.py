import unittest
import json
from app import app
import pipeline as P


class TestAppAPI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        app.config["TESTING"] = True
        cls.client = app.test_client()
        # Pastikan model sudah dilatih
        if not P.MODELS_PATH.exists() or not P.SUMMARY_PATH.exists():
            engine = P.SpatialRegressionEngine(P.DEFAULT_DATASET)
            engine.run_all()

    def test_get_index(self):
        resp = self.client.get("/")
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b"CivicScan", resp.data)
        resp.close()

        # Legacy Jinja endpoint test
        resp_leg = self.client.get("/?legacy=1")
        self.assertEqual(resp_leg.status_code, 200)
        self.assertIn(b"CivicScan", resp_leg.data)
        self.assertIn(b"spatial-map", resp_leg.data)
        self.assertIn(b"Kondisi Nyata Lapangan", resp_leg.data)
        self.assertIn(b"insp-winner-badge", resp_leg.data)
        self.assertIn(b"insp-narrative", resp_leg.data)
        self.assertIn(b"quick-county", resp_leg.data)
        self.assertIn(b"btn-tour-atlanta", resp_leg.data)
        resp_leg.close()

    def test_get_results(self):
        resp = self.client.get("/results")
        self.assertEqual(resp.status_code, 200)
        resp.close()

        resp_leg = self.client.get("/results?legacy=1")
        self.assertEqual(resp_leg.status_code, 200)
        self.assertIn(b"Hasil Eksperimen", resp_leg.data)
        self.assertIn(b"tbl-main-comparison", resp_leg.data)
        self.assertIn(b"Di Mana GWR Menang", resp_leg.data)
        self.assertIn(b"Batasan & Risiko", resp_leg.data)
        resp_leg.close()

    def test_get_cara_kerja(self):
        resp = self.client.get("/cara-kerja")
        self.assertEqual(resp.status_code, 200)
        resp.close()

        resp_leg = self.client.get("/cara-kerja?legacy=1")
        self.assertEqual(resp_leg.status_code, 200)
        self.assertIn(b"Cara Kerja", resp_leg.data)
        self.assertIn(b"Tobler", resp_leg.data)
        self.assertIn(b"Termometer", resp_leg.data)
        self.assertIn(b"Sensor Cuaca", resp_leg.data)
        resp_leg.close()
        self.assertIn(b"Kamus Simbol", resp_leg.data)

    def test_api_status(self):
        resp = self.client.get("/api/status")
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertTrue(data["ready"])
        self.assertIn("target", data)
        self.assertIn("features", data)
        self.assertGreater(data["n_samples"], 0)

    def test_api_results(self):
        resp = self.client.get("/api/results")
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertIn("ols", data)
        self.assertIn("gwr", data)
        self.assertIn("moran", data)
        self.assertIn("anova", data)
        self.assertIn("comparison", data)
        self.assertIn("point_comparison", data)
        self.assertNotIn("residuals", data["ols"])
        self.assertNotIn("residuals", data["gwr"])

    def test_api_spatial_points(self):
        resp = self.client.get("/api/spatial-points")
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertIsInstance(data, list)
        self.assertGreater(len(data), 0)
        # Check first point structure
        p0 = data[0]
        self.assertIn("lat", p0)
        self.assertIn("lon", p0)
        self.assertIn("observed", p0)
        self.assertIn("pred_ols", p0)
        self.assertIn("pred_gwr", p0)
        self.assertIn("local_betas", p0)
        self.assertIn("pop", p0)
        self.assertIn("rucc", p0)
        self.assertIn("region_type", p0)

    def test_api_papers(self):
        resp = self.client.get("/api/papers")
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertGreaterEqual(data["total"], 20)
        self.assertEqual(len(data["papers"]), data["total"])
        self.assertIn("title", data["papers"][0])
        self.assertIn("authors", data["papers"][0])

    def test_api_predict_valid(self):
        payload = {
            "x": 1071000.0,
            "y": 1245000.0,
            "features": {
                "Pct_Poverty": 12.5,
                "Rurality_Score": 15.0,
                "Unemployment_Rate": 5.3
            }
        }
        resp = self.client.post("/api/predict", json=payload)
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertIn("pred_ols", data)
        self.assertIn("pred_gwr", data)
        self.assertIn("local_betas_gwr", data)
        self.assertIn("global_betas_ols", data)
        self.assertIn("interpretation", data)

    def test_api_predict_missing_coords(self):
        payload = {
            "features": {"Pct_Poverty": 12.5}
        }
        resp = self.client.post("/api/predict", json=payload)
        self.assertEqual(resp.status_code, 400)
        data = resp.get_json()
        self.assertIn("error", data)

    def test_api_dataset(self):
        resp = self.client.get("/api/dataset")
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertEqual(data["total"], 3097)
        self.assertIn("summary", data)
        self.assertIn("records", data)
        self.assertEqual(len(data["records"]), 3097)
        r0 = data["records"][0]
        self.assertIn("County_Name", r0)
        self.assertIn("State_Abbr", r0)
        self.assertIn("Region_Type", r0)
        self.assertIn("Pct_Bachelor_Degree", r0)
        self.assertIn("Unemployment_Rate", r0)

    def test_api_download_dataset(self):
        resp = self.client.get("/api/download-dataset")
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b"County_Name", resp.data)
        self.assertIn(b"FIPS_Code", resp.data)
        self.assertIn(b"Pct_Bachelor_Degree", resp.data)
        resp.close()

    def test_api_download_raw_datasets(self):
        for key, token in [
            ("education", b"pct_bachelors_or_higher"),
            ("poverty", b"pct_poverty"),
            ("inequality", b"unemployment_rate"),
            ("rurality", b"rurality_score"),
            ("rucc2023", b"RUCC_2023"),
            ("gazetteer", b"ALAND_SQMI"),
        ]:
            resp = self.client.get(f"/api/download-raw/{key}")
            self.assertEqual(resp.status_code, 200)
            self.assertIn(token, resp.data)
            resp.close()

    def test_get_dataset_page(self):
        resp = self.client.get("/dataset")
        self.assertEqual(resp.status_code, 200)
        resp.close()


if __name__ == "__main__":
    unittest.main()
