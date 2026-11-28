import io,json,csv,re,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import numpy as np
import soundfile as sf
import app as server
from core import mono16,segment_audio,export_srt,export_csv,stamp,NAMES
class RobustnessTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.old=server.DATA;server.DATA=Path(self.tmp.name);self.client=server.app.test_client();self.h={'X-Requested-With':'SpeechTagger'}
 def tearDown(self):server.DATA=self.old;self.tmp.cleanup()
 def wav(self,x=None,sr=16000,subtype='PCM_16'):
  if x is None:x=.1*np.sin(2*np.pi*220*np.arange(sr*2)/sr)
  b=io.BytesIO();sf.write(b,x,sr,format='WAV',subtype=subtype);b.seek(0);return b
 def upload(self,**kwargs):return self.client.post('/api/projects',data={'audio':(self.wav(**kwargs),'test.wav'),'mode':'fixed'},headers=self.h)
 def test_malformed_and_wrong_extension(self):
  for payload,name in [(b'not a wave','bad.wav'),(b'not a wave','bad.mp3')]:
   r=self.client.post('/api/projects',data={'audio':(io.BytesIO(payload),name)},headers=self.h);self.assertEqual(r.status_code,400)
 def test_nonfinite_empty_and_excessive_duration(self):
  for x,sr,sub in [(np.array([np.nan]),16000,'FLOAT'),(np.array([],dtype=float),16000,'PCM_16'),(np.zeros(901),1,'PCM_16')]:
   r=self.upload(x=x,sr=sr,subtype=sub);self.assertEqual(r.status_code,400,r.data)
 def test_model_failure_retains_source_and_correction(self):
  r=self.upload();p=r.json;sid=p['segments'][0]['id'];self.client.patch(f"/api/projects/{p['id']}/segments/{sid}",json={'label':'happy'},headers=self.h)
  with patch.object(server,'load_model',side_effect=RuntimeError('Injected model unavailable for test')):server.analyze(p['id'])
  q=self.client.get('/api/projects/'+p['id']).json;self.assertEqual(q['status'],'error');self.assertIn('Injected',q['error']);self.assertEqual(q['segments'][0]['corrected_label'],'happy');self.assertNotIn('model_label',q['segments'][0]);self.assertTrue((server.DATA/p['id']/'source.wav').exists())
 def test_exports_exact_times_and_effective_labels(self):
  p=self.upload().json;s=p['segments'][0];sid=s['id'];self.client.patch(f"/api/projects/{p['id']}/segments/{sid}",json={'label':'surprised'},headers=self.h)
  q=self.client.get('/api/projects/'+p['id']).json
  srt=self.client.get(f"/api/projects/{p['id']}/export/srt").data.decode('utf-8');self.assertIn(stamp(s['start'])+' --> '+stamp(s['end']),srt);self.assertIn(NAMES['surprised'],srt)
  rows=list(csv.DictReader(io.StringIO(export_csv(q).lstrip('\ufeff'))));self.assertEqual(float(rows[0]['start_sec']),s['start']);self.assertEqual(rows[0]['effective_label'],'surprised')
 def test_resampling_phase_and_fixed_boundaries(self):
  t=np.arange(48000)/48000;x=.2*np.sin(2*np.pi*220*t);y=mono16(np.column_stack([x,-.5*x]),48000);self.assertEqual(len(y),16000);self.assertGreater(np.sqrt(np.mean(y*y)),.13)
  seg=segment_audio(np.ones(16000*9),'fixed');self.assertEqual(seg,[(0.,4.),(4.,8.),(8.,9.)])
 def test_invalid_labels_and_identifiers(self):
  p=self.upload().json;r=self.client.patch(f"/api/projects/{p['id']}/segments/1",json={'label':'made-up'},headers=self.h);self.assertEqual(r.status_code,400)
  self.assertEqual(self.client.get('/api/projects/not-valid').status_code,404)
if __name__=='__main__':unittest.main()
