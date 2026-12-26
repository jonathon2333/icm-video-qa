#!/usr/bin/env python3
import json,sys,tempfile,unittest,subprocess,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from qa_matrix import controls,cases,selftest,decide,digest,review,safe_receipt
from probe_media import analyze
class RuleTests(unittest.TestCase):
 def test_case_counts(self):
  self.assertEqual(len(controls()),200);self.assertEqual(len({x['case_id'] for x in cases()}),1000)
 def test_fixture_routing(self):
  r=selftest();self.assertEqual(r['matched'],1000);self.assertEqual(r['distribution'],{'PASS':400,'FAIL':200,'HOLD':400})
 def test_wrong_types_nonfinite(self):
  c=next(x for x in controls() if x['metric']=='duration_error_seconds');case=next(x for x in cases() if x['control_id']==c['control_id']);e=case['evidence'].copy()
  for v in (True,'0',float('nan'),float('inf')):
   e['value']=v;self.assertEqual(decide(c,e,case['artifact_sha256'])[0],'HOLD')
 def test_missing_review(self):
  c=next(x for x in controls() if x['mode']=='human');case=next(x for x in cases() if x['control_id']==c['control_id']);e=case['evidence'].copy();e['reviewer_approved']=False
  self.assertEqual(decide(c,e,case['artifact_sha256'])[0],'HOLD')
 def test_na_explicit(self):
  c=controls()[0];case=next(x for x in cases() if x['control_id']==c['control_id']);e=case['evidence'].copy();e.update(scope='not_applicable',na_reason='No source asset expected in this selected profile',na_approved_by='reviewer')
  self.assertEqual(decide(c,e,case['artifact_sha256'])[0],'HOLD')
  self.assertEqual(decide(c,e,case['artifact_sha256'],allow_na=True)[0],'NA')
 def test_stale_receipt(self):
  with tempfile.TemporaryDirectory() as d:
   d=Path(d);p=d/'artifact';p.write_bytes(b'fixture blob');s=digest(p);c=controls()[0];r=d/'receipt.json';r.write_text(json.dumps({'artifact_sha256':s,'execution_scope':'actual local measurement','metrics':{c['metric']:{'value':True}}}))
   e={'control_id':c['control_id'],'metric':c['metric'],'value':True,'artifact_sha256':s,'conflict':False,'scope':'applicable','evidence_kind':'local-measurement','receipt_path':r.name,'receipt_sha256':digest(r)}
   self.assertTrue(safe_receipt(d,e));e['value']=False;self.assertFalse(safe_receipt(d,e));e['value']=True
   e['receipt_path']='../outside';self.assertFalse(safe_receipt(d,e));e['receipt_path']=r.name
   r.write_text('corrupted');self.assertFalse(safe_receipt(d,e))
 def test_missing_and_duplicate_evidence_hold(self):
  with tempfile.TemporaryDirectory() as d:
   d=Path(d);p=d/'file';p.write_bytes(b'fixture');f=d/'obs.json';f.write_text(json.dumps({'artifact_sha256':digest(p),'execution_scope':'actual','observations':[]}))
   r=review(p,f,None);self.assertEqual(r['counts'],{'HOLD':200});self.assertEqual(r['release_review'],'HOLD')
   f.write_text(json.dumps({'artifact_sha256':digest(p),'execution_scope':'synthetic fixtures','observations':[]}))
   with self.assertRaises(ValueError):review(p,f,None)
 def test_exact_artifact_hash(self):
  with tempfile.TemporaryDirectory() as d:
   d=Path(d);p=d/'file';p.write_bytes(b'a');f=d/'obs.json';f.write_text(json.dumps({'artifact_sha256':digest(p),'execution_scope':'actual','observations':[]}))
   p.write_bytes(b'b')
   with self.assertRaises(ValueError):review(p,f,None)

@unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'),'FFmpeg unavailable — fixture integration HOLD')
class MediaTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.tmp=tempfile.TemporaryDirectory();cls.d=Path(cls.tmp.name);cls.good=cls.d/'moving.mp4';cls.black=cls.d/'black.mp4';cls.static=cls.d/'static.mp4'
  def enc(p,video,audio=False):
   c=['ffmpeg','-v','error','-y','-f','lavfi','-i',video]
   if audio:c+=['-f','lavfi','-i','sine=frequency=1000:sample_rate=48000:duration=2','-c:a','aac']
   c+=['-t','2','-c:v','libx264','-pix_fmt','yuv420p','-movflags','+faststart',str(p)]
   subprocess.run(c,check=True,timeout=40)
  enc(cls.good,'testsrc2=size=320x240:rate=12:duration=2',True)
  enc(cls.black,'color=c=black:s=320x240:r=12:d=2')
  enc(cls.static,'color=c=blue:s=320x240:r=12:d=2')
  cls.profile={'expected_sha256':digest(cls.good),'duration_seconds':2,'expected_frames':24,'width':320,'height':240,'fps':'12','cadence':'CFR','display_aspect':'4:3','container':'mp4','video_codec':'h264','audio_codec':'aac','pixel_format':'yuv420p','audio_required':True,'channels':1,'max_bytes':5000000,'expected_stream_count':2,'inspect_black_frames':True,'measure_pcm_clipping':True,'measure_duration_delta':True,'motion_spans':[[0,24]]}
  cls.good_receipt=analyze(cls.good,cls.profile,cls.d/'good-run')
  bad={**cls.profile,'expected_sha256':'0'*64,'duration_seconds':3,'expected_frames':36,'width':1920,'height':1080,'fps':'24','display_aspect':'16:9','video_codec':'vp9','pixel_format':'yuv444p','audio_required':False,'max_bytes':1,'expected_stream_count':1}
  cls.bad_receipt=analyze(cls.good,bad,cls.d/'wrong-profile-run')
  cls.black_receipt=analyze(cls.black,{'inspect_black_frames':True,'audio_required':False},cls.d/'black-run')
  cls.black_exempt=analyze(cls.black,{'inspect_black_frames':True,'intentional_black_spans':[[0,24]],'audio_required':False},cls.d/'black-intentional')
  cls.static_receipt=analyze(cls.static,{'static_spans':[[0,24]],'motion_spans':[[0,24]]},cls.d/'static-run')
 @classmethod
 def tearDownClass(cls):cls.tmp.cleanup()
 def val(self,run,metric):return run['metrics'][metric]['value']
 def test_hash_identity(self):self.assertTrue(self.val(self.good_receipt,'export_hash_matches'));self.assertFalse(self.val(self.bad_receipt,'export_hash_matches'))
 def test_duration_measure(self):self.assertAlmostEqual(self.val(self.good_receipt,'duration_error_seconds'),0,places=3);self.assertGreater(self.val(self.bad_receipt,'duration_error_seconds'),.9)
 def test_width(self):self.assertTrue(self.val(self.good_receipt,'width_matches'));self.assertFalse(self.val(self.bad_receipt,'width_matches'))
 def test_height(self):self.assertTrue(self.val(self.good_receipt,'height_matches'));self.assertFalse(self.val(self.bad_receipt,'height_matches'))
 def test_fps(self):self.assertTrue(self.val(self.good_receipt,'frame_rate_matches'));self.assertFalse(self.val(self.bad_receipt,'frame_rate_matches'))
 def test_aspect(self):self.assertTrue(self.val(self.good_receipt,'aspect_ratio_matches'));self.assertFalse(self.val(self.bad_receipt,'aspect_ratio_matches'))
 def test_frame_count(self):self.assertTrue(self.val(self.good_receipt,'frame_count_matches'));self.assertFalse(self.val(self.bad_receipt,'frame_count_matches'))
 def test_cadence(self):self.assertEqual(self.val(self.good_receipt,'unplanned_timestamp_gaps'),0);self.assertEqual(self.val(self.bad_receipt,'unplanned_timestamp_gaps'),23)
 def test_monotonic(self):self.assertEqual(self.val(self.good_receipt,'nonmonotonic_pts'),0)
 def test_codec(self):self.assertTrue(self.val(self.good_receipt,'video_codec_matches'));self.assertFalse(self.val(self.bad_receipt,'video_codec_matches'))
 def test_pixel_format(self):self.assertTrue(self.val(self.good_receipt,'pixel_format_matches'));self.assertFalse(self.val(self.bad_receipt,'pixel_format_matches'))
 def test_container(self):self.assertTrue(self.val(self.good_receipt,'container_matches'))
 def test_audio_presence(self):self.assertTrue(self.val(self.good_receipt,'audio_presence_matches'));self.assertFalse(self.val(self.bad_receipt,'audio_presence_matches'))
 def test_file_size(self):self.assertEqual(self.val(self.good_receipt,'file_size_over_limit_bytes'),0);self.assertGreater(self.val(self.bad_receipt,'file_size_over_limit_bytes'),0)
 def test_stream_count(self):self.assertEqual(self.val(self.good_receipt,'unplanned_stream_count'),0);self.assertEqual(self.val(self.bad_receipt,'unplanned_stream_count'),1)
 def test_black_frame_detection(self):self.assertEqual(self.val(self.good_receipt,'unplanned_black_frames'),0);self.assertEqual(self.val(self.black_receipt,'unplanned_black_frames'),24)
 def test_intentional_black(self):self.assertEqual(self.val(self.black_exempt,'unplanned_black_frames'),0)
 def test_static_hold_triage(self):self.assertEqual(self.static_receipt['diagnostics']['static_hold_luma_triage'][0]['frames'],24);self.assertLess(self.static_receipt['diagnostics']['static_hold_luma_triage'][0]['max_mean_abs_luma_difference'],1)
 def test_duplicate_triage(self):self.assertGreater(self.static_receipt['diagnostics']['exact_duplicate_runs_in_motion_spans'],0)
 def test_audio_decode_and_pcm(self):self.assertEqual(self.val(self.good_receipt,'audio_decode_errors'),0);self.assertAlmostEqual(self.val(self.good_receipt,'clipped_sample_fraction'),0);self.assertTrue(self.val(self.good_receipt,'audio_codec_matches'))
 def test_av_duration_distinct_from_sync(self):self.assertLess(self.val(self.good_receipt,'unplanned_av_duration_delta_seconds'),.1);self.assertNotIn('initial_av_offset_abs_ms',self.good_receipt['metrics'])
 def test_analysis_never_authorizes_release(self):
  r=review(self.good,self.d/'good-run/observations.json',None);self.assertGreater(r['counts']['PASS'],10);self.assertGreater(r['counts']['HOLD'],100);self.assertEqual(r['release_review'],'HOLD')
if __name__=='__main__':unittest.main(verbosity=2)
