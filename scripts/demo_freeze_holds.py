#!/usr/bin/env python3
"""Reproduce the intentional/partial/open freeze check using authorized local silent inputs.

No network or publication. No raw/derived media belongs in a release repository.
Use a fresh output directory outside the repository. The optional camera is the
exact silent CC0 source identified in evidence/seeded-live-action-demo-notes.md.
"""
import argparse,hashlib,json,subprocess
from pathlib import Path
from detectors import digest,freeze_ffmpeg
from freeze_review import classify,pair_intervals

CAMERA_SHA="10e8a00c1599ab3a97af282da67e2ba7a7cbd0740914e3d8ba5b7c407f3a573b"
def run(args, **kw):
    return subprocess.run(args,check=True,capture_output=True,timeout=120,**kw).stdout
def encode(path,frames,w,h):
    run(["ffmpeg","-v","error","-f","rawvideo","-pix_fmt","rgb24","-video_size",f"{w}x{h}","-r","10","-i","-","-an","-c:v","ffv1",str(path)],input=b"".join(frames))
def assess(path,declared,expected):
    r=freeze_ffmpeg(path,.003,1)
    if r["status"]!="REVIEW_CANDIDATES":raise RuntimeError(r)
    plan={"artifact_sha256":r["sha256"],"declared_holds":[{"start_s":a,"end_s":b,"reason":"deliberate fixture declaration"} for a,b in declared]}
    review=classify(pair_intervals(r["starts_s"],r["ends_s"],r["durations_s"]),plan,r["sha256"])
    seen=[{"start_s":x["start_s"],"end_s":x["end_s"],"category":x["category"],"uncovered":x["uncovered"]} for x in review["intervals"]]
    return {"detector":r,"plan":plan,"expected":expected,"observed":seen,"matched":seen==expected}
def expected(a,b,c,d,e,f):
    return [
        {"start_s":a,"end_s":b,"category":"DECLARED_HOLD_REVIEW","uncovered":[]},
        {"start_s":c,"end_s":e,"category":"PARTIAL_HOLD_REVIEW","uncovered":[{"start_s":d,"end_s":e}]},
        {"start_s":f,"end_s":None,"category":"HOLD_OPEN_END","uncovered":None}]
def seed(frames,pairs):
    result=list(frames)
    for a,b in pairs:result[a:b]=[frames[a]]*(b-a)
    return result
def benchmark(output,camera=None):
    output.mkdir(exist_ok=False)
    w,h=160,90
    animation=[bytes(c for y in range(h) for x in range(w) for c in ((x+23*j)%256,(y*2+37*j)%256,((x+y)*2+61*j)%256)) for j in range(160)]
    a=output/"animation-seeded.mkv"
    encode(a,seed(animation,[(20,50),(70,110),(130,160)]),w,h)
    results={"synthetic_animation_seeded":assess(a,[(2,5),(7,9)],expected(2,5,7,9,11,13))}
    clean=output/"animation-clean.mkv";encode(clean,animation,w,h)
    results["synthetic_animation_clean"]=assess(clean,[],[])
    if camera:
        if digest(camera)!=CAMERA_SHA:raise ValueError("wrong authorized exact CC0 source")
        w,h=320,180;size=w*h*3
        raw=run(["ffmpeg","-v","error","-xerror","-i",str(camera),"-an","-vf","fps=10,scale=320:180","-frames:v","120","-f","rawvideo","-pix_fmt","rgb24","-"])
        if len(raw)!=size*120:raise ValueError("unexpected source frame count")
        frames=[raw[i:i+size] for i in range(0,len(raw),size)]
        p=output/"camera-clean.mkv";encode(p,frames,w,h)
        results["genuine_camera_clean"]=assess(p,[],[])
        p=output/"camera-seeded.mkv";encode(p,seed(frames,[(10,30),(40,70),(90,120)]),w,h)
        results["genuine_camera_seeded"]=assess(p,[(1,3),(4,5.5)],expected(1,3,4,5.5,7,9))
    receipt={"scope":"controlled encoded test cases, not natural defect accuracy or release approval","camera_source_sha256":CAMERA_SHA if camera else None,"cases":results,"all_matched":all(r["matched"] for r in results.values())}
    (output/"receipt.json").write_text(json.dumps(receipt,indent=2)+"\n")
    return receipt
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--output-dir",type=Path,required=True);p.add_argument("--camera",type=Path);a=p.parse_args()
    r=benchmark(a.output_dir,a.camera)
    print(json.dumps({"all_matched":r["all_matched"],"cases":{k:v["matched"] for k,v in r["cases"].items()}},indent=2))
    if not r["all_matched"]:raise SystemExit(2)
