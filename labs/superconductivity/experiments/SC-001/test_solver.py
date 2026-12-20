import unittest
from solver import ALPHAS, LOADS, FIG2_SQUARES, TH, solve, optimum, target_low_branch

class ModelChecks(unittest.TestCase):
    def test_mesh_boundary_and_balance(self):
        for a in ALPHAS:
            drops = []
            for load in LOADS:
                with self.subTest(alpha=a, load=load):
                    row = solve(a, load, 256)
                    coarse = solve(a, load, 128)
                    self.assertLess(abs(row["cold_k"] - coarse["cold_k"]), .01)
                    self.assertLess(abs(row["hot_k"] - TH), 1e-7)
                    self.assertGreater(row["shell_w_m"], 0)
                    self.assertGreaterEqual(row["hot_w_m"], load)
                    self.assertLess(abs(row["balance_residual_w_m"]) / row["shell_w_m"], 1e-6)
                    drops.append(row["drop_k"])
            self.assertGreater(drops[0], drops[1])
            self.assertGreater(drops[1], drops[2])

    def test_replay_prior_frozen_run(self):
        row = solve(2.5, 100., 256)
        self.assertAlmostEqual(row["cold_k"], 273.0328632109, places=6)
        self.assertAlmostEqual(row["shell_w_m"], 2943.4556659, places=4)

    def test_reject_unsupported_inputs(self):
        for a, q, steps in [(1, 0, 128), (2.5,-1,128), (2.5,0,0), (2.5,float("nan"),128)]:
            with self.assertRaises(ValueError):
                solve(a, q, steps)

    def test_setting_field_numerically_and_to_target(self):
        for load, drop, power in [(0.,29.396242,3390.697),(100.,27.108414,3432.111)]:
            row = optimum(2.5,load,128)
            self.assertAlmostEqual(row["drop_k"],drop,places=5)
            self.assertAlmostEqual(row["shell_w_m"],power,delta=.03)
            self.assertLess(abs(row["balance_residual_w_m"])/row["shell_w_m"],1e-6)
        low = target_low_branch(2.5,100.,275.,128)
        fine = target_low_branch(2.5,100.,275.,256)
        self.assertAlmostEqual(low["cold_k"],275.,places=6)
        self.assertAlmostEqual(low["shell_w_m"],1772.553889,places=3)
        self.assertAlmostEqual(low["shell_w_m"],fine["shell_w_m"],places=4)
        self.assertLess(abs(low["balance_residual_w_m"])/low["shell_w_m"],1e-6)

    def test_figure_2_three_zero_load_squares(self):
        for alpha, ratio in FIG2_SQUARES.items():
            with self.subTest(alpha=alpha):
                row = optimum(alpha,0.,128)
                self.assertLess(abs(row["relative_drop"]-ratio), .012)
