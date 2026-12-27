import sys, unittest, tempfile, subprocess, shutil, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
from freeze_review import pair_intervals,classify,validate_plan,parse_events
from detectors import freeze_ffmpeg
A="a"*64
def plan(*spans):
    return {"artifact_sha256":A,"declared_holds":[{"start_s":a,"end_s":b,"reason":"reading"} for a,b in spans]}
class Logic(unittest.TestCase):
    def test_paired_tail(self):
        r=pair_intervals([2,7,13],[5,11],[3,4]);self.assertIsNone(r[-1]["end_s"]);self.assertEqual(r[1]["duration_s"],4)
    def test_wholly_declared(self):
        r=classify(pair_intervals([2],[5],[3]),plan((2,5)),A)
        self.assertEqual(r["intervals"][0]["category"],"DECLARED_HOLD_REVIEW");self.assertEqual(r["status"],"REVIEW_REQUIRED")
    def test_partial(self):
        r=classify(pair_intervals([7],[11],[4]),plan((7,9)),A)["intervals"][0]
        self.assertEqual(r["category"],"PARTIAL_HOLD_REVIEW");self.assertEqual(r["uncovered"],[{"start_s":9,"end_s":11}])
    def test_unplanned(self):
        r=classify(pair_intervals([2],[5],[3]),plan((6,7)),A)["intervals"][0]
        self.assertEqual(r["uncovered"],[{"start_s":2,"end_s":5}]);self.assertEqual(r["category"],"UNPLANNED_FREEZE_REVIEW")
    def test_hold_hole(self):
        r=classify(pair_intervals([2],[8],[6]),plan((1,4),(5,9)),A)["intervals"][0]
        self.assertEqual(r["uncovered"],[{"start_s":4,"end_s":5}])
    def test_open_even_if_declared(self):
        r=classify(pair_intervals([2],[],[]),plan((2,8)),A)["intervals"][0]
        self.assertEqual(r["category"],"HOLD_OPEN_END");self.assertIsNone(r["uncovered"])
    def test_stale_hash(self):
        with self.assertRaises(ValueError):validate_plan(plan((1,2)),"b"*64)
    def test_invalid_hold(self):
        for x in (plan((1,3),(2,4)),plan((3,2)),plan((float("nan"),4)),plan((True,4))):
            with self.assertRaises(ValueError):validate_plan(x,A)
    def test_invalid_events(self):
        for x in (([1,2],[],[]),([1],[2],[7]),([1,2],[3,4],[2,2]),([1],[float("inf")],[1])):
            with self.assertRaises(ValueError):pair_intervals(*x)
    def test_ordered_scientific_time(self):
        r=parse_events("lavfi.freezedetect.freeze_start: 1e-05\nlavfi.freezedetect.freeze_duration: 2\nlavfi.freezedetect.freeze_end: 2.00001")
        self.assertEqual(r["start"],[.00001])
    def test_rounded_long_timestamps(self):
        self.assertEqual(pair_intervals([1000.001],[1002.0],[2.0])[0]["duration_s"],2.0)
    def test_malformed_event_order(self):
        for log in ("lavfi.freezedetect.freeze_end: 2", "lavfi.freezedetect.freeze_start: -2",
                    "lavfi.freezedetect.freeze_start: NaN", "lavfi.freezedetect.freeze_start: 0\nlavfi.freezedetect.freeze_duration: 3"):
            with self.assertRaises(ValueError):parse_events(log)
    def test_empty_plan_is_not_pass(self):
        r=classify(pair_intervals([],[],[]),plan(),A);self.assertEqual(r["status"],"REVIEW_REQUIRED")
@unittest.skipUnless(shutil.which("ffmpeg"),"FFmpeg missing")
class EncodedFixtures(unittest.TestCase):
    def test_original_held_out_animation(self):
        # Ten fps, exact lossless encoded moving pattern, a complete 3s hold,
        # a 4s event extending 2s beyond the declared hold, and an open tail.
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"held-out.mkv"; frames=[]
            for i in range(160):
                j=next((a for a,b in [(20,50),(70,110),(130,160)] if a<=i<b),i)
                frames.append(bytes(c for y in range(24) for x in range(40) for c in ((x+23*j)%256,(y*2+37*j)%256,((x+y)*2+61*j)%256)))
            subprocess.run(["ffmpeg","-v","error","-f","rawvideo","-pix_fmt","rgb24","-video_size","40x24","-r","10","-i","-","-an","-c:v","ffv1",str(p)],input=b"".join(frames),check=True)
            r=freeze_ffmpeg(p,.003,1)
            self.assertEqual(r["starts_s"],[2,7,13]);self.assertEqual(r["ends_s"],[5,11])
            h=plan((2,5),(7,9));h["artifact_sha256"]=r["sha256"]
            rows=classify(pair_intervals(r["starts_s"],r["ends_s"],r["durations_s"]),h,r["sha256"])["intervals"]
            self.assertEqual([x["category"] for x in rows],["DECLARED_HOLD_REVIEW","PARTIAL_HOLD_REVIEW","HOLD_OPEN_END"])
            self.assertEqual(rows[1]["uncovered"],[{"start_s":9,"end_s":11}])
if __name__=="__main__":unittest.main()
