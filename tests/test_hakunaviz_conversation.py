from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
import json
import pandas as pd
from streamlit.testing.v1 import AppTest
from src.analytics.hakunaviz_chat import answer
from src.analytics.hakunaviz_query import QueryResult


class ConversationRegression(TestCase):
    def test_mixed_department_histogram_from_chat(self):
        root = Path(__file__).resolve().parents[1]
        app = AppTest.from_string("from pathlib import Path\nfrom src.analytics.hakunaviz_view import render\nrender(Path("+repr(str(root))+"))")
        with patch('src.analytics.hakunaviz_chat.completion',side_effect=AssertionError('Unexpected provider call')):
            app.run(timeout=30)
            app.chat_input[0].set_value('compare the price of all fuels dans each departement with a histogram').run(timeout=45)
        self.assertFalse(app.exception)
        result = app.session_state['hakunaviz_result']
        self.assertGreater(len(result['fig'].layout.updatemenus[0].buttons), 1)
        self.assertEqual(set(result['table'].fuel), {'Gazole','SP95','SP98','GPLc','E10','E85'})
        self.assertTrue((result['table'].stations > 0).all())

    def test_custom_query_then_plot(self):
        def call(name, args):
            return {'tool_calls':[{'id':name,'type':'function','function':{'name':name,'arguments':json.dumps(args)}}]}
        steps = [call('query',{'source':'current','measure':'station_count','group_by':['Ville']}),
                 call('plot',{'result':'r1','kind':'bar','x':'Ville','y':'value','title':'Stations'}),
                 {'content':'Paris has 3 stations.'}]
        result = QueryResult(pd.DataFrame({'Ville':['Paris'],'value':[3]}),{})
        with patch('src.analytics.hakunaviz_chat.completion',side_effect=steps),patch('src.analytics.hakunaviz_chat.dispatch',return_value=result):
            response = answer(None,'Count stations per city','test',[2020],{},[])
        self.assertEqual(response['answer'],'Paris has 3 stations.')
        self.assertEqual(list(response['outputs'][1]['fig'].data[0].y),[3])

