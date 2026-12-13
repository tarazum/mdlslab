import unittest
from series import build, prompt, score_rows
class SuiteTests(unittest.TestCase):
    def test_counterfactual_and_frozen(self):
        a=build()
        self.assertEqual(a,build())
        self.assertEqual(len(a),32)
        for x,y in zip(a[::2],a[1::2]):
            self.assertEqual(x["target"],y["target"])
            self.assertEqual(x["opts"],y["opts"])
            self.assertNotEqual(x["answer"],y["answer"])
            self.assertNotEqual(prompt(x,"table"),prompt(y,"table"))
            self.assertEqual(prompt(x,"empty"),prompt(y,"empty"))
    def test_empty_balances_and_completeness(self):
        a=build()
        rows=[{"id":r["id"],"arm":"empty","prediction":r["opts"][0],"ms":0.} for r in a]
        self.assertEqual(score_rows(a,rows)["empty"]["correct"],16)
        with self.assertRaises(ValueError):
            score_rows(a,rows[:-1])
