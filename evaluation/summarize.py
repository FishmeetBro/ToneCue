from pathlib import Path
import json,csv,sys
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
E=Path(__file__).resolve().parent
rows=[json.loads(l) for l in (E/'predictions.jsonl').read_text(encoding='utf-8').splitlines()]
manifest=json.loads((E/'manifest.json').read_text(encoding='utf-8'))
assert len(rows)==168 and len({r['id'] for r in rows})==168
assert {r['id'] for r in rows}=={r['id'] for r in manifest['samples']}
classes=manifest['class_order'];predclasses=classes+sorted({r.get('model_label','ERROR') for r in rows}-set(classes))
cm=np.zeros((7,len(predclasses)),dtype=int)
for r in rows:cm[classes.index(r['true_label']),predclasses.index(r.get('model_label','ERROR'))]+=1
recall=np.diag(cm[:,:7])/cm.sum(axis=1);precision=np.divide(np.diag(cm[:,:7]),cm[:,:7].sum(axis=0),out=np.zeros(7),where=cm[:,:7].sum(axis=0)>0)
f1=np.divide(2*precision*recall,precision+recall,out=np.zeros(7),where=precision+recall>0)
actor=[]
for a in range(1,25):
 rr=[r for r in rows if r['actor']==a];actor.append(dict(actor=a,correct=sum(r.get('model_label')==r['true_label'] for r in rr),n=len(rr)))
rng=np.random.default_rng(5772);boot=rng.choice(np.array([a['correct']/a['n'] for a in actor]),size=(10000,24),replace=True).mean(axis=1)
times=[r['inference_seconds'] for r in rows if r['status']=='ok']
summary=dict(n=168,successful=sum(r['status']=='ok' for r in rows),correct=int(np.trace(cm[:,:7])),accuracy=float(np.trace(cm[:,:7])/168),macro_f1=float(f1.mean()),per_class=[dict(label=c,precision=float(p),recall=float(r),f1=float(f),support=24) for c,p,r,f in zip(classes,precision,recall,f1)],confusion_matrix=cm.tolist(),truth_classes=classes,prediction_classes=predclasses,actors=actor,actor_cluster_bootstrap_accuracy_95_percentile=np.quantile(boot,[.025,.975]).tolist(),bootstrap_seed=5772,bootstrap_replicates=10000,inference_seconds=dict(total=sum(times),median=float(np.median(times)),min=min(times),max=max(times),first=times[0]),total_audio_seconds=sum(r['duration'] for r in rows),pooled_rtf=sum(times)/sum(r['duration'] for r in rows))
(E/'summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
with (E/'results.csv').open('w',newline='',encoding='utf-8-sig') as f:
 w=csv.writer(f);w.writerow(['id','actor','truth','prediction','correct','top_score','duration','inference_seconds','sha256'])
 for r in rows:w.writerow([r['id'],r['actor'],r['true_label'],r.get('model_label'),r['true_label']==r.get('model_label'),max(r.get('scores',{'none':0}).values()),r['duration'],r.get('inference_seconds'),r['sha256']])
figdir=E/'figures';figdir.mkdir(exist_ok=True)
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10})
fig,ax=plt.subplots(figsize=(9,6));im=ax.imshow(cm,cmap='Blues');ax.set_xticks(range(len(predclasses)),predclasses,rotation=45,ha='right');ax.set_yticks(range(7),classes);ax.set_xlabel('Raw model top-1 prediction');ax.set_ylabel('Dataset label')
for i in range(7):
 for j in range(len(predclasses)):ax.text(j,i,str(cm[i,j]),ha='center',va='center',color='white' if cm[i,j]>12 else 'black')
fig.colorbar(im,ax=ax,label='Original clips');fig.tight_layout();fig.savefig(figdir/'confusion_matrix.png',dpi=200);plt.close(fig)
fig,ax=plt.subplots(figsize=(9,4));ax.bar(classes,recall,color='#315a87');ax.set_ylim(0,1);ax.set_ylabel('Recall (24 clips per class)');ax.tick_params(axis='x',rotation=25);fig.tight_layout();fig.savefig(figdir/'recall.png',dpi=200);plt.close(fig)
fig,ax=plt.subplots(figsize=(9,4));ax.bar(range(1,25),[a['correct']/7 for a in actor],color='#315a87');ax.set_ylim(0,1);ax.set_xticks(range(1,25));ax.set_xlabel('Actor ID');ax.set_ylabel('Accuracy (7 clips per actor)');fig.tight_layout();fig.savefig(figdir/'actors.png',dpi=200);plt.close(fig)
fig,ax=plt.subplots(figsize=(9,4));ax.scatter([r['duration'] for r in rows],[r['inference_seconds'] for r in rows],s=20,alpha=.6);ax.set_xlabel('Original audio duration / s');ax.set_ylabel('generate() wall time / s');fig.tight_layout();fig.savefig(figdir/'timing.png',dpi=200);plt.close(fig)
print(json.dumps(summary,indent=2))
