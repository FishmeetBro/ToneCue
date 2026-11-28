import os
os.environ.pop('SSLKEYLOGFILE',None)
from pathlib import Path
import hashlib, io, json, threading, time, uuid, traceback
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import soundfile as sf
from flask import Flask, request, jsonify, send_file, abort
from core import mono16,segment_audio,features,normalize_prediction,export_csv,export_srt,LABELS,NAMES

ROOT=Path(__file__).resolve().parent
DATA=ROOT/'data';DATA.mkdir(exist_ok=True)
os.environ.setdefault('MODELSCOPE_CACHE',str(ROOT/'models'))
os.environ.setdefault('HF_HOME',str(ROOT/'models'/'hf'))
app=Flask(__name__,static_folder='static')
app.config['MAX_CONTENT_LENGTH']=150*1024*1024
LOCK=threading.RLock();POOL=ThreadPoolExecutor(max_workers=1);MODEL=None
MODEL_ID='iic/emotion2vec_plus_base'
STATE={'ready':False,'error':None,'loading':False}

def path_for(pid):
    if len(pid)!=32 or any(c not in '0123456789abcdef' for c in pid):abort(404)
    p=DATA/pid
    if not p.is_dir():abort(404)
    return p

def read_project(pid):
    with LOCK:return json.loads((path_for(pid)/'project.json').read_text(encoding='utf-8'))

def save_project(p):
    folder=path_for(p['id']);tmp=folder/'project.tmp'
    tmp.write_text(json.dumps(p,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf-8')
    tmp.replace(folder/'project.json')

@app.before_request
def local_only():
    if request.host.split(':')[0] not in ('127.0.0.1','localhost'):abort(403)
    if request.method in ('POST','PATCH','DELETE'):
        if request.headers.get('Origin') and request.headers['Origin']!=request.host_url.rstrip('/'):abort(403)
        if request.headers.get('X-Requested-With')!='SpeechTagger':abort(403)

@app.errorhandler(413)
def too_large(e):return jsonify(error='文件超过 150 MB，请先截取一段录音'),413

@app.errorhandler(ValueError)
def bad_value(e):return jsonify(error=str(e)),400

@app.get('/')
def index():return app.send_static_file('index.html')

@app.get('/api/status')
def status():return jsonify(model=MODEL_ID,**STATE,labels=NAMES)

@app.get('/api/projects')
def projects():
    rows=[]
    with LOCK:
        for f in DATA.glob('*/project.json'):
            p=json.loads(f.read_text(encoding='utf-8'));rows.append({k:p[k] for k in ('id','name','duration','status','created')})
    return jsonify(sorted(rows,key=lambda p:p['created'],reverse=True))

@app.post('/api/projects')
def upload():
    f=request.files.get('audio');mode=request.form.get('mode','energy')
    if not f or not f.filename.lower().endswith('.wav'):raise ValueError('初版请导入 WAV 文件')
    if mode not in ('fixed','energy'):raise ValueError('分段方式无效')
    raw=f.read()
    try:
        with sf.SoundFile(io.BytesIO(raw)) as inp:
            if inp.frames/inp.samplerate>900 or inp.samplerate>192000 or inp.channels>8:raise ValueError('请使用 15 分钟以内、最多 8 声道的录音')
            audio=inp.read(dtype='float32',always_2d=True);sr=inp.samplerate;channels=inp.channels
    except (sf.LibsndfileError,RuntimeError) as e:raise ValueError('无法读取 WAV，请检查音频是否完整') from e
    if not len(audio) or not np.all(np.isfinite(audio)):raise ValueError('音频为空或包含无效采样')
    x=mono16(audio,sr);pid=uuid.uuid4().hex;folder=DATA/pid;folder.mkdir()
    (folder/'source.wav').write_bytes(raw);sf.write(folder/'analysis.wav',x,16000,subtype='PCM_16')
    stride=max(1,len(x)//1800)
    peaks=[round(float(np.max(np.abs(x[i:i+stride]))),4) for i in range(0,len(x),stride)]
    segments=[{'id':str(i+1),'start':s,'end':e,'suggested_label':'review','review_required':True,'corrected_label':None,
               'features':features(x[round(s*16000):round(e*16000)]),'state':'pending'} for i,(s,e) in enumerate(segment_audio(x,mode))]
    p={'id':pid,'name':Path(f.filename.replace('\\','/')).name,'sha256':hashlib.sha256(raw).hexdigest(),
       'duration':len(audio)/sr,'original_sample_rate':sr,'channels':channels,'analysis_sample_rate':16000,
       'created':time.time(),'status':'prepared','mode':mode,'segments':segments,'waveform':peaks,
       'model':MODEL_ID,'thresholds':{'top_score':.55,'margin':.15},'runtime_seconds':None}
    with LOCK:save_project(p)
    return jsonify(p),201

@app.get('/api/projects/<pid>')
def project(pid):return jsonify(read_project(pid))

@app.get('/api/projects/<pid>/audio')
def audio(pid):return send_file(path_for(pid)/'source.wav',mimetype='audio/wav',conditional=True)

def load_model():
    global MODEL
    if MODEL is None:
        STATE.update(loading=True,error=None)
        try:
            from funasr import AutoModel
            local=Path(json.loads((ROOT/'runtime.json').read_text(encoding='utf-8'))['model_dir'])
            if not (local/'model.pt').is_file():
                raise RuntimeError('找不到本地模型，请检查 runtime.json 中的 model_dir。录音与人工标注仍可使用。')
            MODEL=AutoModel(model=str(local),device='cpu',disable_update=True)
            STATE['ready']=True
        finally:STATE['loading']=False
    return MODEL

def analyze(pid):
    start=time.perf_counter()
    try:
        p=read_project(pid)
        if not p['segments']:
            with LOCK:p['status']='complete';p['runtime_seconds']=0;save_project(p)
            return
        model=load_model();x,sr=sf.read(path_for(pid)/'analysis.wav',dtype='float32')
        for s in p['segments']:
            result=model.generate(input=x[round(s['start']*sr):round(s['end']*sr)],granularity='utterance',extract_embedding=False)
            pred=normalize_prediction(result)
            with LOCK:
                latest=read_project(pid)
                current=next(a for a in latest['segments'] if a['id']==s['id'])
                current.update(pred,state='complete');save_project(latest)
        with LOCK:
            p=read_project(pid);p.update(status='complete',runtime_seconds=round(time.perf_counter()-start,3),error=None);save_project(p)
    except Exception as e:
        traceback.print_exc()
        STATE['error']=str(e)
        with LOCK:
            p=read_project(pid);p.update(status='error',error=str(e),runtime_seconds=round(time.perf_counter()-start,3));save_project(p)

@app.post('/api/projects/<pid>/analyze')
def run(pid):
    with LOCK:
        p=read_project(pid)
        if p['status']=='analyzing':return jsonify(error='录音正在分析'),409
        p.update(status='analyzing',error=None);save_project(p)
    POOL.submit(analyze,pid)
    return jsonify(status='analyzing'),202

@app.patch('/api/projects/<pid>/segments/<sid>')
def correct(pid,sid):
    label=(request.get_json(silent=True) or {}).get('label')
    if label not in LABELS+['review',None]:raise ValueError('标签无效')
    with LOCK:
        p=read_project(pid);s=next((s for s in p['segments'] if s['id']==sid),None)
        if s is None:abort(404)
        s['corrected_label']=label;save_project(p)
    return jsonify(s)

@app.get('/api/projects/<pid>/export/<fmt>')
def export(pid,fmt):
    p=read_project(pid)
    if fmt=='json':text=json.dumps(p,ensure_ascii=False,indent=2);mime='application/json'
    elif fmt=='csv':text=export_csv(p);mime='text/csv'
    elif fmt=='srt':text=export_srt(p);mime='application/x-subrip'
    else:abort(404)
    return send_file(io.BytesIO(text.encode('utf-8')),mimetype=mime,as_attachment=True,download_name=f'{pid[:8]}_labels.{fmt}')

if __name__=='__main__':
    for f in DATA.glob('*/project.json'):
        p=json.loads(f.read_text(encoding='utf-8'))
        if p['status']=='analyzing':p.update(status='error',error='上次分析被中断，可重新分析');save_project(p)
    app.run(host='127.0.0.1',port=5773,debug=False,threaded=True)

