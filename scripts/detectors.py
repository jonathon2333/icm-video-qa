#!/usr/bin/env python3
"""Optional local-only scene, OCR and ASR triage. Receipts are private and not release verdicts."""
import argparse,csv,hashlib,importlib.metadata,io,json,math,re,subprocess,tempfile
from pathlib import Path
from freeze_review import pair_intervals, classify, parse_events

def digest(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''): h.update(b)
    return h.hexdigest()

def command(args, timeout=300):
    return subprocess.run(args, capture_output=True, check=True, timeout=timeout)

def tokens(text):
    return re.findall(r"[^\W_]+",text.casefold(),flags=re.UNICODE)

def contains_phrase(text,expected):
    t,e=tokens(text),tokens(expected)
    if not e: raise ValueError("expected phrase must contain words")
    return any(t[i:i+len(e)]==e for i in range(len(t)-len(e)+1))

def receipt(path,backend,version):
    return {"scope":"private actual-media detector candidates, not editor or release verdicts","sha256":digest(path),"backend":backend,"version":version}

def positive(value, maximum=None):
    if not math.isfinite(value) or value<=0 or (maximum is not None and value>maximum): raise ValueError("invalid threshold")

def parse_scene_log(log):
    return [float(s) for s in re.findall(r"\bpts_time:([0-9]+(?:\.[0-9]+)?)\b",log)]

def scene_ffmpeg(path,threshold=.3,timeout=300):
    positive(threshold,1)
    r=command(["ffmpeg","-hide_banner","-nostats","-threads","1","-xerror","-i",str(path),"-map","0:v:0","-an","-vf",f"select=gt(scene\\,{threshold}),showinfo","-f","null","-"],timeout)
    v=command(["ffmpeg","-version"]).stdout.decode().splitlines()[0]
    return {**receipt(path,"ffmpeg-scene",v),"threshold":threshold,"cuts_s":parse_scene_log(r.stderr.decode(errors='replace')),"status":"REVIEW_CANDIDATES"}

def freeze_ffmpeg(path,noise=.003,duration=2.0,timeout=300):
    positive(noise,1);positive(duration)
    before_sha=digest(path)
    r=command(["ffmpeg","-hide_banner","-nostats","-threads","1","-xerror","-i",str(path),"-map","0:v:0","-an","-vf",f"freezedetect=n={noise}:d={duration}","-f","null","-"],timeout)
    log=r.stderr.decode(errors="replace")
    v=command(["ffmpeg","-version"]).stdout.decode().splitlines()[0]
    base={**receipt(path,"ffmpeg-freezedetect",v),"noise":noise,"duration_threshold_s":duration}
    if base["sha256"] != before_sha:
        return {**base,"status":"HOLD_SOURCE_CHANGED","reason":"Source hash changed during detection"}
    try: events=parse_events(log)
    except ValueError as e:
        return {**base,"status":"HOLD_INVALID_FREEZE_EVIDENCE","reason":str(e)}
    return {**base,"starts_s":events["start"],"ends_s":events["end"],"durations_s":events["duration"],"status":"REVIEW_CANDIDATES","note":"Intentional static boards are not defects; trailing freeze may have no reported end."}

def match_reference(segments,phrases):
    observed=tokens(" ".join(s["text"] for s in segments))
    expected=[]
    for text in phrases:
        e=tokens(text)
        if not e:raise ValueError("empty reference phrase")
        expected.extend(e)
    def count(seq,sub): return sum(seq[i:i+len(sub)]==sub for i in range(len(seq)-len(sub)+1))
    rows=[]
    for text in phrases:
        e=tokens(text)
        rows.append({"reference":text,"expected_exact_occurrences":count(expected,e),"observed_exact_occurrences":count(observed,e)})
    return {"expected_words":len(expected),"observed_words":len(observed),"reference_cues":len(rows),"exact_phrase_present":sum(r["observed_exact_occurrences"]>0 for r in rows),"missing_exact_candidates":[r for r in rows if r["observed_exact_occurrences"]<r["expected_exact_occurrences"]],"extra_exact_candidates":[r for r in rows if r["observed_exact_occurrences"]>r["expected_exact_occurrences"]],"note":"Exact phrase absence can result from ASR recognition differences; verify against audio. Presence does not establish cue timing."}

def compare_timed_reference(segments,cues):
    words=[]
    for s in segments:
        for w in s.get("words",[]):
            if w.get("start") is None or w.get("end") is None: continue
            words.extend((token,float(w["start"]),float(w["end"])) for token in tokens(w["word"]))
    observed=[w[0] for w in words]; results=[]
    for cue in cues:
        phrase=tokens(cue["text"]); start=float(cue["start_s"]); end=float(cue["end_s"])
        if not phrase or not 0<=start<end or not math.isfinite(end):raise ValueError("invalid cue")
        matches=[i for i in range(len(observed)-len(phrase)+1) if observed[i:i+len(phrase)]==phrase]
        if not matches:
            results.append({"cue_start_s":start,"cue_end_s":end,"status":"HOLD_NO_EXACT_ASR_MATCH"});continue
        i=min(matches,key=lambda i:abs(words[i][1]-start));actual_start=words[i][1];actual_end=words[i+len(phrase)-1][2]
        results.append({"cue_start_s":start,"cue_end_s":end,"actual_start_s":actual_start,"actual_end_s":actual_end,"start_offset_s":round(actual_start-start,6),"end_offset_s":round(actual_end-end,6),"matching_occurrences":len(matches),"status":"REVIEW_CANDIDATE"})
    return results

def scene_pyscenedetect(path,threshold=27.0):
    positive(threshold)
    try:
        from scenedetect import detect, ContentDetector
        version=importlib.metadata.version("scenedetect-headless")
    except (ImportError,importlib.metadata.PackageNotFoundError) as e:
        return {**receipt(path,"pyscenedetect",None),"status":"HOLD_DEPENDENCY","reason":str(e)}
    if version!="0.7.4":
        return {**receipt(path,"pyscenedetect",version),"status":"HOLD_UNQUALIFIED_VERSION"}
    scenes=detect(str(path),ContentDetector(threshold=threshold))
    return {**receipt(path,"pyscenedetect",version),"threshold":threshold,"cuts_s":[float(s.get_seconds()) for s,_ in scenes[1:]],"status":"REVIEW_CANDIDATES"}

def parse_tsv(tsv):
    rows=list(csv.DictReader(io.StringIO(tsv),delimiter="\t"))
    words=[]
    for r in rows:
        if r.get("level")!="5" or not r.get("text","").strip():continue
        conf=float(r["conf"])
        if not math.isfinite(conf):raise ValueError("OCR confidence invalid")
        words.append({"text":r["text"],"confidence":conf,"box_px":[int(r[k]) for k in ("left","top","width","height")]})
    return words

def ocr(path,times,width,expected=None,timeout=300):
    if width<100 or width>4096 or not times or len(times)>100 or any(not math.isfinite(t) or t<0 for t in times): raise ValueError("invalid OCR sample plan")
    version=command(["tesseract","--version"]).stdout.decode().splitlines()[0]
    if not version.startswith("tesseract 5.5.0"):
        return {**receipt(path,"tesseract",version),"status":"HOLD_UNQUALIFIED_VERSION"}
    results=[]
    with tempfile.TemporaryDirectory() as tmp:
        img=Path(tmp)/"frame.png"
        for t in times:
            command(["ffmpeg","-v","error","-threads","1","-y","-ss",str(t),"-i",str(path),"-frames:v","1","-vf",f"scale={width}:-2","-threads","1",str(img)],timeout)
            if not img.exists():raise RuntimeError("frame unavailable at requested timestamp")
            r=command(["tesseract",str(img),"stdout","-l","eng","--psm","11","tsv"],timeout)
            words=parse_tsv(r.stdout.decode(errors='replace'))
            text=" ".join(w["text"] for w in words)
            results.append({"requested_s":t,"word_count":len(words),"words":words,"phrase_detected":contains_phrase(text,expected) if expected else None})
            img.unlink()
    return {**receipt(path,"tesseract",version),"sample_width_px":width,"expected_phrase":expected,"samples":results,"status":"REVIEW_CANDIDATES","note":"OCR omission or confidence is not proof of unreadable typography or factual error."}

def verify_model(model,manifest):
    if not isinstance(manifest.get("files"),dict) or not manifest["files"] or not manifest.get("revision"):raise ValueError("model revision and files required")
    if not {"model.bin","tokenizer.json","config.json"}.issubset(manifest["files"]):raise ValueError("required offline model files missing")
    for name,expected in manifest["files"].items():
        if Path(name).name!=name or not re.fullmatch("[0-9a-f]{64}",expected):raise ValueError("invalid model manifest entry")
        p=model/name
        if not p.is_file() or digest(p)!=expected:raise ValueError("model hash mismatch: "+name)

def transcribe(path,model,manifest_path,timeout=300):
    manifest=json.loads(manifest_path.read_text());verify_model(model,manifest)
    try:
        import numpy as np
        from faster_whisper import WhisperModel
        version=importlib.metadata.version("faster-whisper")
    except (ImportError,importlib.metadata.PackageNotFoundError) as e:
        return {**receipt(path,"faster-whisper",None),"status":"HOLD_DEPENDENCY","reason":str(e)}
    if version!="1.2.1":return {**receipt(path,"faster-whisper",version),"status":"HOLD_UNQUALIFIED_VERSION"}
    samples=command(["ffmpeg","-v","error","-xerror","-i",str(path),"-map","0:a:0","-vn","-ac","1","-ar","16000","-f","f32le","-"],timeout).stdout
    model_instance=WhisperModel(str(model),device="cpu",compute_type="int8",cpu_threads=4,num_workers=1,local_files_only=True)
    segments,info=model_instance.transcribe(np.frombuffer(samples,np.float32),language="en",beam_size=5,word_timestamps=True,vad_filter=True,vad_parameters={"min_silence_duration_ms":500})
    out=[{"start":s.start,"end":s.end,"text":s.text.strip(),"words":[{"start":w.start,"end":w.end,"word":w.word,"probability":w.probability} for w in s.words or []]} for s in segments]
    return {**receipt(path,"faster-whisper",version),"model_revision":manifest["revision"],"audio_duration_s":info.duration,"segments":out,"status":"REVIEW_CANDIDATES","note":"ASR hypotheses and word timestamps need independent reference and listening; not voice identity or phoneme sync proof."}

def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument("media",type=Path);a.add_argument("--out",type=Path,required=True)
    p=a.add_subparsers(dest="kind",required=True)
    s=p.add_parser("scene");s.add_argument("--backend",choices=["ffmpeg","pyscenedetect"],default="ffmpeg");s.add_argument("--threshold",type=float)
    f=p.add_parser("freeze");f.add_argument("--noise",type=float,default=.003);f.add_argument("--duration",type=float,default=2.0);f.add_argument("--hold-plan",type=Path,help="JSON hash-bound declared static holds; no auto-pass")
    o=p.add_parser("ocr");o.add_argument("--times",type=float,nargs="+",required=True);o.add_argument("--width",type=int,default=360);o.add_argument("--expected")
    t=p.add_parser("asr");t.add_argument("--model",type=Path,required=True);t.add_argument("--manifest",type=Path,required=True);t.add_argument("--reference",type=Path)
    args=a.parse_args();src=args.media.resolve(strict=True)
    if not src.is_file():raise ValueError("local media file required")
    if args.kind=="scene":
        result=scene_ffmpeg(src,args.threshold if args.threshold is not None else .3) if args.backend=="ffmpeg" else scene_pyscenedetect(src,args.threshold if args.threshold is not None else 27.0)
    elif args.kind=="freeze":
        result=freeze_ffmpeg(src,args.noise,args.duration)
        if args.hold_plan and result["status"]=="REVIEW_CANDIDATES":
            try:
                plan_bytes=args.hold_plan.read_bytes()
                plan=json.loads(plan_bytes)
                intervals=pair_intervals(result["starts_s"],result["ends_s"],result["durations_s"])
                result["hold_review"]=classify(intervals,plan,result["sha256"])
                result["hold_plan_sha256"]=hashlib.sha256(plan_bytes).hexdigest()
            except (ValueError,OSError) as e:
                result["status"]="HOLD_INVALID_FREEZE_EVIDENCE"
                result["reason"]=str(e)
    elif args.kind=="ocr":result=ocr(src,args.times,args.width,args.expected)
    else:
        result=transcribe(src,args.model,args.manifest)
        if args.reference and result["status"]=="REVIEW_CANDIDATES":
            result["reference_sha256"]=digest(args.reference);ref=json.loads(args.reference.read_text())
            if not isinstance(ref,list) or not ref:raise ValueError("reference must be nonempty list")
            if isinstance(ref[0],dict):
                result["comparison"]=match_reference(result["segments"],[cue["text"] for cue in ref]);result["timing_candidates"]=compare_timed_reference(result["segments"],ref)
            else:result["comparison"]=match_reference(result["segments"],ref)
    with args.out.open("x") as f:json.dump(result,f,indent=2);f.write("\n")
    if result["status"].startswith("HOLD"):raise SystemExit(2)
if __name__=="__main__":main()
