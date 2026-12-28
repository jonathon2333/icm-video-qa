#!/usr/bin/env python3
"""Read-only local media probe: actual decoded metadata, cadence, dark frames, static ROI, PCM clipping.
Does not decide factuality, planar tracking, perceived quality, rights or approval.
"""
from __future__ import annotations
import argparse,array,hashlib,json,math,shutil,subprocess,sys,tempfile
from fractions import Fraction
from pathlib import Path
from qa_matrix import controls,digest

def run(args,timeout=300):
    return subprocess.run(args,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=timeout,check=False)
def jsonprobe(p,extra,timeout):
    r=run(['ffprobe','-v','error',*extra,'-of','json',str(p)],timeout)
    if r.returncode:raise RuntimeError(r.stderr.decode('utf-8','replace')[:1000])
    return json.loads(r.stdout)
def parse_float(v):
    try:
        a=float(v);return a if math.isfinite(a) else None
    except (TypeError,ValueError):return None
def display_geometry(stream):
    """Return oriented pixel dimensions and display aspect for an orthogonal display matrix.

    Non-right-angle, scaled, skewed or ambiguous transforms are not a reliable
    delivery geometry measurement. No content-uprightness or platform playback claim.
    """
    w,h=stream.get('width'),stream.get('height')
    if type(w) is not int or type(h) is not int or min(w,h)<=0:
        return None,'invalid coded dimensions'
    matrices=[d for d in stream.get('side_data_list',[]) if d.get('side_data_type')=='Display Matrix']
    tag=stream.get('tags',{}).get('rotate')
    angle=0
    if matrices:
        if len(matrices)!=1:return None,'multiple display matrices'
        d=matrices[0]
        a=parse_float(d.get('rotation'))
        if a is None or abs(a/90-round(a/90))>1e-8:return None,'rotation is not a measured right angle'
        angle=int(round(a/90))*90%360
        if tag is not None:
            t=parse_float(tag)
            if t is None or abs((t-a+180)%360-180)>1e-8:return None,'conflicting rotation tag and display matrix'
        try:
            rows=[[int(n) for n in row.split(':',1)[1].split()] for row in d['displaymatrix'].strip().splitlines()]
            if len(rows)!=3 or any(len(row)!=3 for row in rows):raise ValueError
            # FFmpeg display matrix fixed-point layout. Accept only exact unit
            # orthogonal pure rotation; reject reflection, scale and perspective.
            expected={0:(65536,0,0,65536),90:(0,-65536,65536,0),180:(-65536,0,0,-65536),270:(0,65536,-65536,0)}
            if (rows[0][0],rows[0][1],rows[1][0],rows[1][1])!=expected[angle] or rows[0][2]!=0 or rows[1][2]!=0 or rows[2]!=[0,0,1073741824]:
                return None,'display matrix is not an exact unit rotation'
        except (KeyError,IndexError,TypeError,ValueError):
            return None,'display matrix entries unavailable'
    elif tag is not None:
        t=parse_float(tag)
        if t is None or t%360!=0:return None,'rotation tag without verified display matrix'
    if angle in (90,270):ow,oh=h,w
    else:ow,oh=w,h
    try:
        sar=Fraction((stream.get('sample_aspect_ratio') or '1:1').replace(':','/'))
        if sar<=0:raise ValueError
        aspect=Fraction(w,h)*sar
        if angle in (90,270):aspect=1/aspect
    except (ValueError,ZeroDivisionError,AttributeError):
        aspect=None
    return {'coded_width':w,'coded_height':h,'display_width':ow,'display_height':oh,'rotation_degrees':angle,'display_aspect':str(aspect) if aspect is not None else None},None

def ranges(profile,key):
    ri=profile.get(key,[])
    if not isinstance(ri,list):raise ValueError(key)
    for a,b in ri:
        if type(a) is not int or type(b) is not int or not 0<=a<b:raise ValueError(f'invalid frame span {key}')
    return ri
def in_range(i,rs):return any(a<=i<b for a,b in rs)
def analyze(artifact,profile,output,timeout=300):
    p=artifact.resolve(strict=True)
    if not p.is_file():raise ValueError('artifact must be a local file')
    if not shutil.which('ffmpeg') or not shutil.which('ffprobe'):raise RuntimeError('FFmpeg and ffprobe must be on PATH')
    output.mkdir(parents=True,exist_ok=False)
    sha=digest(p);version=run(['ffmpeg','-version'],timeout).stdout.decode('utf-8','replace').splitlines()[0]
    meta=jsonprobe(p,['-show_format','-show_streams'],timeout)
    vs=[s for s in meta.get('streams',[]) if s.get('codec_type')=='video' and not s.get('disposition',{}).get('attached_pic')]
    aud=[s for s in meta.get('streams',[]) if s.get('codec_type')=='audio']
    metrics={};not_measured=[];diagnostics={'engine':version,'video_streams':len(vs),'audio_streams':len(aud),'metadata':meta}
    def emit(key,v,detail):
        metrics[key]={'value':v,'method':detail}
    def absent(key,reason):not_measured.append({'metric':key,'reason':reason})
    if 'expected_sha256' in profile:emit('export_hash_matches',sha==profile['expected_sha256'],'SHA-256 over entire file')
    if 'audio_required' in profile:emit('audio_presence_matches',bool(aud)==profile['audio_required'],'stream inventory')
    if 'max_bytes' in profile:emit('file_size_over_limit_bytes',max(0,p.stat().st_size-int(profile['max_bytes'])),'actual file bytes')
    if 'expected_stream_count' in profile:emit('unplanned_stream_count',abs(len(meta['streams'])-profile['expected_stream_count']),'stream count difference from approved profile')
    duration=parse_float(meta.get('format',{}).get('duration'))
    if duration is not None and 'duration_seconds' in profile:emit('duration_error_seconds',abs(duration-profile['duration_seconds']),'actual container duration vs approved plan')
    if 'container' in profile:emit('container_matches',profile['container'] in meta.get('format',{}).get('format_name','').split(','),'container format aliases')
    if len(vs)==1:
        s=vs[0]
        geometry,geometry_hold=display_geometry(s)
        diagnostics['display_geometry']=geometry
        if geometry_hold:diagnostics['display_geometry_hold']=geometry_hold
        for key in ('width','height'):
            if key in profile:
                if geometry:emit(key+'_matches',geometry['display_'+key]==profile[key],'oriented decoded pixel '+key+' from orthogonal display matrix and stream dimensions')
                else:absent(key+'_matches',geometry_hold)
        for key,field in [('video_codec','codec_name'),('pixel_format','pix_fmt')]:
            if key in profile:emit(key+'_matches',s.get(field)==profile[key],field+' from stream metadata')
        if 'fps' in profile:
            try:emit('frame_rate_matches',Fraction(s['avg_frame_rate'])==Fraction(str(profile['fps'])),'exact rational reported average rate; timestamp checks separate')
            except (KeyError,ZeroDivisionError,ValueError):absent('frame_rate_matches','rate unavailable')
        if 'display_aspect' in profile:
            try:
                if not geometry or geometry['display_aspect'] is None:absent('aspect_ratio_matches',geometry_hold or 'invalid pixel aspect')
                else:emit('aspect_ratio_matches',Fraction(geometry['display_aspect'])==Fraction(str(profile['display_aspect']).replace(':','/')),'oriented dimensions and sample aspect ratio')
            except (ZeroDivisionError,KeyError,ValueError):absent('aspect_ratio_matches','invalid expected display aspect')
        if 'color_metadata' in profile:
            emit('color_metadata_matches',all(s.get(k)==v for k,v in profile['color_metadata'].items()),'configured color tag equality only; visual color conversion separate')
        frames=jsonprobe(p,['-select_streams','v:0','-show_frames','-show_entries','frame=best_effort_timestamp_time'],timeout).get('frames',[])
        pts=[parse_float(f.get('best_effort_timestamp_time')) for f in frames];diagnostics['decoded_frame_count']=len(frames)
        if 'expected_frames' in profile:emit('frame_count_matches',len(frames)==profile['expected_frames'],'ffprobe decoded frames, not header count')
        if pts and all(x is not None for x in pts):
            dt=[b-a for a,b in zip(pts,pts[1:])]
            emit('nonmonotonic_pts',sum(x<=0 for x in dt),'decoded presentation-order timestamps')
            if 'fps' in profile and profile.get('cadence')=='CFR':
                cadence=1/float(Fraction(str(profile['fps'])));tol=max(float(profile.get('pts_tolerance_s',.001)),1e-6)
                emit('unplanned_timestamp_gaps',sum(abs(x-cadence)>tol for x in dt),'PTS delta differs from configured CFR cadence')
        else:absent('nonmonotonic_pts','decoded timestamps unavailable')
        # Always stream to bounded temp files, not memory proportional to video duration. Output is 64x36 luma.
        if profile.get('inspect_black_frames') is True or 'motion_spans' in profile or 'static_spans' in profile:
            black_spans=ranges(profile,'intentional_black_spans');motion_spans=ranges(profile,'motion_spans');static_spans=ranges(profile,'static_spans')
            with tempfile.TemporaryDirectory() as td:
                raw=Path(td)/'gray.raw'
                result=run(['ffmpeg','-v','error','-xerror','-i',str(p),'-map','0:v:0','-an','-vf','scale=64:36:flags=area,format=gray','-fps_mode','passthrough','-f','rawvideo',str(raw)],timeout)
                if result.returncode:raise RuntimeError('raw frame decode failed: '+result.stderr.decode('utf-8','replace')[:500])
                FS=64*36;black=0;duplicate_runs=0;prev=None;prevdup=False;count=0;hold_max={}
                with raw.open('rb') as f:
                    while True:
                        data=f.read(FS)
                        if not data:break
                        if len(data)!=FS:raise RuntimeError('incomplete decoded frame')
                        i=count;count+=1
                        if sum(v<=profile.get('black_pixel_max',16) for v in data)/FS>=profile.get('black_fraction',.98) and not in_range(i,black_spans):black+=1
                        duplicate=prev==data and in_range(i,motion_spans)
                        if duplicate and not prevdup:duplicate_runs+=1
                        prevdup=duplicate;prev=data
                        for k,(lo,hi) in enumerate(static_spans):
                            if lo<=i<hi:
                                if k not in hold_max:hold_max[k]={'span':[lo,hi],'anchor':data,'max_mean_abs_luma_difference':0.0,'frames':0}
                                ent=hold_max[k];ent['frames']+=1;ent['max_mean_abs_luma_difference']=max(ent['max_mean_abs_luma_difference'],sum(abs(a-b) for a,b in zip(ent['anchor'],data))/FS)
                if count!=len(frames):raise RuntimeError(f'decoded frame counts differ {count}/{len(frames)}')
                if any(b>count for rs in [black_spans,motion_spans,static_spans] for a,b in rs):raise ValueError('span exceeds decoded frame count')
                if profile.get('inspect_black_frames'):emit('unplanned_black_frames',black,'downscaled full-frame gray fraction; black thresholds and intentional spans configured')
                if 'motion_spans' in profile:diagnostics['exact_duplicate_runs_in_motion_spans']=duplicate_runs
                for e in hold_max.values():e.pop('anchor')
                diagnostics['static_hold_luma_triage']=list(hold_max.values())
                # Static low-resolution luma and exact duplicate detection are not proof of physical tracking or UX.
    else:absent('frame_count_matches','exactly one non-attached video stream required for this probe')
    # Decode video and audio independently for separate diagnostics. -xerror rejects decoding errors.
    if vs:
        r=run(['ffmpeg','-v','error','-xerror','-i',str(p),'-map','0:v','-an','-f','null','-'],timeout);diagnostics['video_decode_returncode']=r.returncode
        diagnostics['video_decode_stderr']=r.stderr.decode('utf-8','replace')[:1000]
    if aud:
        r=run(['ffmpeg','-v','error','-xerror','-i',str(p),'-map','0:a','-vn','-f','null','-'],timeout)
        emit('audio_decode_errors',0 if r.returncode==0 else 1,'full audio decode with FFmpeg -xerror; count is failure indicator')
        if len(aud)==1:
            s=aud[0]
            if 'audio_codec' in profile:emit('audio_codec_matches',s.get('codec_name')==profile['audio_codec'],'audio codec metadata')
            if 'channels' in profile:emit('audio_channel_map_matches',s.get('channels')==profile['channels'] and ('channel_layout' not in profile or s.get('channel_layout')==profile['channel_layout']),'channel count/layout; listening still required')
            if profile.get('measure_pcm_clipping') is True and r.returncode==0:
                with tempfile.TemporaryDirectory() as td:
                    raw=Path(td)/'audio.pcm'
                    clip=run(['ffmpeg','-v','error','-xerror','-i',str(p),'-map','0:a:0','-vn','-c:a','pcm_s16le','-f','s16le',str(raw)],timeout)
                    if clip.returncode==0:
                        n=clipped=0
                        with raw.open('rb') as f:
                            for bz in iter(lambda:f.read(262144),b''):
                                ar=array.array('h');ar.frombytes(bz)
                                if sys.byteorder!='little':ar.byteswap()
                                n+=len(ar);clipped+=sum(x<=-32768 or x>=32767 for x in ar)
                        if n:emit('clipped_sample_fraction',clipped/n,'decoded PCM full-scale fraction; not oversampled true peak')
                        else:absent('clipped_sample_fraction','zero decoded audio samples')
            if len(vs)==1 and 'measure_duration_delta' in profile and profile['measure_duration_delta'] is True:
                a=parse_float(s.get('duration'));b=parse_float(vs[0].get('duration'))
                if a is not None and b is not None:emit('unplanned_av_duration_delta_seconds',abs(a-b),'stream duration difference only; no lip-sync claim')
    diag={'artifact_sha256':sha,'artifact_bytes':p.stat().st_size,'execution_scope':'actual local media mechanical measurements only','metrics':metrics,'not_measured':not_measured,'diagnostics':diagnostics}
    receipt=output/'probe-receipt.json';receipt.write_text(json.dumps(diag,indent=2)+'\n')
    rh=digest(receipt);observations=[]
    cmap={c['metric']:c for c in controls()}
    for key,item in metrics.items():
        c=cmap[key]
        observations.append({'control_id':c['control_id'],'metric':key,'value':item['value'],'artifact_sha256':sha,'conflict':False,'scope':'applicable','evidence_kind':'local-measurement','receipt_path':receipt.name,'receipt_sha256':rh,'reviewer_approved':False,'reviewer':None})
    ev={'artifact_sha256':sha,'execution_scope':'actual mechanical probe; human and hybrid controls await review','observations':observations}
    (output/'observations.json').write_text(json.dumps(ev,indent=2)+'\n')
    return diag

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('artifact',type=Path);ap.add_argument('profile',type=Path);ap.add_argument('out',type=Path);ap.add_argument('--timeout',type=int,default=300);args=ap.parse_args()
    if args.timeout<1:raise ValueError('timeout must be positive')
    d=analyze(args.artifact,json.loads(args.profile.read_text()),args.out,args.timeout)
    print(json.dumps({'artifact_sha256':d['artifact_sha256'],'metrics_measured':len(d['metrics']),'not_measured':d['not_measured'],'scope':d['execution_scope']},indent=2))
if __name__=='__main__':main()
