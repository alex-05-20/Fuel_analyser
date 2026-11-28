import tempfile
import unittest
from pathlib import Path

import pandas as pd

from src.analytics.hakunaviz_query import query


class QueryTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        path = self.root / 'data/cleaned/historical'
        path.mkdir(parents=True)
        self.frame = pd.DataFrame({
            'station_id': ['01','01','02','01','03','03'],
            'price_reported_at': pd.to_datetime(['2022-01-01 08:00','2022-01-01 10:00','2022-01-01 09:00','2022-01-02 08:00','2022-01-02 09:00','2022-01-02 12:00']),
            'price_eur_l':[1.,2.,4.,1.,2.,8.], 'fuel':'E10', 'fuel_code':'5',
            'archive_year':2022, 'city':['Paris','Paris','Lyon','Paris','Paris','Paris'],
            'postal_code':['75001','75001','69001','75001','75001','75001'],
            'road_type':['R','R','A','R','R','R']})
        self.frame.to_parquet(path / '2022.parquet')

    def test_hakunaviz_ac_01(self):
        result = query(self.root, 'historical', [2022], measure='mean_price')
        self.assertEqual(result.rows.value.tolist(), [2.0])

    def test_hakunaviz_ac_04(self):
        result = query(self.root,'historical',[2022],measure='mean_price',
                       filters={'city':['Paris'],'department':['75'],'road_type':['R'],'fuel':['E10'],'station_id':['01']},
                       start='2022-01-02', end='2022-01-02', group_by=['month'])
        self.assertEqual(result.rows.to_dict('records'), [{'month':'2022-01','value':1.0}])

    def test_hakunaviz_ac_22(self):
        result = query(self.root,'historical',[2022],measure='mean_price',filters={'fuel':['E10']})
        self.assertEqual(result.method['days'],2)
        self.assertEqual(result.method['stations'],2)
        self.assertEqual(result.method['filters'],{'fuel':['E10']})
        self.assertIn('price_eur_l',result.method['fields'])
        self.assertEqual(result.method['period'],['2022-01-01','2022-01-02'])
        self.assertEqual(result.method['unit'],'€/L')

