import tempfile
import unittest
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

from src.analytics.hakunaviz_catalog import FieldCatalog, decode_nested


class CatalogTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        historical = self.root / "data/cleaned/historical"
        historical.mkdir(parents=True)
        pq.write_table(pa.table({"station_id": ["001"], "invalid_price": [False],
                                 "services_json": ["[]"]}), historical / "2020.parquet")
        self.catalog = FieldCatalog(self.root)

    def test_hakunaviz_ac_02(self):
        fields = self.catalog.fields("historical", 2020)
        self.assertEqual(set(fields), {"station_id", "invalid_price", "services_json"})
        self.assertEqual(decode_nested('[{"name":"air"}]'), [{"name": "air"}])

    def test_hakunaviz_ac_03(self):
        with self.assertRaisesRegex(ValueError, "opening_json.*2020"):
            self.catalog.require("historical", 2020, ["opening_json"])
        self.assertIsNone(decode_nested("{broken"))
        self.assertIsNone(decode_nested(None))
        self.assertEqual(decode_nested("[]"), [])

    def test_hakunaviz_ac_24(self):
        with self.assertRaisesRegex(ValueError, "2021"):
            self.catalog.fields("historical", 2021)
        with self.assertRaisesRegex(ValueError, "current"):
            self.catalog.fields("current")
        (self.root / "data/cleaned/current.parquet").write_bytes(b"broken")
        with self.assertRaisesRegex(ValueError, "current"):
            self.catalog.fields("current")
