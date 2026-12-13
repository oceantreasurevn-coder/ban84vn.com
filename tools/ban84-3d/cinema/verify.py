import subprocess
from pathlib import Path
import unittest,json,tempfile
from PIL import Image
from facts import load
from edit import script,bridge,D,FPS,S,BEAT,sfx
class Cinema(unittest.TestCase):
 def test_numbers_and_caption(self):
  d=load()
  self.assertEqual((d.capacity,d.needed,float(d.ratio)),(300,210,.7))
  self.assertEqual(script(d)[3][1][0],'70%')
 def test_verify_rounded_nights(self):
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp)/'p.json'; d=dict(rooms=10,days=30,fixedVnd=105_000_001,contributionVnd=500_000,illustrative=True)
   p.write_text(json.dumps(d))
   self.assertEqual(load(p).needed,211)
   p.write_text(json.dumps(d|{'days':31}))
   with self.assertRaises(ValueError):load(p)
 def test_cut_endpoints_and_continuity(self):
  old=Image.new('RGB',(180,320),'red'); new=Image.new('RGB',(180,320),'blue')
  for k in range(3):
   self.assertEqual(bridge(old,new,k,0).tobytes(),old.tobytes())
   self.assertEqual(bridge(old,new,k,1).tobytes(),new.tobytes())
   self.assertNotEqual(bridge(old,new,k,.5).tobytes(),old.tobytes())
  self.assertEqual(S[-1],D)
  self.assertEqual(D*FPS,720)
  self.assertEqual(len(BEAT),len(S)-2)
 def test_mix(self):
  import wave
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp)/'score.wav'; sfx(p)
   with wave.open(str(p)) as fd:
    self.assertEqual((fd.getframerate(),fd.getnchannels(),fd.getnframes()),(48000,2,48000*24))
if __name__=='__main__':unittest.main()
