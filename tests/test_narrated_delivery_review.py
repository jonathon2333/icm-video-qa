import copy,json,subprocess,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import narrated_delivery_review as n
import probe_media
def fixture(path,geometry,drop=False):
    v='testsrc2=size='+geometry+':rate=12:duration=2'
    a='sine=frequency=440:sample_rate=48000:duration=2'
    args=['ffmpeg','-v','error','-f','lavfi','-i',v,'-f','lavfi','-i',a]
    if drop:args+=['-af',"volume=volume='if(lt(t,1),1,0.1)':eval=frame"]
    subprocess.run(args+['-c:v','libx264','-pix_fmt','yuv420p','-c:a','aac','-shortest',str(path)],check=True)

class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory(); cls.root=Path(cls.temp.name)
        cls.source=cls.root/'source.mp4';cls.good=cls.root/'good.mp4';cls.vertical=cls.root/'vertical.mp4';cls.drop=cls.root/'drop.mp4'
        fixture(cls.source,'320x180');fixture(cls.good,'320x180');fixture(cls.vertical,'180x320');fixture(cls.drop,'320x180',True)
    @classmethod
    def tearDownClass(cls):cls.temp.cleanup()
    def plan(self,p):
        return {'schema':'narrated-delivery-plan/1','source_sha256':n.digest(self.source),'export_sha256':n.digest(p),'source_approved':True,
          'destination':{'name':'fictional landscape','source_reference':'fictional fixture policy','reviewer':'synthetic','checked_at':'fixture-only','orientation':'landscape','aspect':'16:9','container':'mp4','video_codec':'h264','audio_codec':'aac','max_duration_exclusive_s':3,'max_bytes_exclusive':5000000},
          'timing':{'onset_tolerance_s':.15,'cues':[{'id':'A','spoken_onset_bounds_s':[.48,.52],'visual_onset_bounds_s':[.50,.53],'source_kind':'manual-reviewed','reviewer_confirmed':True}]},
          'motion_spans':[{'span_s':[0,2],'review_mode':'human','complete':True,'checks':dict.fromkeys(('natural_speed','stable_identity','contact_and_weight','action_matches_cue'),'PASS')}],
          'audio':{'active_windows_s':[[.2,.7],[1.2,1.7]],'max_rms_spread_db':4,'human_listening_confirmed':True,'review_mode':'human'},
          'creative':{'review_mode':'human','complete':True,'reviewer':'synthetic fixture not actual human','score':93},'mandatory_ledger_status':'PASS'}
    def check(self,p,update=None):
        q=self.plan(p)
        if update:update(q)
        return n.analyze(self.source,p,q)
    def test_control(self):
        r=self.check(self.good);self.assertEqual(r['decision'],'READY_FOR_INDEPENDENT_REVIEW');self.assertEqual(r['release_status'],'HOLD');self.assertFalse(r['publication_authorized'])
    def test_actual_vertical(self):self.assertEqual(self.check(self.vertical)['issues']['destination'],'FAIL')
    def test_actual_audio_drop(self):self.assertEqual(self.check(self.drop)['issues']['audio_consistency'],'FAIL_CANDIDATE')
    def test_early(self):self.assertEqual(self.check(self.good,lambda q:q['timing']['cues'][0].update(visual_onset_bounds_s=[.1,.15]))['issues']['cues']['A'],'FAIL_CANDIDATE_EARLY')
    def test_late(self):self.assertEqual(self.check(self.good,lambda q:q['timing']['cues'][0].update(visual_onset_bounds_s=[.8,.85]))['issues']['cues']['A'],'FAIL_CANDIDATE_LATE')
    def test_uncertain(self):self.assertEqual(self.check(self.good,lambda q:q['timing']['cues'][0].update(visual_onset_bounds_s=[.2,.8]))['issues']['cues']['A'],'HOLD')
    def test_asr(self):self.assertEqual(self.check(self.good,lambda q:q['timing']['cues'][0].update(source_kind='offline-asr-candidate'))['issues']['cues']['A'],'HOLD')
    def test_motion_missing(self):self.assertEqual(self.check(self.good,lambda q:q['motion_spans'][0].update(complete=False))['issues']['motion'],['HOLD'])
    def test_motion_fail(self):self.assertEqual(self.check(self.good,lambda q:q['motion_spans'][0]['checks'].update(contact_and_weight='FAIL'))['issues']['motion'],['FAIL'])
    def test_human_listen_missing(self):self.assertEqual(self.check(self.good,lambda q:q['audio'].update(human_listening_confirmed=False))['issues']['human_listening'],'HOLD')
    def test_score_100_cannot_override(self):
        def upd(q):q['creative']['score']=100;q['mandatory_ledger_status']='HOLD'
        self.assertEqual(self.check(self.good,upd)['decision'],'HOLD_OR_FAIL')
    def test_score_89(self):self.assertEqual(self.check(self.good,lambda q:q['creative'].update(score=89))['issues']['creative'],'FAIL')
    def test_stale_hash(self):self.assertIn('hash mismatch',self.check(self.good,lambda q:q.update(export_sha256='0'*64))['reason'])
    def test_duration_exact_excluded(self):self.assertEqual(self.check(self.good,lambda q:q['destination'].update(max_duration_exclusive_s=2))['issues']['destination'],'FAIL')
    def test_size_exact_excluded(self):self.assertEqual(self.check(self.good,lambda q:q['destination'].update(max_bytes_exclusive=self.good.stat().st_size))['issues']['destination'],'FAIL')
    def test_missing_contract(self):self.assertIn('missing checked_at',self.check(self.good,lambda q:q['destination'].pop('checked_at'))['reason'])
    def test_duplicate_cue(self):self.assertIn('duplicate',self.check(self.good,lambda q:q['timing']['cues'].append(copy.deepcopy(q['timing']['cues'][0])))['reason'])
    def test_baseline_before_audio_and_cues(self):
        # Same authorized synthetic files. Existing mechanical probe has no
        # RMS-window or onset-map metric; absence is a coverage gap, not PASS.
        profile={'width':320,'height':180,'audio_required':True,'measure_pcm_clipping':True}
        a=probe_media.analyze(self.good,profile,self.root/'baseline-good')
        b=probe_media.analyze(self.drop,profile,self.root/'baseline-drop')
        self.assertEqual(a['metrics']['audio_decode_errors']['value'],0)
        self.assertEqual(b['metrics']['audio_decode_errors']['value'],0)
        self.assertNotIn('active_window_rms_spread_db',b['metrics'])
        self.assertNotIn('cue_onset_delta',a['metrics'])
        self.assertEqual(self.check(self.drop)['issues']['audio_consistency'],'FAIL_CANDIDATE')
if __name__=='__main__':unittest.main()
