import json,sys
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import soundfile as sf
from scipy.signal import stft
ROOT=Path.cwd();sys.path.insert(0,str(ROOT))
from core import mono16,features
E=ROOT/'evaluation';F=E/'figures';r=[json.loads(l) for l in (E/'predictions.jsonl').read_text(encoding='utf-8').splitlines()]
errors=[x for x in r if x['model_label']!=x['true_label']]
# Inspect all errors rather than selecting only easy illustrations.
for i,x in enumerate(errors,1):
 a,sr=sf.read(E/x['path'],dtype='float32',always_2d=True);a=mono16(a,sr);feat=features(a)
 fig,axs=plt.subplots(3,1,figsize=(9,6),gridspec_kw={'height_ratios':[1,1.5,1]},constrained_layout=True)
 t=np.arange(len(a))/16000;axs[0].plot(t,a,lw=.5,color='#315a87');axs[0].set_ylabel('Amplitude');axs[0].set_title(x['id']+' | '+x['true_label']+' → '+x['model_label'])
 f,ts,z=stft(a,fs=16000,nperseg=640,noverlap=320);axs[1].pcolormesh(ts,f,20*np.log10(np.maximum(np.abs(z),1e-7)),vmin=-90,vmax=-20,shading='auto',cmap='magma');axs[1].set_ylim(0,5000);axs[1].set_ylabel('Frequency / Hz')
 tr=feat['track'];axs[2].plot([v['time_sec'] for v in tr],[v['f0_hz'] if v['f0_hz'] is not None else np.nan for v in tr],'.-',markersize=2,lw=.5);axs[2].set_ylabel('F0 estimate / Hz');axs[2].set_ylim(50,510);axs[2].set_xlabel('Original time / s')
 [axis.set_xlim(0,len(a)/16000) for axis in axs]
 fig.savefig(F/f'error_{i:02}.png',dpi=160);plt.close(fig)
 x['feature_summary']={k:v for k,v in feat.items() if k not in ('track','method')}
(E/'errors.json').write_text(json.dumps(errors,indent=2,ensure_ascii=False),encoding='utf-8')
# Score illustration retains actual score values and correctness, without calibration claims.
fig,ax=plt.subplots(figsize=(9,4));ax.scatter(range(168),[max(x['scores'].values()) for x in r],c=['#315a87' if x['model_label']==x['true_label'] else '#b74635' for x in r],s=24);ax.set_xlabel('Frozen manifest order');ax.set_ylabel('Raw top score');ax.set_ylim(0,1.04);fig.tight_layout();fig.savefig(F/'scores.png',dpi=200);plt.close(fig)
# Constructed timeline with source mapping and actual segmentation.
p=json.loads((E/'demo/e0f949e8_labels.json').read_text(encoding='utf-8'));m=json.loads((E/'demo/source_mapping.json').read_text())['mapping']
fig,ax=plt.subplots(figsize=(9,3))
for i,x in enumerate(m):ax.broken_barh([(x['start'],x['end']-x['start'])],(1.1,.5),facecolors='#aec7dd');ax.text((x['start']+x['end'])/2,1.35,str(i+1),ha='center')
for x in p['segments']:ax.broken_barh([(x['start'],x['end']-x['start'])],(.1,.5),facecolors='#315a87');ax.text((x['start']+x['end'])/2,.35,x['id'],color='white',ha='center')
ax.set_yticks([.35,1.35],['Detected regions','Original source clips']);ax.set_xlim(0,p['duration']);ax.set_xlabel('Constructed source time / s');fig.tight_layout();fig.savefig(F/'demo_timeline.png',dpi=200);plt.close(fig)
print('Generated 16 error analyses and additional figures')
