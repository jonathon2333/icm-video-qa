import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from pacing_triage import summarize
class TestPacing(unittest.TestCase):
    def test_no_silence(self): self.assertEqual(summarize("ordinary diagnostic")["interval_count"],0)
    def test_short_natural_and_long_hold(self):
        r=summarize("silence_end: 4.8 | silence_duration: 1.0\nsilence_end: 11.5 | silence_duration: 4.0")
        self.assertEqual(r["interval_count"],2);self.assertEqual(r["long_count"],1);self.assertEqual(r["quiet_total_s"],5)
        self.assertEqual(r["intervals"][1]["start_s"],7.5)
    def test_exact_boundary_is_not_long(self):
        self.assertEqual(summarize("silence_end: 5.0 | silence_duration: 3.0")["long_count"],0)
    def test_invalid_thresholds(self):
        with self.assertRaises(ValueError):summarize("",4,3)
    def test_no_invented_defects(self):
        r=summarize("silence_end: 9.0 | silence_duration: 5.0");self.assertTrue(r["intervals"][0]["review_candidate"]);self.assertNotIn("defect",r)
if __name__=="__main__":unittest.main()
