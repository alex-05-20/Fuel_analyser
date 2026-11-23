import unittest
import pandas as pd
from src.analytics.increase_context import context_table

class ContextTests(unittest.TestCase):
    def test_preserves_ranking_and_leaves_unknown_context_blank(self):
        ranking=pd.DataFrame({'month':pd.to_datetime(['2023-01-01','2007-11-01','2026-03-01']), 'fuel':['E85','Gazole','E85'], 'increase_pct':[27.4,10.,2.], 'increase_cents':[24.42,12.,1.]})
        table=context_table(ranking)
        self.assertEqual(table['Increase (%)'].tolist(),[27.4,10.,2.])
        self.assertTrue(table.loc[0,'Source'].startswith('https://www.insee.fr/'))
        self.assertIn('bioethanolcarburant.com',table.loc[0,'Additional source'])
        for i in [1,2]:
            self.assertEqual(table.loc[i,'Documented factors'],'')
            self.assertEqual(table.loc[i,'Source'],'')
            self.assertEqual(table.loc[i,'Additional source'],'')
