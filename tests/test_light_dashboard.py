import unittest
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]


class DashboardTests(unittest.TestCase):
    def test_shell(self):
        css = (ROOT / 'assets/branding/dashboard.css').read_text()
        for token in ('brightness(0)', '#f5f7f5', '#196849', 'system-ui'):
            self.assertIn(token, css)
        with Image.open(ROOT / 'assets/branding/efrei-white.png') as logo:
            self.assertEqual(logo.convert('RGBA').getchannel('A').getextrema(), (0, 255))

    def test_prices(self):
        import pandas as pd
        from src.analytics.home_data import mean_prices
        from src.analytics.home_view import FUEL_INK, light_figure
        from src.analytics.overview_charts import evolution_chart
        rows = [(fuel, pd.Timestamp('2025-01-01'), 1.5, 10, 12) for fuel in FUEL_INK]
        data = pd.DataFrame(rows, columns=['fuel','month','price','days','stations'])
        self.assertEqual(mean_prices(data).to_dict(), dict.fromkeys(FUEL_INK, 1.5))
        fig = light_figure(evolution_chart(data))
        self.assertEqual({t.name for t in fig.data}, set(FUEL_INK))
        self.assertEqual(fig.layout.paper_bgcolor, '#ffffff')

    def test_filters(self):
        import json
        import pandas as pd
        from src.analytics.home_view import light_figure
        from src.analytics.overview_charts import regional_chart
        geometry = json.loads((ROOT/'assets/maps/regions_france.geojson').read_text(encoding='utf-8'))
        monthly = pd.DataFrame([('E10', 2., 5)], columns=['fuel','price','days'])
        regional = monthly.assign(price=2.2, region='11', stations=10)
        fig = light_figure(regional_chart(regional, geometry, 'E10', monthly))
        scale = fig.data[-1].marker
        self.assertAlmostEqual(scale.cmax, 10.)
        self.assertAlmostEqual(scale.cmin, -scale.cmax)

    def test_snapshot(self):
        import tempfile
        from src.analytics.home_view import snapshot_caption
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertIn('date unavailable', snapshot_caption(root))
            quality = root / 'data/quality'
            quality.mkdir(parents=True)
            (quality/'current.json').write_text('{"cleaned_at_utc":"2026-10-23T14:34:00Z"}')
            self.assertIn('23 Oct 2026 at 14:34 UTC', snapshot_caption(root))

    def test_reflow(self):
        css = (ROOT/'assets/branding/dashboard.css').read_text()
        self.assertIn('@media (max-width: 850px)', css)
        self.assertIn('flex-direction: column', css)
        self.assertIn('flex-wrap: wrap', css)
