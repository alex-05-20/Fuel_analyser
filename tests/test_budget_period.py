import unittest
from datetime import date
from src.analytics.budget_view import default_period

class BudgetPeriodTests(unittest.TestCase):
    def test_current_year_to_today_despite_data_lag(self):
        first,last,period=default_period(2026,'2026-11-21 23:59:00',date(2026,11,22))
        self.assertEqual(period,(date(2026,1,1),date(2026,11,22)))
        self.assertEqual(last,date(2026,11,22))
    def test_historical_year_stops_at_available_date(self):
        first,last,period=default_period(2024,'2024-12-31',date(2026,11,22))
        self.assertEqual(period,(date(2024,12,1),date(2024,12,31)))
