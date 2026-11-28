"""Constructed RAVDESS demo is not an independent accuracy sample."""
import os
os.environ.pop('SSLKEYLOGFILE',None)
from pathlib import Path
import json,sys,io,time,hashlib
import numpy as np
import soundfile as sf
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import app
from core import mono16
D=ROOT/'evaluation'/'demo';D.mkdir(exist_ok=True)
manifest=json.loads((ROOT/'evaluation/manifest.json').read_text(encoding='utf-8'))
# First three frozen actor-1 clips, selected by manifest order, not model outcome.
x=[np.zeros(16000,dtype='float32')];mapping=[];pos=1.
for r in manifest['samples'][:3]:
 a,sr=sf.read(ROOT/'evaluation'/r['path'],dtype='float32',always_2d=True);a=mono16(a,sr);x.append(a);mapping.append(dict(source=r['id'],source_sha256=r['sha256'],start=pos,end=pos+len(a)/16000));pos+=len(a)/16000;x.append(np.zeros(16000,dtype='float32'));pos+=1
track=np.concatenate(x);sf.write(D/'constructed_demo.wav',track,16000,subtype='PCM_16')
(D/'source_mapping.json').write_text(json.dumps(dict(purpose='Function validation only; derived from frozen evaluation samples; not independent data',license='CC BY-NC-SA 4.0',source='https://zenodo.org/records/1188976',mapping=mapping),indent=2))
client=app.app.test_client();headers={'X-Requested-With':'SpeechTagger'}
with (D/'constructed_demo.wav').open('rb') as f:r=client.post('/api/projects',data={'audio':(io.BytesIO(f.read()),'constructed_demo.wav'),'mode':'energy'},headers=headers)
assert r.status_code==201,r.data
p=r.json;pid=p['id'];assert len(p['segments'])>=3
# Execute the same worker used by asynchronous endpoint, with real model.
app.analyze(pid);p=client.get('/api/projects/'+pid).json;assert p['status']=='complete',p
assert all(s['state']=='complete' for s in p['segments'])
s=p['segments'][0];correction='sad' if s['model_label']!='sad' else 'neutral'
r=client.patch(f"/api/projects/{pid}/segments/{s['id']}",json={'label':correction},headers=headers);assert r.status_code==200
p=client.get('/api/projects/'+pid).json;assert p['segments'][0]['corrected_label']==correction
for fmt in ['json','csv','srt']:
 r=client.get(f'/api/projects/{pid}/export/{fmt}');assert r.status_code==200;(D/('demo_export.'+fmt)).write_bytes(r.data);r.close()
r=client.get(f'/api/projects/{pid}/audio',headers={'Range':'bytes=0-1000'});assert r.status_code in (200,206);r.close()
(D/'api_verification.json').write_text(json.dumps(dict(project_id=pid,segment_count=len(p['segments']),status=p['status'],runtime_seconds=p['runtime_seconds'],corrected_segment=s['id'],corrected_label=correction,verified=['real model worker','import','energy segmentation','stored features','correction persisted on reload','JSON/CSV/SRT responses saved','audio range endpoint'],not_yet_verified=['browser playback','browser filters','visual layout']),indent=2))
print(pid,flush=True)
