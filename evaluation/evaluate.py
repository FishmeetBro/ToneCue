"""Frozen RAVDESS single-model descriptive evaluation. No training."""
import os
os.environ.pop('SSLKEYLOGFILE',None)
from pathlib import Path
import sys,json,hashlib,random,zipfile,time,platform,importlib.metadata,traceback
ROOT=Path(__file__).resolve().parents[1]; E=ROOT/'evaluation'
sys.path.insert(0,str(ROOT))
from core import mono16,normalize_prediction
import numpy as np
import soundfile as sf

def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def dump(p,o):p.write_text(json.dumps(o,indent=2,ensure_ascii=False,allow_nan=False),encoding='utf-8')
classes=['neutral','happy','sad','angry','fearful','disgusted','surprised']
codes=['01','03','04','05','06','07','08']
def prepare():
 archive=E/'Audio_Speech_Actors_01-24.zip'
 assert hashlib.md5(archive.read_bytes()).hexdigest()=='bc696df654c87fed845eb13823edef8a'
 frozen=E/'manifest.json'
 if frozen.exists():
  rows=json.loads(frozen.read_text(encoding='utf-8'))['samples']
  for r in rows:assert sha(E/r['path'])==r['sha256']
  return rows
 rng=random.Random(5772);rows=[]
 with zipfile.ZipFile(archive) as z:
  names=sorted(n for n in z.namelist() if n.lower().endswith('.wav'))
  for actor in range(1,25):
   for label,code in zip(classes,codes):
    candidates=[n for n in names if Path(n).stem.split('-')[2]==code and Path(n).stem.split('-')[-1]==f'{actor:02}']
    chosen=rng.choice(candidates);raw=z.read(chosen)
    out=E/'samples'/Path(chosen).name;out.parent.mkdir(exist_ok=True);out.write_bytes(raw)
    info=sf.info(out)
    rows.append(dict(id=out.stem,actor=actor,true_label=label,dataset_label='disgust' if label=='disgusted' else label,path='samples/'+out.name,archive_member=chosen,sha256=hashlib.sha256(raw).hexdigest(),source_sr=info.samplerate,channels=info.channels,frames=info.frames,duration=info.duration,candidate_count=len(candidates)))
 dump(frozen,dict(seed=5772,actor_order=list(range(1,25)),class_order=classes,candidate_order='lexicographic full ZIP member name',rng='Python random.Random.choice once per actor/class',frozen_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),archive_sha256=sha(archive),samples=rows))
 return rows

def run():
 rows=prepare();config=json.loads((ROOT/'runtime.json').read_text(encoding='utf-8'));modelpath=Path(config['model_dir'])
 import torch
 torch.set_num_threads(4)
 deps={}
 for name in ['torch','funasr','modelscope','numpy','scipy','soundfile','flask']:
  try:deps[name]=importlib.metadata.version(name)
  except Exception:pass
 dump(E/'environment.json',dict(python=sys.version,platform=platform.platform(),processor=platform.processor(),dependencies=deps,torch_threads=4,device='cpu',manifest_sha256=sha(E/'manifest.json'),model_files={n:sha(modelpath/n) for n in ['model.pt','config.yaml','tokens.txt','publisher_manifest.json']},model_dir=str(modelpath),target_sr=16000,resampling='scipy.signal.resample_poly; strongest mean-square channel',thresholds=dict(top_score=.55,margin=.15)))
 from funasr import AutoModel
 t=time.perf_counter();model=AutoModel(model=str(modelpath),device='cpu',disable_update=True)
 dump(E/'model_loading.json',dict(seconds=time.perf_counter()-t,clock='perf_counter',scope='AutoModel construction only; imports and hashes excluded',utc=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())))
 results=E/'predictions.jsonl';done={json.loads(l)['id'] for l in results.read_text(encoding='utf-8').splitlines()} if results.exists() else set()
 for i,r in enumerate(rows):
  if r['id'] in done:continue
  record=dict(r)
  try:
   audio,sr=sf.read(E/r['path'],dtype='float32',always_2d=True);t=time.perf_counter();x=mono16(audio,sr);prep=time.perf_counter()-t
   t=time.perf_counter();raw=model.generate(input=x,granularity='utterance',extract_embedding=False);elapsed=time.perf_counter()-t
   pred=normalize_prediction(raw)
   record.update(pred,raw_output=raw,resampling_seconds=prep,inference_seconds=elapsed,target_sr=16000,target_samples=len(x),rtf=elapsed/r['duration'],status='ok')
  except Exception as ex:
   record.update(status='error',error=repr(ex),traceback=traceback.format_exc())
  with results.open('a',encoding='utf-8') as f:f.write(json.dumps(record,ensure_ascii=False,default=lambda v:v.tolist() if hasattr(v,'tolist') else str(v),allow_nan=False)+'\n');f.flush()
  print(f"{i+1}/168 {r['id']} {record.get('model_label',record.get('error'))}",flush=True)

if __name__=='__main__':run()
