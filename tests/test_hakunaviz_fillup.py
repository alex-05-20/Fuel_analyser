from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

import pandas as pd
from streamlit.testing.v1 import AppTest


class FillupChatTests(TestCase):
    def test_vehicle_then_fuel_and_volume(self):
        root = Path(__file__).resolve().parents[1]
        app = AppTest.from_string("from pathlib import Path\nfrom src.analytics.hakunaviz_view import render\nrender(Path("+repr(str(root))+"))")
        monthly = pd.DataFrame({'month': pd.to_datetime(['2023-01-01','2023-02-01']),
                                'fuel':'SP95','price':[1.8,2.0],'partial':False,'days':[31,28]})
        with patch('src.analytics.hakunaviz_fillup.load_overview',return_value=(monthly,None)), patch('src.analytics.hakunaviz_chat.completion') as remote:
            app.run(timeout=30)
            app.chat_input[0].set_value("Montre moi l'évolution d'un plein de carburant pour une Citroen C3 2004").run()
            first = app.session_state['hakunaviz_result']
            self.assertIn('le carburant utilisé et le volume', first['answer'])
            app.chat_input[0].set_value('SP95').run()
            self.assertIn('le volume', app.session_state['hakunaviz_result']['answer'])
            app.chat_input[0].set_value('45 L').run()
            self.assertFalse(app.exception)
            art = app.session_state['hakunaviz_result']['outputs'][0]
            self.assertEqual(list(art['fig'].data[0].y), [81.0,90.0])
            remote.assert_not_called()

