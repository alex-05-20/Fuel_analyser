import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from src.storage.first_launch import first_launch
from src.storage.published import data_dir, detailed_archive, history_files, published


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / "published").mkdir()
        self.entry = {"revision": "a" * 40, "sha256": hashlib.sha256(b"archive").hexdigest()}
        self.save()

    def save(self):
        (self.root / "published/manifest.json").write_text(json.dumps({"years": {"2021": self.entry}}))

    def test_cold_start_skips_xml(self):
        (self.root / "official-download.json").write_text("{}")
        first_launch(self.root)
        self.assertEqual([p.stem for p in history_files(self.root)], ["2021"])
        self.assertEqual(data_dir(self.root), self.root / "published")

    def test_local_precedence(self):
        folder = self.root / "data/cleaned"
        folder.mkdir(parents=True)
        (folder / "current.parquet").touch()
        quality = self.root / "data/quality"
        quality.mkdir()
        (quality / "current.json").touch()
        (folder / "historical").mkdir()
        (folder / "historical/2020.parquet").touch()
        self.assertTrue(published(self.root))
        (self.root / "official-download.json").write_text("{}")
        first_launch(self.root)
        (folder / "historical/2021.parquet").touch()
        self.assertTrue(published(self.root))
        (quality / "2021.json").touch()
        self.assertFalse(published(self.root))
        self.assertEqual(detailed_archive(self.root, 2021), folder / "historical/2021.parquet")

    @patch("src.storage.published.urlopen")
    def test_verified_download_and_reuse(self, get):
        get.return_value = io.BytesIO(b"archive")
        path = detailed_archive(self.root, 2021)
        self.assertEqual(path.read_bytes(), b"archive")
        self.assertEqual(detailed_archive(self.root, 2021), path)
        get.assert_called_once()
        self.assertIn(self.entry["revision"] + "/v2/2021/history.parquet", get.call_args.args[0])

    @patch("src.storage.published.urlopen")
    def test_incomplete_file_never_cached(self, get):
        get.return_value = io.BytesIO(b"partial")
        with self.assertRaises(ValueError):
            detailed_archive(self.root, 2021)
        self.assertFalse(list(self.root.rglob("*.parquet")))

    @patch("src.storage.published.urlopen")
    def test_pending_year_is_not_rebuilt(self, get):
        self.entry["revision"] = None
        self.save()
        with self.assertRaisesRegex(ValueError, "still being published"):
            detailed_archive(self.root, 2021)
        get.assert_not_called()


class PublishedDashboardTests(unittest.TestCase):
    @unittest.skipUnless((Path(__file__).resolve().parents[1] / "published/manifest.json").exists(), "No bundled release")
    def test_dashboard_without_local_archives(self):
        import shutil
        from streamlit.testing.v1 import AppTest
        repo = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for folder in ("published", "assets/maps"):
                shutil.copytree(repo / folder, root / folder)
            (root / "official-download.json").write_text("{}")
            script = ("from pathlib import Path\nfrom src.storage.first_launch import first_launch\n"
                      "from src.analytics.home_view import render\n"
                      f"root = Path({str(root)!r})\nfirst_launch(root)\nrender(root)")
            with patch("src.storage.published.urlopen", side_effect=AssertionError("Unexpected download")):
                app = AppTest.from_string(script, default_timeout=60).run()
                self.check_dashboard(app)
                app.selectbox(key="home_year").select("2022")
                app.selectbox(key="home_network").select("Route")
                app.run()
                self.check_dashboard(app)

    def check_dashboard(self, app):
        self.assertFalse(app.exception, str(app.exception))
        self.assertFalse(app.error, str(app.error))
        self.assertGreaterEqual(len(app.get("plotly_chart")), 4)


class StationDetailTests(unittest.TestCase):
    def test_conflicts_across_row_groups_and_months(self):
        import pandas as pd
        from src.analytics.station_detail import read_prices
        frame = pd.DataFrame({
            "station_id": ["42"] * 4, "fuel": ["Gazole"] * 4, "fuel_code": ["1"] * 4,
            "price_reported_at": pd.to_datetime(["2024-01-01", "2024-02-01", "2024-01-01", "2024-02-01"]),
            "price_eur_l": [1.6, 1.8, 1.7, 1.8], "no_price": False, "archive_year": 2024,
        })
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "2024.parquet"
            frame.to_parquet(path, row_group_size=1, index=False)
            prices = read_prices(path, "Gazole")
            self.assertEqual(prices.analysis_eligible.tolist(), [False, False, True])
            self.assertTrue(read_prices(path, "E85").empty)
