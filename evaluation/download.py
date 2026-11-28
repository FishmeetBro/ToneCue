"""Resumable official download; partial files are never accepted as data."""
import os
os.environ.pop('SSLKEYLOGFILE',None)
from pathlib import Path
import requests, hashlib, json, time
root=Path(__file__).resolve().parent
url='https://zenodo.org/records/1188976/files/Audio_Speech_Actors_01-24.zip?download=1'
p=root/'Audio_Speech_Actors_01-24.zip'
if p.exists() and hashlib.md5(p.read_bytes()).hexdigest()=='bc696df654c87fed845eb13823edef8a':
 print('Existing official archive checksum verified; no duplicate download')
 raise SystemExit(0)
for attempt in range(5):
 try:
  offset=p.stat().st_size if p.exists() else 0
  with requests.get(url,headers={'Range':f'bytes={offset}-'},stream=True,timeout=(30,120)) as r:
   r.raise_for_status()
   if r.status_code==206 and not r.headers.get('Content-Range','').startswith(f'bytes {offset}-'):raise ValueError('Server Range response does not match requested offset')
   with p.open('ab' if r.status_code==206 else 'wb') as f:
    for chunk in r.iter_content(262144):f.write(chunk)
  digest=hashlib.md5(p.read_bytes()).hexdigest()
  if digest!='bc696df654c87fed845eb13823edef8a':raise ValueError(f'Incomplete: {p.stat().st_size} bytes {digest}')
  (root/'download_record.json').write_text(json.dumps(dict(url=url,md5=digest,sha256=hashlib.sha256(p.read_bytes()).hexdigest(),bytes=p.stat().st_size,license='CC BY-NC-SA 4.0',time=time.time()),indent=2))
  print('Verified archive',p.stat().st_size,flush=True)
  break
 except Exception as e:
  with (root/'download_attempts.jsonl').open('a') as f:f.write(json.dumps(dict(attempt=attempt,time=time.time(),error=repr(e)))+'\n')
  print(repr(e),flush=True)
  if 'Range response' in str(e):raise
  time.sleep(min(2**attempt,8))
else:raise RuntimeError('Download failed; see download_attempts.jsonl')
