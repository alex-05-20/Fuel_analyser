import unittest
import pandas as pd
from src.analytics.story_charts import episode_window, station_months, dispersion_summary, tank_months

class StoryTests(unittest.TestCase):
    def test_episode_reference_and_partial_future(self):
        m=pd.DataFrame({'month':pd.to_datetime(['2022-12-01','2023-01-01','2023-02-01']), 'fuel':'E85','price':[1.,1.2,1.3],'partial':[False,False,True]})
        result=episode_window(m,'E85','2023-01-01')
        self.assertAlmostEqual(result.loc['2023-01-01','gap'],20)
        self.assertEqual(result.loc['2022-12-01','gap'],0)
        self.assertTrue(pd.isna(result.loc['2023-02-01','gap']))
        self.assertTrue(pd.isna(result.loc['2023-07-01','gap']))

    def test_equal_station_weight_and_invalid_final(self):
        events=pd.DataFrame({'station_id':['a','a','a','b','c','c'], 'price_reported_at':pd.to_datetime(['2023-01-01','2023-01-02','2023-01-03','2023-01-01','2023-01-01 08:00','2023-01-01 09:00'],format='mixed'), 'price_eur_l':[1.,1.,1.,3.,2.,9.],'analysis_eligible':[True,True,True,True,True,False]})
        monthly=station_months(events)
        result=dispersion_summary(monthly,'2023')
        self.assertEqual(result.loc['2023-01-01','median'],2)
        self.assertEqual(result.loc['2023-01-01','stations'],2)
        self.assertAlmostEqual(result.loc['2023-01-01','p10'],1.2)
        self.assertTrue(pd.isna(result.loc['2023-02-01','median']))

    def test_fixed_volume_daily_mean(self):
        daily=pd.DataFrame({'Date':pd.to_datetime(['2023-01-01','2023-01-02','2023-03-01']), 'Prix moyen (€/L)':[1.,3.,4.]})
        result=tank_months(daily)
        self.assertEqual(result.loc['2023-01-01','cost'],100)
        self.assertTrue(pd.isna(result.loc['2023-02-01','cost']))
        self.assertEqual(result.loc['2023-03-01','cost'],200)
