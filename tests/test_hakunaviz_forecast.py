from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
import pandas as pd
from src.analytics.hakunaviz_forecast import forecast_fuels

class ForecastToolTests(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        folder = self.root/'data/cleaned/historical'
        folder.mkdir(parents=True)
        (folder/'2026.parquet').touch()
        self.future = pd.DataFrame({'month':pd.date_range('2026-11-01',periods=12,freq='MS'),'fuel':'E10','prediction':1.72})
        for name, result in [('signature','sig'),('load_overview',(pd.DataFrame(),None)),
                             ('train_all',(self.future,pd.DataFrame(),pd.DataFrame(),['E85 : insufficient history']))]:
            self.enterContext(patch('src.analytics.hakunaviz_forecast.'+name,return_value=result))

    def test_hakunaviz_ac_17(self):
        out = forecast_fuels(self.root,['E10']).rows
        pd.testing.assert_frame_equal(out[self.future.columns],self.future)

    def test_hakunaviz_ac_18(self):
        out = forecast_fuels(self.root,['E10'])
        self.assertEqual(set(out.rows.series),{'model estimate'})
        self.assertIn('past prices',out.method['method'])

    def test_hakunaviz_ac_19(self):
        out = forecast_fuels(self.root,['E85','E10'])
        self.assertEqual(out.method['unavailable'],{'E85':'E85 : insufficient history'})
        self.assertEqual(set(out.rows.fuel),{'E10'})

