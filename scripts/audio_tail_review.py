#!/usr/bin/env python3
"""Receipt-only exact-artifact tail-level triage. No speech recognition or edits."""
from __future__ import annotations
import argparse,array,hashlib,json,math,re,shutil,subprocess,sys,tempfile
from pathlib import Path

def number(v, lo, hi, label):
    if type(v) not in (int,float) or not math.isfinite(v) or not lo<=v<=hi:
        raise ValueError(f'{label} must be a finite number in [{lo},{hi}]')
    return float(v)

def digest(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for chunk in iter(lambda:f.read(1048576),b''):h.update(chunk)
    return h.hexdigest()

def validate_plan(plan,sha):
    if not isinstance(plan,dict) or not re.fullmatch(r'[a-f0-9]{64}',sha) or plan.get('artifact_sha256')!=sha:
        raise ValueError('plan must bind the exact artifact SHA-256')
    return {'tail_duration_s':number(plan.get('tail_duration_s'),.02,10,'tail duration'),
            'max_peak_dbfs':number(plan.get('max_peak_dbfs'),-100,-1,'peak threshold'),
            'timing_tolerance_s':number(plan.get('timing_tolerance_s'),.001,.25,'timing tolerance')}

def finite_meta(value):
    try:
        x=float(value)
        return x if math.isfinite(x) else None
    except (TypeError,ValueError):return None

def run(args,timeout):
    r=subprocess.run(args,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=timeout,check=False)
    if r.returncode:raise RuntimeError('media read/decode failed: '+r.stderr.decode('utf-8','replace')[:500])
    return r.stdout

def tail_stats(raw, channels, rate, seconds):
    if type(channels) is not int or not 1<=channels<=32 or type(rate) is not int or not 8000<=rate<=384000:
        raise ValueError('unsupported decoded channel/rate metadata')
    size=raw.stat().st_size; frame_bytes=channels*4
    if not size or size%frame_bytes:raise ValueError('incomplete or empty PCM frame')
    frames=size//frame_bytes; wanted=math.ceil(seconds*rate)
    if frames<wanted:raise ValueError('decoded audio is shorter than requested tail')
    peak=0.;ss=0.;n=0;max_ch=[0.]*channels
    with raw.open('rb') as f:
        f.seek((frames-wanted)*frame_bytes)
        while True:
            data=f.read(65536*frame_bytes)
            if not data:break
            samples=array.array('f');samples.frombytes(data)
            if sys.byteorder!='little':samples.byteswap()
            for i,v in enumerate(samples):
                if not math.isfinite(v):raise ValueError('non-finite PCM sample')
                a=abs(v);peak=max(peak,a);ss+=a*a;n+=1
                max_ch[i%channels]=max(max_ch[i%channels],a)
    if n!=wanted*channels:raise ValueError('tail sample count mismatch')
    def db(x):return 20*math.log10(x) if x>0 else None
    return {'decoded_audio_frames':frames,'decoded_audio_duration_s':frames/rate,
            'tail_frames':wanted,'tail_samples':n,'tail_duration_s':wanted/rate,
            'tail_peak_dbfs':db(peak),'tail_rms_dbfs':db(math.sqrt(ss/n)),
            'per_channel_peak_dbfs':[db(v) for v in max_ch],'exact_digital_silence':peak==0,
            'tail_peak_linear':peak}

def analyze(artifact,plan,timeout=180):
    p=artifact.resolve(strict=True)
    if not p.is_file():raise ValueError('artifact must be a local file')
    sha=digest(p);cfg=validate_plan(plan,sha)
    result={'artifact_sha256':sha,'artifact_bytes':p.stat().st_size,'plan':cfg,
      'execution_scope':'actual decoded audio-tail sample level and stream end metadata; technical triage only',
      'editorial_status':'HOLD_SPEECH_BOUNDARY_UNVERIFIED','limitations':['No speech recognition, last-word inference, lip-sync, listener rating, fade-shape judgment or true-peak oversampling.','A matching technical receipt is not authorization to edit or publish.']}
    def hold(reason):
        result.update(technical_status='HOLD',reason=reason)
        return result
    if not shutil.which('ffmpeg') or not shutil.which('ffprobe'):return hold('FFmpeg/ffprobe unavailable')
    try:
        meta=json.loads(run(['ffprobe','-v','error','-show_streams','-of','json',str(p)],timeout))
        aud=[s for s in meta.get('streams',[]) if s.get('codec_type')=='audio']
        vid=[s for s in meta.get('streams',[]) if s.get('codec_type')=='video' and not s.get('disposition',{}).get('attached_pic')]
        if len(aud)!=1 or len(vid)!=1:return hold('exactly one audio and one non-attached video stream required')
        a,v=aud[0],vid[0]
        ast,adu,vst,vdu=[finite_meta(x) for x in (a.get('start_time'),a.get('duration'),v.get('start_time'),v.get('duration'))]
        if None in (ast,adu,vst,vdu) or adu<=0 or vdu<=0:return hold('stream start/duration metadata unavailable')
        # Full decode in a temporary location, no rewrite or normalization, original sample rate and channel count.
        channels=int(a['channels']);rate=int(a['sample_rate'])
        with tempfile.TemporaryDirectory() as td:
            raw=Path(td)/'decoded.f32le'
            run(['ffmpeg','-v','error','-xerror','-i',str(p),'-map','0:a:0','-vn','-c:a','pcm_f32le','-f','f32le',str(raw)],timeout)
            stats=tail_stats(raw,channels,rate,cfg['tail_duration_s'])
        ae=ast+adu;ve=vst+vdu
        result['metrics']={**stats,'sample_rate_hz':rate,'channels':channels,
            'video_end_metadata_s':ve,'audio_end_metadata_s':ae,'av_end_delta_s':abs(ae-ve),
            'audio_duration_metadata_s':adu,'decoded_vs_audio_metadata_delta_s':abs(stats['decoded_audio_duration_s']-adu)}
        result['ffmpeg_version']=run(['ffmpeg','-version'],timeout).decode('utf-8','replace').splitlines()[0]
        if result['metrics']['av_end_delta_s']>cfg['timing_tolerance_s'] or result['metrics']['decoded_vs_audio_metadata_delta_s']>cfg['timing_tolerance_s']:
            return hold('stream ends or decoded duration do not align with declared tolerance; tail level alone is not enough')
        if digest(p)!=sha:return hold('artifact changed while being measured')
        if stats['tail_peak_dbfs'] is None or stats['tail_peak_dbfs']<=cfg['max_peak_dbfs']:
            result['technical_status']='TAIL_WITHIN_DECLARED_LIMIT_REVIEW'
        else:result['technical_status']='TAIL_EXCEEDS_DECLARED_LIMIT_REVIEW'
        return result
    except (KeyError,ValueError,RuntimeError,subprocess.TimeoutExpired,OverflowError,OSError) as e:
        return hold(str(e))

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('artifact',type=Path);ap.add_argument('plan',type=Path);ap.add_argument('receipt',type=Path);ap.add_argument('--timeout',type=int,default=180);args=ap.parse_args()
    if args.timeout<1:raise ValueError('timeout must be positive')
    try:
        data=analyze(args.artifact,json.loads(args.plan.read_text()),args.timeout)
        with args.receipt.open('x') as f:json.dump(data,f,indent=2,allow_nan=False);f.write('\n')
        print(data['technical_status']+' / '+data['editorial_status'])
    except (ValueError,OSError,json.JSONDecodeError) as e:print('HOLD: '+str(e),file=sys.stderr)
    return 2 # always awaiting independent editorial review, never release pass
if __name__=='__main__':sys.exit(main())
