from pathlib import Path
import json,hashlib,csv,io
E=Path('evaluation');m=json.loads((E/'manifest.json').read_text(encoding='utf-8'));env=json.loads((E/'environment.json').read_text(encoding='utf-8'));r=[json.loads(l) for l in (E/'predictions.jsonl').read_text(encoding='utf-8').splitlines()]
assert hashlib.sha256((E/'manifest.json').read_bytes()).hexdigest()==env['manifest_sha256']
assert len(m['samples'])==len(r)==len({x['id'] for x in r})==168
assert {(x['actor'],x['true_label']) for x in r}=={(a,c) for a in range(1,25) for c in m['class_order']}
for x in r:
 assert hashlib.sha256((E/x['path']).read_bytes()).hexdigest()==x['sha256']
 assert x['model_label']==max(x['scores'],key=x['scores'].get)
 assert len(x['scores'])==9
 raw=x['raw_output'][0] if isinstance(x['raw_output'],list) else x['raw_output']
 assert len(raw['scores'])==9
correct=sum(x['model_label']==x['true_label'] for x in r);s=json.loads((E/'summary.json').read_text());assert correct==s['correct']==152
actor_count=sum(x['correct']==7 for x in s['actors']);assert actor_count==16
Path('evaluation/integrity_audit.json').write_text(json.dumps(dict(status='passed',samples=168,unique_actor_class_cells=168,original_hashes_verified=168,raw_vectors_length=9,correct=correct,perfect_actor_groups=actor_count,checks=['frozen manifest hash matches environment','all input SHA256 values match saved original WAVs','one original per actor/class','raw top labels agree with full score vectors','complete model vectors retained','aggregate correct count agrees']),indent=2),encoding='utf-8')
print('Integrity audit passed')
