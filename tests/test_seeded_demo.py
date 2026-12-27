import sys,unittest,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from demo_seeded_quality import *
@unittest.skipUnless(np is not None and Image is not None and np.__version__=="2.3.5" and Image.__version__=="13.0.0","qualified visual dependencies missing")
class Demo(unittest.TestCase):
    def test_spans_and_controls(self):
        self.assertEqual([active(i) for i in (0,12,24,36,48,65,66)],["control","blur","dark","crop","freeze","freeze","control"])
    def test_synthetic_reference_and_cross_flags(self):
        a=animation_input();b=make_seeds(a);r=evaluate(a,b,a.copy())
        self.assertEqual(r["restored_reference_exact_decoded_frames"],72);self.assertEqual(r["status"],"HOLD")
        self.assertEqual(r["summary"]["dark"]["hits_in_seed_span"],12)
        self.assertGreaterEqual(r["summary"]["freeze"]["hits_in_seed_span"],16)
        self.assertEqual(r["summary"]["blur"]["hits_in_control_span"],0)
    def test_no_automatic_restore_claim(self):
        a=animation_input();b=make_seeds(a)
        with self.assertRaises(RuntimeError):evaluate(a,b,b)
    def test_unqualified_camera_refused(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"unqualified.webm";p.write_bytes(b"not approved")
            with self.assertRaises(ValueError):camera_input(p)
if __name__=="__main__":unittest.main()
