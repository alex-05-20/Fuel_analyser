import unittest
from unittest.mock import patch
from urllib.error import HTTPError, URLError
from src.analytics.hakunaviz_agent import validate, request_plan
from src.analytics.hakunaviz_data import period
import pandas as pd

class HakunavizTests(unittest.TestCase):
    def plan(self, **changes):
        return dict(kind='line', fuels=['Gazole'], start=None, end=None, region='France', network='all', metric='price', clarification='') | changes

    def test_rejects_code_extra_fields_unknown_filters_and_dates(self):
        for changes in [dict(code='import os'), dict(kind='exec'), dict(region='../../secret'), dict(fuels=['oil']), dict(start='2099-01'), dict(start='2022-12', end='2022-01'), dict(fuels=['Gazole','Gazole'])]:
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                validate(self.plan(**changes), [2022], {'France':'France'})

    def test_rejects_misleading_combinations(self):
        for changes in [dict(kind='availability', start='2022-01'), dict(kind='map', metric='tank50'), dict(kind='heatmap',fuels=['Gazole','E10'])]:
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                validate(self.plan(**changes), [2022], {'France':'France'})

    def test_inclusive_month_filters(self):
        frame=pd.DataFrame({'month':pd.date_range('2022-01-01', periods=4, freq='MS')})
        self.assertEqual(len(period(frame,self.plan(start='2022-02',end='2022-03'))),2)

    def test_provider_errors_hide_details(self):
        for error in [HTTPError('https://example.test',429,'SECRET',{},None),URLError('SECRET')]:
            with patch('src.analytics.hakunaviz_agent.urllib.request.urlopen',side_effect=error):
                with self.assertRaises(ValueError) as caught:
                    request_plan('Show prices','SECRET',[2022],{'France':'France'})
                self.assertNotIn('SECRET',str(caught.exception))

    def test_no_call_for_empty_or_oversized_prompt(self):
        with patch('src.analytics.hakunaviz_agent.urllib.request.urlopen') as remote:
            for prompt in ['', 'x'*2001]:
                with self.assertRaises(ValueError):request_plan(prompt,'key',[2022],{'France':'France'})
            remote.assert_not_called()

    def test_page_load_does_not_contact_provider(self):
        from streamlit.testing.v1 import AppTest
        from pathlib import Path
        root=Path(__file__).resolve().parents[1]
        code="from pathlib import Path\nfrom src.analytics.hakunaviz_view import render\nrender(Path(" + repr(str(root)) + "))"
        with patch('src.analytics.hakunaviz_view.request_plan') as remote:
            app=AppTest.from_string(code).run(timeout=20)
            self.assertEqual(len(app.exception),0)
            remote.assert_not_called()
