import tempfile
import unittest
from pathlib import Path
from three import SLOTS, make_note, queries, allowed_packet_dir

class ProtocolTest(unittest.TestCase):
    def test_fixture_and_answer_isolation(self):
        self.assertEqual(len(SLOTS), 12)
        for i, opts in enumerate(SLOTS):
            a,b=opts
            one,two=make_note(i,a,b),make_note(i,b,a)
            self.assertIn(f"Ruby contains {a}.",one)
            self.assertIn(f"Ruby contains {b}.",two)
            self.assertNotEqual(one,two)
            for q in queries(i):
                self.assertNotIn(a,q)
                self.assertNotIn(b,q)
            self.assertNotEqual(queries(i)[0],queries(i)[1])

    def test_packets_cannot_share_directory_with_text(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)
            (path/'00.safetensors').touch()
            allowed_packet_dir(path)
            (path/'00.txt').touch()
            with self.assertRaises(ValueError):
                allowed_packet_dir(path)

    def test_non_fixture_words_rejected(self):
        with self.assertRaises(ValueError):
            make_note(0,'apple','blue')

if __name__=='__main__': unittest.main()
