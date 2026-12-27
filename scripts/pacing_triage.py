#!/usr/bin/env python3
"""Local audio quiet-interval triage. Never calls pauses defects or trims media."""
import argparse,hashlib,json,math,re,subprocess
from pathlib import Path

PAIR=re.compile(r"silence_end:\s*([\d.]+)\s*\|\s*silence_duration:\s*([\d.]+)")

def summarize(log, min_seconds=.8, long_seconds=3.0):
    if not (math.isfinite(min_seconds) and math.isfinite(long_seconds) and 0 < min_seconds <= long_seconds):
        raise ValueError("invalid quiet-span thresholds")
    spans=[]
    for end,length in PAIR.findall(log):
        end,length=float(end),float(length)
        if not math.isfinite(end) or not math.isfinite(length) or length<0 or end-length < -.001:
            raise ValueError("invalid silence interval")
        if length+1e-6>=min_seconds:
            spans.append({"start_s":round(max(0,end-length),6),"end_s":end,"duration_s":length,"review_candidate":length>long_seconds})
    return {"intervals":spans,"interval_count":len(spans),"quiet_total_s":round(sum(s["duration_s"] for s in spans),6),"long_count":sum(s["review_candidate"] for s in spans),"longest_s":max((s["duration_s"] for s in spans),default=0)}

def run_media(path, noise_db=-35, min_seconds=.8, long_seconds=3, timeout=300):
    if not math.isfinite(noise_db) or noise_db>=0: raise ValueError("noise_db must be finite and negative")
    if not (math.isfinite(min_seconds) and math.isfinite(long_seconds) and 0 < min_seconds <= long_seconds): raise ValueError("invalid quiet-span thresholds")
    path=Path(path).resolve(strict=True)
    if not path.is_file(): raise ValueError("local artifact file required")
    with path.open("rb") as f: digest=hashlib.file_digest(f,"sha256").hexdigest() if hasattr(hashlib,"file_digest") else hashlib.sha256(f.read()).hexdigest()
    p=subprocess.run(["ffprobe","-v","error","-select_streams","a","-show_entries","stream=index","-of","json",str(path)],capture_output=True,text=True,timeout=timeout,check=True)
    n=len(json.loads(p.stdout)["streams"])
    result={"sha256":digest,"method":"FFmpeg silencedetect; quiet candidates only, not defects", "noise_db":noise_db,"min_seconds":min_seconds,"long_seconds":long_seconds,"audio_streams":n}
    if not n: return {**result,"status":"NO_AUDIO_STREAM","intervals":None,"note":"Intentional silence must be checked against approved delivery profile."}
    if n!=1: return {**result,"status":"HOLD_MULTIPLE_AUDIO_STREAMS","intervals":None,"note":"Choose and document the intended mix before analysis."}
    p=subprocess.run(["ffmpeg","-hide_banner","-nostats","-xerror","-i",str(path),"-map","0:a:0","-vn","-af",f"silencedetect=noise={noise_db}dB:d={min_seconds}","-f","null","-"],capture_output=True,text=True,timeout=timeout,check=True)
    return {**result,"status":"MEASURED_REVIEW_REQUIRED",**summarize(p.stderr,min_seconds,long_seconds),"note":"Cross-check visuals, speech boundaries and approved cue map; never auto-cut or score a quiet span as a defect."}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("media",type=Path);p.add_argument("--out",type=Path,required=True);p.add_argument("--noise-db",type=float,default=-35);p.add_argument("--min-seconds",type=float,default=.8);p.add_argument("--long-seconds",type=float,default=3);a=p.parse_args()
    result=run_media(a.media,a.noise_db,a.min_seconds,a.long_seconds)
    with a.out.open("x") as f: json.dump(result,f,indent=2);f.write("\n")
if __name__=="__main__": main()
