"""Audio analysis. All timestamps refer to the original, untrimmed source."""
import csv
import io
import math
import numpy as np
from scipy.signal import resample_poly

LABELS = ['angry', 'disgusted', 'fearful', 'happy', 'neutral', 'other', 'sad', 'surprised', 'unknown']
NAMES = dict(zip(LABELS, ['愤怒表达', '厌恶表达', '恐惧表达', '愉快表达', '中性表达', '其他', '悲伤表达', '惊讶表达', '未知']))
NAMES['review'] = '待确认'

def mono16(audio, sr):
    if audio.ndim == 2:
        # Use the strongest channel rather than risk cancelling opposite-phase tracks.
        audio = audio[:, np.argmax(np.mean(audio.astype(float)**2, axis=0))]
    gcd = math.gcd(int(sr), 16000)
    return resample_poly(audio, 16000//gcd, int(sr)//gcd).astype(np.float32)

def segment_audio(x, mode='energy'):
    duration = len(x)/16000
    if not len(x) or np.max(np.abs(x)) < 1e-5:
        return []
    if mode == 'fixed':
        return [(round(s, 4), round(min(s+4, duration), 4)) for s in np.arange(0, duration, 4) if duration-s >= .25]
    hop = 320
    rms = np.array([np.sqrt(np.mean(x[i:i+hop]**2)) for i in range(0, len(x), hop)])
    threshold = max(0.002, min(np.percentile(rms, 20)*3, np.percentile(rms, 90)*.35))
    active = np.flatnonzero(rms > threshold)
    if not len(active):
        return []
    groups=[];start=prev=int(active[0])
    for k in active[1:]:
        if k-prev > 15:
            groups.append((start, prev));start=int(k)
        prev=int(k)
    groups.append((start, prev))
    regions=[]
    for a,b in groups:
        if (b-a+1)*.02 < .2: continue
        s=max(0,a*.02-.15);e=min(duration,(b+1)*.02+.15)
        if regions and s<=regions[-1][1]: regions[-1]=(regions[-1][0],e)
        else: regions.append((s,e))
    result=[]
    for s,e in regions:
        while e-s>8:
            # Search for a low-energy boundary between 4 and 8 seconds.
            lo=int((s+4)/.02);hi=min(len(rms),int((s+8)/.02))
            cut=(lo+int(np.argmin(rms[lo:hi])))*.02 if hi>lo else s+6
            result.append((round(s,4),round(cut,4)));s=cut
        if e-s>=.2:result.append((round(s,4),round(e,4)))
    return result

def features(x):
    """Whole-segment 40 ms frames at 20 ms hops, including padded tail.
    RMS is digital dBFS; centroid uses magnitude FFT. F0 is a descriptive
    autocorrelation estimate (60--500 Hz), not a model explanation.
    """
    if not len(x): return {}
    track=[]; pitches=[]; centroids=[]
    for pos in range(0,len(x),320):
        raw=np.asarray(x[pos:pos+640],dtype=float)
        rms=float(np.sqrt(np.mean(raw*raw)))
        db=round(20*math.log10(max(rms,1e-9)),2)
        frame=np.zeros(640);frame[:len(raw)]=raw-raw.mean()
        spectrum=np.abs(np.fft.rfft(frame*np.hanning(640)))
        total=float(spectrum.sum())
        centroid=float(np.dot(spectrum,np.fft.rfftfreq(640,1/16000))/total) if rms>=1e-5 and total>1e-10 else None
        pitch=None
        if rms>=.003 and len(raw)>=640:
            ac=np.correlate(frame,frame,'full')[639:]
            lag=32+int(np.argmax(ac[32:267]))
            if ac[0]>0 and ac[lag]/ac[0]>.55: pitch=16000/lag
        if pitch is not None:pitches.append(pitch)
        if centroid is not None:centroids.append(centroid)
        track.append({'time_sec':round(pos/16000,4),'rms_dbfs':db,'spectral_centroid_hz':round(centroid,1) if centroid is not None else None,'f0_hz':round(pitch,1) if pitch is not None else None})
    rms=float(np.sqrt(np.mean(np.asarray(x,dtype=float)**2)))
    return {'rms_dbfs':round(20*math.log10(max(rms,1e-9)),2),
            'spectral_centroid_hz':round(float(np.median(centroids)),1) if centroids else None,
            'f0_median_hz':round(float(np.median(pitches)),1) if pitches else None,
            'clipping_ratio':round(float(np.mean(np.abs(x)>=.999)),5),
            'voiced_frame_ratio':round(len(pitches)/len(track),4),
            'track':track,'method':{'sample_rate':16000,'window_ms':40,'hop_ms':20,
            'tail':'zero-padded for FFT; RMS on available samples; no F0 on short tail',
            'centroid_summary':'median of non-silent magnitude-spectrum frame centroids',
            'f0_range_hz':[60,500],'f0_gate_rms':.003,'f0_gate_correlation':.55,
            'missing':'null for silent centroid or invalid F0; RMS floor -180 dBFS',
            'interpretation':'descriptive signal features; not a causal explanation of model decisions'}}

def normalize_prediction(result):
    item=result[0] if isinstance(result,list) else result
    labels=item.get('labels',LABELS);scores=item.get('scores',[])
    if len(labels)!=len(scores) or not len(scores):raise ValueError('模型未返回有效类别分数')
    out={}
    for label,score in zip(labels,scores):
        label=str(label).split('/')[-1].strip().lower()
        if label=='<unk>':label='unknown'
        if label not in LABELS:raise ValueError('模型类别格式不支持: '+label)
        if not np.isfinite(float(score)):raise ValueError('模型分数无效')
        out[label]=float(score)
    order=sorted(out,key=out.get,reverse=True)
    top=order[0];score=out[top];margin=score-out[order[1]] if len(order)>1 else score
    # Initial review heuristic, not calibrated probability. Must be evaluated later.
    review=score<.55 or margin<.15 or top in ('other','unknown')
    return {'model_label':top,'scores':out,'suggested_label':'review' if review else top,'review_required':review}

def effective_label(s):return s.get('corrected_label') or s.get('suggested_label','review')

def stamp(seconds):
    ms=round(seconds*1000);h,ms=divmod(ms,3600000);m,ms=divmod(ms,60000);s,ms=divmod(ms,1000)
    return f'{h:02}:{m:02}:{s:02},{ms:03}'

def export_csv(project):
    out=io.StringIO(newline='');w=csv.writer(out)
    w.writerow(['source_sha256','segment_id','start_sec','end_sec','model_label','suggested_label','corrected_label','effective_label'])
    for s in project['segments']:
        row=[project['sha256'],s['id'],s['start'],s['end'],s.get('model_label',''),s.get('suggested_label','review'),s.get('corrected_label',''),effective_label(s)]
        # Guard spreadsheet formula interpretation, including user-created labels.
        w.writerow(["'"+v if isinstance(v,str) and v[:1] in '=+-@\t\r' else v for v in row])
    return '\ufeff'+out.getvalue()

def export_srt(project):
    return '\n\n'.join(f"{i+1}\n{stamp(s['start'])} --> {stamp(s['end'])}\n{NAMES.get(effective_label(s),effective_label(s))}" for i,s in enumerate(project['segments']))+'\n'
