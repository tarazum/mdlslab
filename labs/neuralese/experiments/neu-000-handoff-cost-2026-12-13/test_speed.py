import unittest
from speed import estimate
class Accounting(unittest.TestCase):
    def test_costs_for_one_and_reuse(self):
        one=estimate([0.250],0.200,[0.050],0.010,0.020,[0.050],100,1_000_100)
        self.assertAlmostEqual(one["text_cold_ms"],250)
        self.assertAlmostEqual(one["text_reuse_ms"],250)
        self.assertAlmostEqual(one["kv_cold_ms"],280)
        self.assertAlmostEqual(one["kv_warm_ms"],80)
        self.assertAlmostEqual(one["kv_warm_100mbit_ms"],160.008)
        self.assertAlmostEqual(one["text_cold_100mbit_ms"],250.008)
        multi=estimate([0.250]*4,0.200,[0.050]*4,0.010,0.020,[0.050]*4,100,1_000_100)
        self.assertAlmostEqual(multi["text_reuse_ms"],400)
        self.assertAlmostEqual(multi["kv_cold_ms"],430)
    def test_mismatched_fanout_rejected(self):
        with self.assertRaises(ValueError):
            estimate([1],1,[1,1],1,1,[1],1,1)
