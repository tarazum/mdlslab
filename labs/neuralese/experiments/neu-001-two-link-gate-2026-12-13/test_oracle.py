import unittest
from oracle import solve_table
from series import build,prompt
class OracleTests(unittest.TestCase):
    def test_independent_two_lookup_parser_checks_gold(self):
        for x in build():
            self.assertEqual(solve_table(prompt(x,"table")),x["answer"])
    def test_reject_empty(self):
        with self.assertRaises(ValueError):
            solve_table(prompt(build()[0],"empty"))
