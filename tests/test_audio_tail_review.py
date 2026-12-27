import array, json, math, shutil, subprocess, sys, tempfile, unittest, wave
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from audio_tail_review import analyze, digest, tail_stats, validate_plan

class AudioTailUnit(unittest.TestCase):
    def test_hash_bound(self):
        with self.assertRaises(ValueError):validate_plan({'artifact_sha256':'b'*64},'a'*64)
    def test_invalid_and_nonfinite_plan(self):
        for v in [True,float('nan'),0,100]:
            with self.subTest(v=v),self.assertRaises(ValueError):
                validate_plan({'artifact_sha256':'a'*64,'tail_duration_s':v,'max_peak_dbfs':-55,'timing_tolerance_s':.05},'a'*64)
    def test_stereo_peak_not_rms_and_exact_count(self):
        with tempfile.TemporaryDirectory() as t:
            path=Path(t)/'x.f32';vals=array.array('f',[0.,0.]*800+[0.,.25]+[0.,0.]*799)
            if sys.byteorder!='little':vals.byteswap()
            path.write_bytes(vals.tobytes())
            r=tail_stats(path,2,8000,.1)
            self.assertAlmostEqual(r['tail_peak_dbfs'],-12.0412,4)
            self.assertIsNone(r['per_channel_peak_dbfs'][0]);self.assertEqual(r['tail_samples'],1600)
            self.assertLess(r['tail_rms_dbfs'],-40)
    def test_silence_serializable_and_short(self):
        with tempfile.TemporaryDirectory() as t:
            path=Path(t)/'x.f32';path.write_bytes(bytes(800*4))
            r=tail_stats(path,1,8000,.1);self.assertTrue(r['exact_digital_silence']);self.assertIsNone(r['tail_peak_dbfs'])
            json.dumps(r,allow_nan=False)
            with self.assertRaises(ValueError):tail_stats(path,1,8000,.2)
    def test_incomplete_pcm(self):
        with tempfile.TemporaryDirectory() as t:
            path=Path(t)/'x.f32';path.write_bytes(b'123')
            with self.assertRaises(ValueError):tail_stats(path,1,8000,.1)
    def test_nonfinite_pcm(self):
        with tempfile.TemporaryDirectory() as t:
            path=Path(t)/'x.f32';a=array.array('f',[float('nan')]*800)
            if sys.byteorder!='little':a.byteswap()
            path.write_bytes(a.tobytes())
            with self.assertRaises(ValueError):tail_stats(path,1,8000,.1)

@unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'),'FFmpeg needed')
class EncodedTailTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.d=Path(cls.tmp.name);rate=16000
        for name,mode,n in [('quiet','quiet',rate*2),('loud','loud',rate*2),('short','short',rate)]:
            wav=cls.d/(name+'.wav');out=cls.d/(name+'.mov')
            samples=array.array('h')
            for i in range(n):
                value=int(7000*math.sin(i*2*math.pi*440/rate)) if i<(rate*3//2) or mode=='loud' else 0
                samples.extend((value,value))
            if sys.byteorder!='little':samples.byteswap()
            with wave.open(str(wav),'wb') as w:w.setparams((2,2,rate,0,'NONE','not compressed'));w.writeframes(samples.tobytes())
            subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=c=black:s=128x72:r=25:d=2','-i',str(wav),'-c:v','mpeg4','-c:a','pcm_s16le',str(out)],check=True)
        subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=c=black:s=128x72:r=25:d=2','-c:v','mpeg4','-an',str(cls.d/'silent-video.mov')],check=True)
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def result(self,name):
        p=self.d/(name+'.mov');return analyze(p,{'artifact_sha256':digest(p),'tail_duration_s':.25,'max_peak_dbfs':-55,'timing_tolerance_s':.05})
    def test_quiet_tail_technical_only(self):
        r=self.result('quiet');self.assertEqual(r['technical_status'],'TAIL_WITHIN_DECLARED_LIMIT_REVIEW');self.assertTrue(r['metrics']['exact_digital_silence']);self.assertEqual(r['editorial_status'],'HOLD_SPEECH_BOUNDARY_UNVERIFIED')
    def test_loud_tail(self):
        r=self.result('loud');self.assertEqual(r['technical_status'],'TAIL_EXCEEDS_DECLARED_LIMIT_REVIEW');self.assertGreater(r['metrics']['tail_peak_dbfs'],-20)
    def test_short_audio_holds_even_when_measured(self):
        r=self.result('short');self.assertEqual(r['technical_status'],'HOLD');self.assertGreater(r['metrics']['av_end_delta_s'],.9)
    def test_no_audio_hold(self):
        r=self.result('silent-video');self.assertEqual(r['technical_status'],'HOLD');self.assertIn('exactly one audio',r['reason'])
if __name__=='__main__':unittest.main()
