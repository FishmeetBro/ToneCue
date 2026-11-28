import io,json,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import numpy as np
import soundfile as sf
import app as server
from core import segment_audio,mono16,normalize_prediction,export_srt

class WorkflowTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();server.DATA=Path(self.tmp.name);self.client=server.app.test_client()
    def tearDown(self):self.tmp.cleanup()
    def wav(self):
        x=np.zeros(48000*4);t=np.arange(48000)/48000;x[48000:96000]=.2*np.sin(2*np.pi*220*t)
        b=io.BytesIO();sf.write(b,x,48000,format='WAV');b.seek(0);return b
    def test_original_coordinates_corrections_and_exports(self):
        r=self.client.post('/api/projects',data={'audio':(self.wav(),'中文录音.wav'),'mode':'energy'},headers={'X-Requested-With':'SpeechTagger'})
        self.assertEqual(r.status_code,201,r.data);p=r.json;s=p['segments'][0]
        self.assertAlmostEqual(p['duration'],4);self.assertGreater(s['start'],.7);self.assertLess(s['end'],2.3)
        self.assertIsNone(s.get('model_label'))
        r=self.client.patch(f"/api/projects/{p['id']}/segments/{s['id']}",json={'label':'happy'},headers={'X-Requested-With':'SpeechTagger'});self.assertEqual(r.status_code,200)
        loaded=self.client.get('/api/projects/'+p['id']).json;self.assertEqual(loaded['segments'][0]['corrected_label'],'happy')
        for fmt in ['csv','json','srt']:self.assertEqual(self.client.get(f"/api/projects/{p['id']}/export/{fmt}").status_code,200)
        self.assertIn('愉快表达',export_srt(loaded))
        response=self.client.get('/api/projects/'+p['id']+'/audio');self.assertEqual(response.status_code,200);response.close()
    def test_silence_and_resampling(self):
        self.assertEqual(segment_audio(np.zeros(16000)),[])
        self.assertEqual(len(mono16(np.zeros(44100),44100)),16000)
    def test_review_scores_and_invalid_model_output(self):
        p=normalize_prediction([{'labels':['开心/happy','中立/neutral'],'scores':[.51,.49]}]);self.assertEqual(p['suggested_label'],'review')
        self.assertEqual(normalize_prediction([{'labels':['happy','neutral'],'scores':[.9,.1]}])['model_label'],'happy')
        self.assertEqual(normalize_prediction([{'labels':['<unk>','happy'],'scores':[.9,.1]}])['model_label'],'unknown')
        with self.assertRaises(ValueError):normalize_prediction([{'labels':['happy'],'scores':[float('nan')]}])
    def test_reject_cross_origin_mutation(self):
        r=self.client.post('/api/projects',headers={'Origin':'https://example.com','X-Requested-With':'SpeechTagger'});self.assertEqual(r.status_code,403)

if __name__=='__main__':unittest.main()
