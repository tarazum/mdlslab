import unittest
import numpy as np
from bench import HORIZON, CONTEXT, fixture, score

class TestBench(unittest.TestCase):
    def test_fixture_has_nonoverlapping_event_and_ordinary_holdouts(self):
        y, event, windows = fixture()
        self.assertTrue(np.array_equal(y, fixture()[0]))
        self.assertTrue(all(b-a >= HORIZON for a,b in zip(windows, windows[1:])))
        self.assertTrue(all(a >= CONTEXT for a in windows))
        self.assertEqual({bool(event[a:a+HORIZON].any()) for a in windows}, {True,False})
    def test_quantile_scoring(self):
        m = score(np.array([10., 10.]), np.array([[9.,10.,11.],[9.,10.,11.]]))
        self.assertAlmostEqual(m['pinball'], 1/15)
        self.assertEqual(m['coverage'], 1.)
        self.assertEqual(m['width'], 2.)
        with self.assertRaises(ValueError):
            score(np.array([10.]), np.array([[11.,10.,9.]]))
