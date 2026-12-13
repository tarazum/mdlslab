import os
import unittest
from pathlib import Path
import numpy as np
from citi import load, protocol, score, regress, CONTEXT, HORIZON

class TestCiti(unittest.TestCase):
    def test_complete_timeline_and_causal_forecast_slices(self):
        y, h, t = load(Path(os.environ.get("CITI_DATA", "jc")))
        origins = protocol(len(y))
        self.assertEqual((len(y),len(origins)), (4896,140))
        self.assertEqual(t[0].isoformat(), "2025-03-10T00:00:00")
        self.assertEqual(t[origins[0]].date().isoformat(),"2025-05-13")
        self.assertEqual(t[origins[-1]].date().isoformat(),"2025-09-29")
        self.assertTrue(all(b-a == HORIZON for a,b in zip(origins,origins[1:])))
        self.assertTrue(all(o>=CONTEXT and o+HORIZON<=len(y) for o in origins))
        self.assertEqual(sum(h[o] for o in origins),4)
    def test_regression_only_accepts_observed_targets(self):
        y=np.arange(CONTEXT,dtype=float)
        from datetime import datetime,timedelta
        t=[datetime(2025,5,1)+timedelta(hours=i) for i in range(CONTEXT+HORIZON)]
        h=np.zeros(len(t))
        pred = regress(y, h, t, True)
        self.assertEqual(pred.shape,(24,3))
        self.assertTrue((pred>=0).all())
        with self.assertRaises(ValueError):
            regress(np.r_[y,0],h,t,True)
        self.assertAlmostEqual(score(np.array([10.]),np.array([[9.,10.,11.]]))[0], 1/15)

if __name__ == "__main__":
    unittest.main()
