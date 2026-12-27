import sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from regression_report import compare_guards,validate_issue,verify_evidence
from visual_continuity import phone_clearance,valid_quad,rectify,planar_pair,difference,camera_metrics,np,Image
from detectors import digest
class Reports(unittest.TestCase):
    def test_packet_guards(self):
        r=compare_guards(["x","y"],["x","z"],[{"id":"a","before_packet_span":[0,1],"after_packet_span":[0,1]}]);self.assertEqual(r[0]["status"],"PASS_PACKET_PAYLOAD_PARITY")
        r=compare_guards(["x","y"],["x","z"],[{"id":"a","before_packet_span":[0,2],"after_packet_span":[0,2]}]);self.assertEqual(r[0]["status"],"HOLD_PACKET_DIFFERENCE")
    def test_guard_range(self):
        with self.assertRaises(ValueError):compare_guards(["x"],["x"],[{"id":"a","before_packet_span":[0,2],"after_packet_span":[0,1]}])
    def test_issues_require_fields(self):
        with self.assertRaises(ValueError):validate_issue({"id":"x"})
    def test_receipt_tampering(self):
        with tempfile.TemporaryDirectory() as d:
            r=Path(d);p=r/"e";p.write_text("a");ref=[{"path":"e","sha256":digest(p)}];verify_evidence(r,ref);p.write_text("b")
            with self.assertRaises(ValueError):verify_evidence(r,ref)
    def test_phone_safe(self):
        p=phone_clearance([{"label":"inside","box_px":[20,20,10,10]},{"label":"outside","box_px":[0,0,3,3]}],[10,10,90,90],[100,100])
        self.assertTrue(p["boxes"][0]["within_declared_safe"]);self.assertFalse(p["boxes"][1]["within_declared_safe"])
@unittest.skipUnless(np is not None and Image is not None and np.__version__=="2.3.5" and Image.__version__=="13.0.0","qualified visual dependencies missing")
class SyntheticVisual(unittest.TestCase):
    def test_unobserved_and_offscreen_hold(self):
        im=Image.new("RGB",(100,100));q=[[0,0],[99,0],[99,99],[0,99]]
        self.assertEqual(planar_pair(im,im,q,q,False)["status"],"HOLD_UNOBSERVED_CORNERS")
        self.assertEqual(planar_pair(im,im,q,[[0,0],[150,0],[150,50],[0,50]],True)["status"],"HOLD_INVALID_GEOMETRY")
    def test_moving_fixed_texture(self):
        from PIL import ImageDraw
        tex=Image.new("RGB",(80,80),"#28634c");d=ImageDraw.Draw(tex);d.rectangle((20,20,60,60),fill="white")
        a=Image.new("RGB",(160,160));b=a.copy();a.paste(tex,(10,20));b.paste(tex,(50,60))
        q1=[[10,20],[89,20],[89,99],[10,99]];q2=[[50,60],[129,60],[129,139],[50,139]]
        r=planar_pair(a,b,q1,q2,True)
        self.assertGreater(r["mean_corner_displacement_px"],50);self.assertLess(r["rectified_residual"]["mean_absolute_rgb_0_255"],1)
    def test_known_perspective_fixture(self):
        from PIL import ImageDraw
        tex=Image.new("RGB",(80,80),"#28634c");ImageDraw.Draw(tex).rectangle((25,25,55,55),fill="white")
        a=Image.new("RGB",(180,180));a.paste(tex,(10,10))
        H=np.array([[1.05,.18,25],[.08,1.05,20],[.001,.0005,1.]])
        inv=np.linalg.inv(H);inv/=inv[2,2]
        b=tex.transform((180,180),Image.Transform.PERSPECTIVE,inv.flatten()[:8],Image.Resampling.BICUBIC)
        src=np.array([[0,0,1],[79,0,1],[79,79,1],[0,79,1]],float).T;out=H@src;qb=(out[:2]/out[2]).T
        qa=[[10,10],[89,10],[89,89],[10,89]]
        r=planar_pair(a,b,qa,qb.tolist(),True)
        self.assertLess(r["rectified_residual"]["mean_absolute_rgb_0_255"],5)
    def test_occlusion_and_source_guard_residual(self):
        a=Image.new("RGB",(80,80),"white");b=a.copy()
        from PIL import ImageDraw
        ImageDraw.Draw(b).rectangle((30,30,49,49),fill="black")
        self.assertGreater(difference(a,b,[25,25,55,55])["fraction_any_channel_over_threshold"],.4)
        self.assertEqual(difference(a,b,[0,0,20,20])["mean_absolute_rgb_0_255"],0)
    def test_camera_dark_bright_and_focus(self):
        from PIL import ImageFilter
        black=Image.new("RGB",(64,64),"black");white=Image.new("RGB",(64,64),"white")
        self.assertEqual(camera_metrics(black)["dark_fraction_le16"],1);self.assertEqual(camera_metrics(white)["near_white_fraction_ge239"],1)
        a=(np.indices((64,64)).sum(axis=0)%2*255).astype("uint8");sharp=Image.fromarray(a).convert("RGB");blur=sharp.filter(ImageFilter.GaussianBlur(2))
        self.assertGreater(camera_metrics(sharp)["laplacian_variance"],camera_metrics(blur)["laplacian_variance"])
if __name__=="__main__":unittest.main()
