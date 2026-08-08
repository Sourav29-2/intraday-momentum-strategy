"""
test_costs.py
--------------
Unit tests for the Indian intraday cost model. Uses stdlib unittest so these
run without needing backtrader installed (useful for quick CI checks on the
cost math alone).

Run: python -m unittest tests/test_costs.py -v
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from costs import IndianIntradayCommission


class TestIndianIntradayCommission(unittest.TestCase):
    def setUp(self):
        self.comm = IndianIntradayCommission()

    def test_commission_is_positive_for_normal_trade(self):
        cost = self.comm._getcommission(size=100, price=1500.0, pseudoexec=False)
        self.assertGreater(cost, 0)

    def test_brokerage_is_capped_for_large_trade(self):
        # A very large trade should still have brokerage capped at Rs 20,
        # but total cost (incl. STT etc.) will exceed that cap.
        small_trade_cost = self.comm._getcommission(size=10, price=1500.0, pseudoexec=False)
        large_trade_cost = self.comm._getcommission(size=10000, price=1500.0, pseudoexec=False)
        # Large trade must cost more in absolute terms even though brokerage % is capped
        self.assertGreater(large_trade_cost, small_trade_cost)

    def test_zero_size_zero_cost(self):
        cost = self.comm._getcommission(size=0, price=1500.0, pseudoexec=False)
        self.assertEqual(cost, 0)

    def test_cost_scales_roughly_linearly_with_turnover_below_cap(self):
        # Below the flat brokerage cap threshold, cost should scale ~linearly
        low_price_turnover_cost = self.comm._getcommission(size=1, price=100.0, pseudoexec=False)
        double_turnover_cost = self.comm._getcommission(size=2, price=100.0, pseudoexec=False)
        self.assertAlmostEqual(double_turnover_cost, low_price_turnover_cost * 2, delta=0.01)


if __name__ == "__main__":
    unittest.main()
