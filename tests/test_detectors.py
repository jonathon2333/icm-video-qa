import sys,tempfile,unittest,shutil,subprocess,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from detectors import *
class Logic(unittest.TestCase):
    def test_phrase_case_punctuation(self): self.assertTrue(contains_phrase("The LEFT, Board!", "left board"))
    def test_no_partial_word(self): self.assertFalse(contains_phrase("keywords", "word"))
    def test_scene_log(self): self.assertEqual(parse_scene_log("foo pts_time:1.5 bar\npts_time:4"),[1.5,4.0])
    def test_invalid_threshold(self):
        with self.assertRaises(ValueError):positive(float("nan"))
    def test_parse_tsv_word(self):
        t="level\tleft\ttop\twidth\theight\tconf\ttext\n5\t2\t3\t4\t5\t97.1\tHello\n"
        self.assertEqual(parse_tsv(t)[0]["box_px"],[2,3,4,5])
    def test_missing_and_extra(self):
        r=match_reference([{"text":"hello there hello there"}],["hello there","good bye"])
        self.assertEqual(len(r["missing_exact_candidates"]),1);self.assertEqual(len(r["extra_exact_candidates"]),1)
    def test_intentional_repeat(self):
        r=match_reference([{"text":"hello hello"}],["hello","hello"])
        self.assertFalse(r["extra_exact_candidates"])
    def test_timed_reference(self):
        r=compare_timed_reference([{"words":[{"word":"hello","start":1.2,"end":1.5}]}],[{"text":"hello","start_s":1.0,"end_s":1.6},{"text":"bye","start_s":2,"end_s":3}]);self.assertEqual(r[0]["start_offset_s"],.2);self.assertEqual(r[1]["status"],"HOLD_NO_EXACT_ASR_MATCH")
    def test_model_hash_fails_closed(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):verify_model(Path(d),{"revision":"1","files":{"model.bin":"0"*64,"config.json":"0"*64,"tokenizer.json":"0"*64}})
@unittest.skipUnless(shutil.which("ffmpeg"),"FFmpeg missing")
class SyntheticMedia(unittest.TestCase):
    def test_scene_known_cut_and_freeze(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"known-cut.mp4"
            command(["ffmpeg","-v","error","-f","lavfi","-i","color=red:s=320x180:r=12:d=3","-f","lavfi","-i","color=blue:s=320x180:r=12:d=3","-filter_complex","[0:v][1:v]concat=n=2:v=1:a=0","-c:v","libx264","-pix_fmt","yuv420p",str(p)])
            r=scene_ffmpeg(p,.1);self.assertTrue(any(abs(x-3)<.1 for x in r["cuts_s"]))
            f=freeze_ffmpeg(p,.003,1.0);self.assertTrue(f["starts_s"]);self.assertEqual(f["status"],"REVIEW_CANDIDATES")
    @unittest.skipUnless(shutil.which("tesseract") and Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf").is_file(),"Tesseract or fixture font missing")
    def test_known_ocr_text(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"text.mp4"
            command(["ffmpeg","-v","error","-f","lavfi","-i","color=white:s=640x360:r=12:d=1","-vf","drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf:text=TEST BOARD:fontcolor=black:fontsize=45:x=30:y=30","-c:v","libx264",str(p)])
            self.assertTrue(ocr(p,[.2],640,"TEST BOARD")["samples"][0]["phrase_detected"])
if __name__=="__main__":unittest.main()
