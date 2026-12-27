import copy
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"scripts"))
import hook_review as h


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "local codec tools required")
class HookQA(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.root = Path(cls.tmp.name)
        cls.source = cls.root/"source.mp4"
        cls.export = cls.root/"export.mp4"
        subprocess.run(["ffmpeg","-v","error","-f","lavfi","-i","color=c=blue:s=320x180:r=24:d=8",
                        "-c:v","libx264","-threads","1","-pix_fmt","yuv420p","-an",str(cls.source)],check=True)
        subprocess.run(["ffmpeg","-v","error","-i",str(cls.source),"-vf","scale=240:134",
                        "-c:v","libx264","-threads","1","-an",str(cls.export)],check=True)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def setUp(self):
        self.brief = h.read(ROOT/"examples/hook-brief-template.json")
        self.brief.update(source_approved=True, source_sha256=h.sha(self.source), source_reference="synthetic source",
                          brand_id="fictional", account_alias="fictional", viewer_goal="synthetic fixture")
        self.plan=h.create_plan(self.export,self.source,self.brief)
        self.review={"schema":"hook-editorial-review/1","candidate_digest":self.plan["candidate_digest"],
                     "export_sha256":self.plan["binding"]["export_sha256"],"selected_id":"example",
                     "review_mode":"human","human_review_completed":True,"reviewer":"synthetic test only",
                     "reviewed_at":"2026-12-27","timings":{k:{"second":s,"observation":"synthetic fixture assertion"}
                         for k,s in zip(("subject","promise","proof_preview","payoff"),(0,1,2,5))},
                     "criteria":{k:{"score":2,"evidence":"synthetic test assertion, not actual editorial proof"} for k in h.CRITERIA}}
    def analyze(self, **kwargs):
        return h.analyze(self.export,self.plan,self.review,source=self.source,**kwargs)
    def rehash(self):
        self.plan.pop("candidate_digest")
        self.plan["candidate_digest"]=h.digest(self.plan)
        self.review["candidate_digest"]=self.plan["candidate_digest"]
    def editor(self):
        self.plan["schema"]="hook-candidates/1"
        for key in ("source_input_sha256","plan_sha256","manifest_sha256","dedup_key"):
            self.plan["binding"][key]="a"*64
        self.rehash()
        return {"schema":"hook-review-receipt/1","binding":copy.deepcopy(self.plan["binding"]),
                "candidate_digest":self.plan["candidate_digest"], "selected_id":"example",
                "review_sha256":"b"*64,"scores":{k:2 for k in h.CRITERIA},
                "editorial_score":12,"timing_flags":[],"maximum_score":12,
                "status":"EDITORIAL HOOK REVIEW RECORDED — DRAFT ONLY","publish":"NOT AUTHORIZED"}
    def test_standalone(self):
        r=self.analyze();self.assertEqual(r["status"],"REVIEW_EVIDENCE_RECORDED")
        self.assertEqual(r["publish"],"NOT AUTHORIZED");self.assertEqual(r["duration_seconds"],8)
    def test_unapproved_source(self):
        self.brief["source_approved"]=False
        with self.assertRaises(h.Hold):h.create_plan(self.export,self.source,self.brief)
    def test_source_changed(self):
        with self.assertRaises(h.Hold):h.analyze(self.export,self.plan,self.review,source=self.export)
    def test_export_changed(self):
        with self.assertRaises(h.Hold):h.analyze(self.source,self.plan,self.review,source=self.source)
    def test_duplicate_hook(self):
        self.brief["variants"].append(copy.deepcopy(self.brief["variants"][0]))
        with self.assertRaises(h.Hold):h.create_plan(self.export,self.source,self.brief)
    def test_wrong_digest(self):
        self.plan["variants"][0]["text"]="Modified"
        with self.assertRaises(h.Hold):self.analyze()
    def test_duration_mismatch(self):
        self.plan["duration_seconds"]=20;self.rehash()
        with self.assertRaises(h.Hold):self.analyze()
    def test_fake_timing_window(self):
        self.plan["house_windows_seconds"]["subject_by"]=20;self.rehash()
        with self.assertRaises(h.Hold):self.analyze()
    def test_wrong_review_variant(self):
        self.review["selected_id"]="other"
        with self.assertRaises(h.Hold):self.analyze()
    def test_no_human(self):
        self.review["human_review_completed"]=False
        with self.assertRaises(h.Hold):self.analyze()
    def test_unobserved_phone(self):
        self.review["criteria"]["phone_accessibility"]["evidence"]=""
        with self.assertRaises(h.Hold):self.analyze()
    def test_critical_score_hold(self):
        self.review["criteria"]["truth_and_context"]["score"]=1
        self.assertIn("HOLD",self.analyze()["status"])
    def test_time_outside_video(self):
        self.review["timings"]["payoff"]["second"]=8
        with self.assertRaises(h.Hold):self.analyze()
    def test_payoff_before_promise(self):
        self.review["timings"]["payoff"]["second"]=0
        with self.assertRaises(h.Hold):self.analyze()
    def test_invalid_boolean(self):
        self.review["criteria"]["phone_accessibility"]["score"]=True
        with self.assertRaises(h.Hold):self.analyze()
    def test_delayed_pacing(self):
        self.review["timings"]["subject"]["second"]=4
        with self.assertRaises(h.Hold):self.analyze()
        self.review["pacing_exception"]="synthetic quiet pacing example"
        self.assertEqual(self.analyze()["timing_flags"],["subject later than house window"])
    def test_editor_receipt(self):
        receipt=self.editor()
        self.assertTrue(self.analyze(editor_receipt=receipt,review_sha256="b"*64)["editor_receipt_consistent"])
    def test_editor_receipt_wrong_review(self):
        receipt=self.editor()
        with self.assertRaises(h.Hold):self.analyze(editor_receipt=receipt,review_sha256="c"*64)
    def test_editor_receipt_disagreement(self):
        receipt=self.editor();receipt["editorial_score"]=8
        with self.assertRaises(h.Hold):self.analyze(editor_receipt=receipt,review_sha256="b"*64)
    def test_editor_receipt_wrong_scope(self):
        receipt=self.editor();receipt["binding"]["profile"]="youtube-short"
        with self.assertRaises(h.Hold):self.analyze(editor_receipt=receipt,review_sha256="b"*64)
    def test_no_overwrite(self):
        with self.assertRaises(h.Hold):h.write(self.export,{},[self.export])
    def test_short_profile(self):
        self.brief["profile"]="youtube-short";plan=h.create_plan(self.export,self.source,self.brief)
        self.assertEqual(plan["house_windows_seconds"]["subject_by"],1)
    def test_long_profile(self):
        self.brief["profile"]="youtube-long";plan=h.create_plan(self.export,self.source,self.brief)
        self.assertEqual(plan["house_windows_seconds"]["promise_by"],8)


if __name__=="__main__":
    unittest.main()
