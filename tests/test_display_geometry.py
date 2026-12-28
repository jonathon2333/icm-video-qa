"""Actual FFmpeg and explicit metadata controls, not creative orientation evaluation."""
import json,shutil,struct,subprocess,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from probe_media import display_geometry,analyze

def stream(angle,matrix,sar='1:1'):
 return {'width':320,'height':240,'sample_aspect_ratio':sar,'side_data_list':[{'side_data_type':'Display Matrix','rotation':angle,'displaymatrix':'\n'.join(f'{i:08x}: '+ ' '.join(map(str,row)) for i,row in enumerate(matrix))}]}
R90=[[0,-65536,0],[65536,0,0],[0,0,1073741824]]
class GeometryTests(unittest.TestCase):
 def test_plain(self):
  g,e=display_geometry({'width':320,'height':240,'sample_aspect_ratio':'1:1'});self.assertIsNone(e);self.assertEqual((g['display_width'],g['display_height'],g['display_aspect']),(320,240,'4/3'))
 def test_rotated_nonsquare_pixels(self):
  g,e=display_geometry(stream(90,R90,'2:1'));self.assertIsNone(e);self.assertEqual((g['display_width'],g['display_height'],g['display_aspect']),(240,320,'3/8'))
 def test_nonorthogonal_hold(self):
  self.assertIsNone(display_geometry(stream(45,R90))[0])
 def test_scale_and_reflection_hold(self):
  for matrix in ([[0,-131072,0],[131072,0,0],[0,0,1073741824]],[[0,65536,0],[65536,0,0],[0,0,1073741824]]):
   self.assertIsNone(display_geometry(stream(90,matrix))[0])
 def test_conflicting_tag_hold(self):
  s=stream(90,R90);s['tags']={'rotate':'180'};self.assertIsNone(display_geometry(s)[0])
 def test_legacy_tag_hold(self):
  self.assertIsNone(display_geometry({'width':320,'height':240,'tags':{'rotate':'90'}})[0])
 def test_missing_matrix_hold(self):
  s=stream(90,R90);del s['side_data_list'][0]['displaymatrix'];self.assertIsNone(display_geometry(s)[0])

@unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'),'FFmpeg unavailable')
class EncodedGeometryTests(unittest.TestCase):
 def test_real_rotation_fixture(self):
  h=subprocess.run(['ffmpeg','-hide_banner','-h','full'],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,check=True,text=True)
  if '-display_rotation' not in h.stdout:self.skipTest('FFmpeg lacks display_rotation fixture authoring; encoded test HOLD')
  with tempfile.TemporaryDirectory() as d:
   d=Path(d);base=d/'flat.mp4';rot=d/'rotated.mp4';png=d/'frame.png'
   subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','testsrc2=size=320x240:rate=12','-t','1','-c:v','libx264','-pix_fmt','yuv420p',str(base)],check=True)
   subprocess.run(['ffmpeg','-v','error','-display_rotation','90','-i',str(base),'-c','copy',str(rot)],check=True)
   subprocess.run(['ffmpeg','-v','error','-i',str(rot),'-frames:v','1',str(png)],check=True)
   self.assertEqual(struct.unpack('>II',png.read_bytes()[16:24]),(240,320))
   for i,(w,h,a,expected) in enumerate([(320,240,'4:3',False),(240,320,'3:4',True)]):
    r=analyze(rot,{'width':w,'height':h,'display_aspect':a},d/f'review{i}')
    self.assertEqual([r['metrics'][k]['value'] for k in ('width_matches','height_matches','aspect_ratio_matches')],[expected]*3)
