import unittest
from smoke import REVISION, cases, check_header

class ProtocolTests(unittest.TestCase):
    def test_fixed_balanced_synthetic_cases_and_swaps(self):
        rows=cases()
        self.assertEqual(len(rows),24)
        self.assertEqual(sum(r["answer"]=="A" for r in rows),12)
        self.assertEqual(len(set(r["id"] for r in rows)),24)
        for a,b in zip(rows[::2], rows[1::2]):
            self.assertEqual(a["query"],b["query"])
            self.assertNotEqual(a["answer"],b["answer"])
            self.assertNotEqual(a["prefix"],b["prefix"])
    def test_metadata_limits(self):
        h={"revision":REVISION,"kind":"kv-v0","n":"16","case":"00"}
        self.assertEqual(check_header(h,"00"),16)
        for k,v in [("revision","bad"),("kind","other"),("n","2049"),("case","99")]:
            with self.assertRaises(ValueError):
                check_header(dict(h,**{k:v}),"00")

    def test_copy_control_keeps_question_and_options_equal(self):
        rows=cases("copy")
        self.assertEqual(len(rows),24)
        for a,b in zip(rows[::2], rows[1::2]):
            self.assertEqual(a["query"],b["query"])
            self.assertEqual(a["options"],b["options"])
            self.assertNotEqual(a["answer"],b["answer"])
