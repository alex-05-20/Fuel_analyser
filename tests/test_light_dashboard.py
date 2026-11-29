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
