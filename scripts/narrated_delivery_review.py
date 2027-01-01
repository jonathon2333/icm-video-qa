#!/usr/bin/env python3
"""Additive exact-media preflight and evidence receipt. Never grants release."""
import argparse, array, hashlib, json, math, re, subprocess, sys, tempfile
from fractions import Fraction
from pathlib import Path
from probe_media import display_geometry, parse_float

def digest(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1048576),b''):h.update(b)
    return h.hexdigest()

def require(c,msg):
    if not c:raise ValueError(msg)

def num(x,lo,hi,msg):
    require(type(x) in (float,int) and math.isfinite(x) and lo<=x<=hi,msg)
    return float(x)

def interval(x,limit):
    require(isinstance(x,list) and len(x)==2,'expected two time bounds')
    a,b=(num(i,0,limit,'invalid time bound') for i in x)
    require(a<=b,'backwards interval')
    return a,b

def run(args,t=120):
    p=subprocess.run(args,capture_output=True,timeout=t)
    if p.returncode:raise ValueError('local media operation failed')
    return p.stdout

def score(c):
    # Score is optional and meaningful only with actual human receipt.
    if c.get('review_mode')!='human' or c.get('complete') is not True:
        return 'HOLD'
    require(isinstance(c.get('reviewer'),str) and bool(c['reviewer'].strip()),'missing human reviewer')
    return 'PASS' if num(c.get('score'),0,100,'invalid creative score')>=90 else 'FAIL'

def cue(c,limit,tolerance):
    # Timing intervals denote bounded uncertainty, NOT clip duration.
    a,b=interval(c.get('spoken_onset_bounds_s'),limit)
    x,y=interval(c.get('visual_onset_bounds_s'),limit)
    require(c.get('source_kind') in ('manual-reviewed','offline-asr-candidate'),'missing onset provenance')
    if y<a-tolerance:return 'FAIL_CANDIDATE_EARLY'
    if x>b+tolerance:return 'FAIL_CANDIDATE_LATE'
    if max(abs(x-b),abs(y-a))<=tolerance and c['source_kind']=='manual-reviewed' and c.get('reviewer_confirmed') is True:return 'PASS'
    return 'HOLD'

def motion(c,limit):
    a,b=interval(c.get('span_s'),limit)
    require(b>a,'empty motion span')
    if c.get('review_mode')!='human' or c.get('complete') is not True:return 'HOLD'
    checks=c.get('checks',{})
    names=('natural_speed','stable_identity','contact_and_weight','action_matches_cue')
    if any(checks.get(k)=='FAIL' for k in names):return 'FAIL'
    return 'PASS' if all(checks.get(k)=='PASS' for k in names) else 'HOLD'

def audio_windows(path, windows, rate, channels, duration):
    # Original decoded channels; report RMS per window, no speech inference.
    require(8000<=rate<=384000 and 1<=channels<=32,'invalid decoded audio geometry')
    result=[]
    with path.open('rb') as f:
        for r in windows:
            start,end=interval(r,duration)
            ia,ib=math.floor(start*rate),math.floor(end*rate)
            require(ib>ia and end-start<=30,'audio window length outside (0,30] seconds')
            n=(ib-ia)*channels
            f.seek(ia*channels*4)
            data=array.array('f');data.frombytes(f.read(n*4))
            if sys.byteorder!='little':data.byteswap()
            require(len(data)==n and all(math.isfinite(v) for v in data),'incomplete or invalid PCM window')
            rms=math.sqrt(math.fsum(x*x for x in data)/n)
            require(rms>0,'silent declared active window; review required')
            result.append(20*math.log10(rms))
    return result

def analyze(source,export,plan):
    result={'schema':'narrated-delivery-receipt/1','scope':'local technical evidence and supplied editorial observations only','publication_authorized':False,'release_status':'HOLD','issues':{},'metrics':{}}
    try:
        require(plan.get('schema')=='narrated-delivery-plan/1','unknown plan schema')
        hs,he=digest(source),digest(export)
        result.update(source_sha256=hs,export_sha256=he)
        require(plan.get('source_sha256')==hs and plan.get('export_sha256')==he,'source/export hash mismatch')
        require(plan.get('source_approved') is True,'source approval unverified')
        meta=json.loads(run(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(export)]))
        videos=[s for s in meta['streams'] if s.get('codec_type')=='video' and not s.get('disposition',{}).get('attached_pic')]
        audios=[s for s in meta['streams'] if s.get('codec_type')=='audio']
        require(len(videos)==len(audios)==1,'exactly one video and audio stream required')
        v,a=videos[0],audios[0];fmt=meta['format'];dur=parse_float(fmt.get('duration'))
        require(dur is not None and dur>0,'duration unverified')
        geom,reason=display_geometry(v);require(geom is not None and geom['display_aspect'] is not None,reason or 'display geometry unknown')
        result['metrics'].update(duration_s=dur,bytes=export.stat().st_size,geometry=geom)
        p=plan['destination']
        for k in ['source_reference','checked_at','reviewer','name']:
            require(isinstance(p.get(k),str) and bool(p[k].strip()),'destination contract missing '+k)
        max_d=num(p.get('max_duration_exclusive_s'),.02,86400,'invalid duration limit')
        max_b=num(p.get('max_bytes_exclusive'),1,10**12,'invalid byte limit')
        require(type(p.get('max_bytes_exclusive')) is int,'byte cap must be integer')
        require(p.get('orientation') in ('landscape','portrait','square'),'unknown orientation')
        require(type(p.get('aspect')) is str,'missing target aspect')
        aspect=Fraction(p['aspect'].replace(':','/'));actual=Fraction(geom['display_aspect'])
        orientation='landscape' if actual>1 else 'portrait' if actual<1 else 'square'
        require((aspect>1 and p['orientation']=='landscape') or (aspect<1 and p['orientation']=='portrait') or (aspect==1 and p['orientation']=='square'),'contradictory aspect/orientation')
        for key in ('container','video_codec','audio_codec'):
            require(isinstance(p.get(key),str) and p[key].strip(),'missing '+key)
        checks=[dur<max_d,export.stat().st_size<max_b,orientation==p['orientation'],actual==aspect,
                p['container'] in fmt.get('format_name','').split(','),v.get('codec_name')==p['video_codec'],a.get('codec_name')==p['audio_codec']]
        result['issues']['destination']='PASS' if all(checks) else 'FAIL'
        run(['ffmpeg','-v','error','-xerror','-i',str(export),'-map','0:v:0','-an','-f','null','-'])
        result['issues']['video_decode']='PASS'
        cfg=plan['timing'];tol=num(cfg.get('onset_tolerance_s'),0,2,'invalid tolerance')
        cs=cfg.get('cues');require(isinstance(cs,list) and bool(cs),'no cue evidence')
        ids=[c.get('id') for c in cs];require(all(isinstance(i,str) and bool(i.strip()) for i in ids) and len(set(ids))==len(ids),'duplicate/missing cue IDs')
        result['issues']['cues']={c['id']:cue(c,dur,tol) for c in cs}
        spans=plan.get('motion_spans');require(isinstance(spans,list) and bool(spans),'missing reviewed motion span')
        result['issues']['motion']=[motion(c,dur) for c in spans]
        audio=plan['audio'];windows=audio.get('active_windows_s')
        require(isinstance(windows,list) and len(windows)>=2,'need at least two declared active audio windows')
        cap=num(audio.get('max_rms_spread_db'),0,60,'invalid RMS spread limit')
        with tempfile.TemporaryDirectory() as td:
            pcm=Path(td)/'decoded.f32le'
            run(['ffmpeg','-v','error','-xerror','-i',str(export),'-map','0:a:0','-vn','-c:a','pcm_f32le','-f','f32le',str(pcm)])
            vals=audio_windows(pcm,windows,int(a['sample_rate']),int(a['channels']),dur)
        spread=max(vals)-min(vals)
        result['metrics'].update(active_window_rms_dbfs=vals,active_window_rms_spread_db=spread)
        result['issues']['audio_consistency']='PASS' if spread<=cap else 'FAIL_CANDIDATE'
        result['issues']['human_listening']='PASS' if audio.get('human_listening_confirmed') is True and audio.get('review_mode')=='human' else 'HOLD'
        result['issues']['creative']=score(plan.get('creative',{}))
        result['issues']['mandatory']=plan.get('mandatory_ledger_status') if plan.get('mandatory_ledger_status') in ('PASS','FAIL','HOLD') else 'HOLD'
        require(digest(source)==hs and digest(export)==he,'source/export changed mid-run')
        flat=[x for x in result['issues'].values() if isinstance(x,str)]+list(result['issues']['cues'].values())+result['issues']['motion']
        result['decision']='HOLD_OR_FAIL' if any(x!='PASS' for x in flat) else 'READY_FOR_INDEPENDENT_REVIEW'
    except (ValueError,KeyError,TypeError,AttributeError,OSError,subprocess.TimeoutExpired,OverflowError) as e:
        result['decision']='HOLD_OR_FAIL';result['reason']=str(e)
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path);p.add_argument('export',type=Path);p.add_argument('plan',type=Path);p.add_argument('receipt',type=Path)
    a=p.parse_args()
    try:
        r=analyze(a.source,a.export,json.loads(a.plan.read_text()))
        with a.receipt.open('x') as f:json.dump(r,f,indent=2,allow_nan=False);f.write('\n')
    except (ValueError,OSError) as e:print('HOLD: '+str(e),file=sys.stderr)
    return 2
if __name__=='__main__':sys.exit(main())
