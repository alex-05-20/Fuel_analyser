import unittest
import pandas as pd
from src.analytics.home_data import aggregate_events, mean_prices, filter_snapshot

class DashboardTests(unittest.TestCase):
    def test_network_means_use_stations_not_network_average(self):
        events=pd.DataFrame({'station_id':['a','b','c','c'],'price_reported_at':pd.to_datetime(['2023-01-01 08:00','2023-01-01 08:00','2023-01-01 08:00','2023-01-01 10:00']), 'price_eur_l':[1.,3.,2.,9.],'analysis_eligible':[True,True,True,False]})
        mapping=pd.DataFrame({'station_id':['a','b','c'],'region':['11','24','11'],'road_type':['R','A','R']})
        result=aggregate_events(events,mapping,pd.date_range('2023-01-01','2023-01-31'),'Gazole')
        national=result.loc[result.region.eq('France')].set_index('network')
        self.assertEqual(national.loc['Tous les types','price'],2.)
        self.assertEqual(national.loc['Route','price'],1.)
        self.assertEqual(national.loc['Autoroute','price'],3.)
        self.assertEqual(national.loc['Tous les types','station_days'],2)
    def test_period_mean_and_snapshot_filters(self):
        frame=pd.DataFrame({'fuel':['Gazole','Gazole'],'price':[1.,3.],'days':[1,3]})
        self.assertEqual(mean_prices(frame)['Gazole'],2.5)
        snapshot=pd.DataFrame({'id':['1','2','3'],'pop':['R','A',None],'code_region':['11','11','24']})
        self.assertEqual(filter_snapshot(snapshot,'Route','11').id.tolist(),['1'])
        self.assertEqual(len(filter_snapshot(snapshot,'Tous les types','France')),3)
