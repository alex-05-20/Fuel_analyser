import unittest
from pathlib import Path
from unittest.mock import patch
from streamlit.testing.v1 import AppTest

ROOT=Path(__file__).resolve().parents[1]
SCRIPT="from pathlib import Path\nfrom src.analytics.update_control import render\nrender(Path("+repr(str(ROOT))+"))"

@patch("src.analytics.update_control.published", new=lambda root: False)
class HomeTests(unittest.TestCase):
    def test_no_automatic_update_and_success_on_click(self):
        with patch('scripts.update_local.update') as update:
            app=AppTest.from_string(SCRIPT).run()
            update.assert_not_called()
            self.assertEqual(len(app.button),1)
            app.button[0].click().run()
            update.assert_called_once_with(ROOT)
            self.assertEqual(len(app.success),1)
            self.assertEqual(len(app.exception),0)

    def test_failed_update_shows_error(self):
        with patch('scripts.update_local.update',side_effect=OSError('offline')):
            app=AppTest.from_string(SCRIPT).run()
            app.button[0].click().run()
            self.assertEqual(len(app.error),1)
            self.assertEqual(len(app.success),0)
            self.assertEqual(len(app.exception),0)
