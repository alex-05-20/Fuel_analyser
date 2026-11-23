import unittest
import pandas as pd
from src.analytics.monthly_increases import top_increases, increase_chart

class IncreaseTests(unittest.TestCase):
    def test_complete_consecutive_positive_only(self):
        dates=['2020-11-01','2020-12-01','2021-01-01','2021-03-01','2021-04-01','2021-05-01','2021-06-01']
        m=pd.DataFrame({'month':pd.to_datetime(dates),'fuel':'Gazole','price':[1,1.1,1.32,2,3,4,3], 'partial':[False,False,False,False,True,False,False], 'days':30,'stations':10})
        r=top_increases(m,'Gazole')
        self.assertEqual(r.month.tolist(),[pd.Timestamp('2021-01-01'),pd.Timestamp('2020-12-01')])
        self.assertAlmostEqual(r.increase_pct.iloc[0],20)
        self.assertAlmostEqual(r.increase_cents.iloc[0],22)
        self.assertTrue(top_increases(m,'E85').empty)
        chart=increase_chart(r,'Gazole')
        self.assertEqual(chart.data[0].orientation,'h')
        self.assertEqual(chart.layout.yaxis.autorange,'reversed')

    def test_top_ten_and_missing_price(self):
        m=pd.DataFrame({'month':pd.date_range('2020-01-01',periods=15,freq='MS'),'fuel':'E85','price':[1.1**i for i in range(15)],'partial':False,'days':30,'stations':10})
        self.assertEqual(len(top_increases(m,'E85')),10)
        m.loc[7,'price']=None
        r=top_increases(m,'E85',100)
        self.assertNotIn(m.month.iloc[7],r.month.tolist())
        self.assertNotIn(m.month.iloc[8],r.month.tolist())

    def test_combined_ranking_and_january_previous_year(self):
        m=pd.DataFrame({'month':pd.to_datetime(['2022-12-01','2023-01-01']*2),'fuel':['Gazole']*2+['E85']*2,'price':[2,2.2,1,1.3],'partial':False,'days':31,'stations':10})
        r=top_increases(m,year=2023)
        self.assertEqual(r.fuel.tolist(),['E85','Gazole'])
        self.assertAlmostEqual(r.increase_pct.iloc[0],30)
        self.assertTrue(top_increases(m,year=2022).empty)
        self.assertEqual(len(increase_chart(r).data[0].marker.color),2)
