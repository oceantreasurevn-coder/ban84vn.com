import json
from fractions import Fraction
from pathlib import Path
import tempfile
import unittest
import render

class StudioTest(unittest.TestCase):
    def setUp(self):
        self.demo = render.ROOT / "pilot.json"
        self.d = render.model(self.demo)
    def test_break_even(self):
        self.assertEqual((self.d["cap"], self.d["needed"],self.d["ratio"]), (300,210,Fraction(7,10)))
        self.assertIn("70%",render.storyboard(self.d)[3][1][1])
    def test_round_whole_nights(self):
        base = json.loads(self.demo.read_text())
        with tempfile.TemporaryDirectory() as tmp:
            brief = Path(tmp) / "input.json"
            brief.write_text(json.dumps(base | {"fixedVnd": 105000001}))
            self.assertEqual(render.model(brief)["needed"],211)
            brief.write_text(json.dumps(base | {"contributionVnd": 0}))
            with self.assertRaises(ValueError):
                render.model(brief)
            brief.write_text(json.dumps(base | {"illustrative": False}))
            with self.assertRaises(ValueError):
                render.model(brief)
    def test_geometry_and_caption_deterministic(self):
        cap = render.storyboard(self.d)
        for i,t in enumerate([1.6,3.2,4.1,4.7]):
            a = render.mainframe((360,640),i,t,self.d,None,cap)
            b = render.mainframe((360,640),i,t,self.d,None,cap)
            self.assertEqual(a.tobytes(),b.tobytes())
            self.assertEqual(a.size,(360,640))
    def test_timing(self):
        self.assertEqual(render.SHOTS,(0,5,10.5,17,24))

if __name__ == '__main__':
    unittest.main()
