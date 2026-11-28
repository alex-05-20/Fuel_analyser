from unittest import TestCase
from unittest.mock import patch
import pandas as pd
from src.analytics.hakunaviz_query import QueryResult
from src.analytics.hakunaviz_tools import dispatch,evidence

class ToolTests(TestCase):
    def test_hakunaviz_ac_09(self):
        with patch('src.analytics.hakunaviz_tools.query') as run:
            for name,args in [('exec',{}),('query',{'source':'current','measure':'count','path':'a'}),
                              ('query',{'source':'current','measure':'count','filters':{'id':'1'}})]:
                with self.assertRaises(ValueError):
                    dispatch(None,name,args)
            run.assert_not_called()

    def test_hakunaviz_ac_21(self):
        result = QueryResult(pd.DataFrame({'fuel':['E10'],'value':[2],'address':['irrelevant']}),{})
        self.assertEqual(evidence(result,['fuel','value']),{'total_rows':1,'rows':[{'fuel':'E10','value':2}]})

