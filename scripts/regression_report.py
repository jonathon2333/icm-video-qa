#!/usr/bin/env python3
"""Hash-bound correction report and exact video packet guards. Never authorizes release."""
import argparse,json,math,re,subprocess
from pathlib import Path
from detectors import digest

def packet_hashes(p):
    r=subprocess.run(["ffprobe","-v","error","-select_streams","v:0","-show_packets","-show_entries","packet=data_hash","-show_data_hash","sha256","-of","json",str(p)],capture_output=True,check=True,timeout=300)
    hashes=[x.get("data_hash") for x in json.loads(r.stdout)["packets"]]
    if not hashes or any(not isinstance(x,str) or not re.fullmatch("SHA256:[0-9a-fA-F]{64}",x) for x in hashes):raise ValueError("missing packet digest")
    return hashes

def compare_guards(before,after,guards):
    out=[]
    for g in guards:
        a,b=g["before_packet_span"];c,d=g["after_packet_span"]
        if not (all(type(x) is int for x in (a,b,c,d)) and 0<=a<b<=len(before) and 0<=c<d<=len(after) and b-a==d-c):raise ValueError("invalid matched packet span")
        eq=sum(x==y for x,y in zip(before[a:b],after[c:d]))
        out.append({"id":g["id"],"before_packet_span":[a,b],"after_packet_span":[c,d],"matching_packets":eq,"total_packets":b-a,"status":"PASS_PACKET_PAYLOAD_PARITY" if eq==b-a else "HOLD_PACKET_DIFFERENCE"})
    return out

def validate_issue(item):
    for k in ("id","expected","observed_before","suggested_repair","observed_after","evidence_locator"):
        if not isinstance(item.get(k),str) or not item[k].strip():raise ValueError("missing issue field "+k)
    for side in ("before","after"):
        a=item[side+"_span_s"]
        if len(a)!=2 or not all(type(x) in (float,int) and math.isfinite(x) for x in a) or not 0<=a[0]<a[1]:raise ValueError("invalid mapped issue span")
    if item.get("outcome") not in ("OBSERVED_CORRECTION","OBSERVED_REMAINING_FAIL","HOLD_UNVERIFIED"):raise ValueError("invalid outcome")
    return item

def verify_evidence(root,refs):
    if not refs:raise ValueError("evidence references required")
    for r in refs:
        p=(root/r["path"]).resolve(strict=True)
        if not p.is_relative_to(root.resolve()) or not p.is_file() or digest(p)!=r["sha256"]:raise ValueError("evidence custody mismatch")
    return refs

def report(before,after,plan,root):
    a=digest(before);b=digest(after)
    if a!=plan["before_sha256"] or b!=plan["after_sha256"] or a==b:raise ValueError("artifact identity mismatch")
    issues=[validate_issue(i) for i in plan["issues"]]
    for issue in issues:verify_evidence(root,issue.get("evidence_refs"))
    if not issues or len({i["id"] for i in issues})!=len(issues):raise ValueError("unique issues needed")
    guards=compare_guards(packet_hashes(before),packet_hashes(after),plan["packet_guards"]) if plan.get("packet_guards") else []
    return {"scope":"private timestamped before/after diagnostic; never authorization","before_sha256":a,"after_sha256":b,"issues":issues,"packet_guards":guards,"packet_limit":"Payload parity in packet order only, not timestamps, sync or visual quality. Retimed/re-encoded guards need separate decoded-frame/semantic review.","release_review":"HOLD","release_reason":"Independent final human/hybrid evidence and existing 200-control ledger must close separately.","missing_guard_evidence":not bool(guards)}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("before",type=Path);p.add_argument("after",type=Path);p.add_argument("plan",type=Path);p.add_argument("--out",type=Path,required=True);args=p.parse_args()
    r=report(args.before,args.after,json.loads(args.plan.read_text()),args.plan.parent);r["plan_sha256"]=digest(args.plan)
    with args.out.open("x") as f:json.dump(r,f,indent=2);f.write("\n")
if __name__=="__main__":main()
