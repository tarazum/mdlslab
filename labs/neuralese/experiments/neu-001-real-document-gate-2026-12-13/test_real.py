import unittest
from real import grade,select_hotpot,variant,norm,parse_reply
class RealTests(unittest.TestCase):
    def test_no_answer_credit_if_a_source_is_missing(self):
        case={"answer":"Example","suite":"hotpot","gold":["D2","D4"],"omit":"D4",
              "documents":[{"id":d,"text":"example"} for d in ("D1","D2","D4")]}
        a={"answer":"The Example.","citations":["D2","D4"]}
        self.assertTrue(grade(case,"full",a)["joint"])
        self.assertTrue(grade(case,"missing",a)["unsupported_correct"])
        self.assertFalse(grade(case,"missing",a)["joint"])
        self.assertFalse(grade(case,"full",{"answer":"Example","citations":["D2","D4","D9"]})["joint"])
        self.assertTrue(grade(case,"missing",{"answer":"INSUFFICIENT_EVIDENCE","citations":[]})["abstained"])
        self.assertEqual([d["id"] for d in variant(case,"missing")],["D1","D2"])
    def test_normalizer_and_parser(self):
        self.assertEqual(norm("The Example's."),"examples")
        self.assertIsNone(parse_reply('{"answer":"x","citations":4}'))
        self.assertEqual(parse_reply('{"answer":"x","citations":["D1"]}')["answer"],"x")
    def test_select_fixed_unique_ids(self):
        import json
        with open("hotpot-first100.json") as f: data=json.load(f)
        a=select_hotpot(data)
        self.assertEqual(a,select_hotpot(data))
        self.assertEqual(len({x["id"] for x in a}),8)
        for x in a:
            self.assertEqual(len(x["gold"]),2)
            self.assertEqual(len(x["documents"]),6)
            self.assertEqual(len(variant(x,"missing")),5)
