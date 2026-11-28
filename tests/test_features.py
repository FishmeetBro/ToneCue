import unittest
import numpy as np
from core import features
class FeatureTests(unittest.TestCase):
 def test_silence_missing(self):
  f=features(np.zeros(16000));self.assertIsNone(f['f0_median_hz']);self.assertIsNone(f['spectral_centroid_hz']);self.assertTrue(all(t['f0_hz'] is None for t in f['track']))
 def test_later_audio_covered(self):
  t=np.arange(16000)/16000;x=np.concatenate([np.zeros(16000),.2*np.sin(2*np.pi*220*t)])
  f=features(x);self.assertGreater(f['track'][-1]['time_sec'],1.9);self.assertAlmostEqual(f['f0_median_hz'],220,delta=5);self.assertTrue(any(v['spectral_centroid_hz'] is not None for v in f['track'] if v['time_sec']>1.1))
 def test_short_tail(self):
  f=features(np.ones(17)*.1);self.assertIsNone(f['f0_median_hz']);self.assertEqual(len(f['track']),1)
