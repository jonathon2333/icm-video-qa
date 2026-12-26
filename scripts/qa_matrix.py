#!/usr/bin/env python3
"""Evidence-first ICM QA matrix: pure decision engine plus strict local receipt validation."""
from __future__ import annotations
import argparse,csv,hashlib,json,math,re,sys
from collections import Counter
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
FIELDS="domain control mode severity metric operator limit unit evidence_method defect_example repair".split()
HEX=re.compile(r"^[0-9a-f]{64}$")
CASE_FIELDS="case_id control_id domain control mode severity variant scenario evidence_method sample_value operator limit unit expected_decision repair execution_scope".split()
def digest(p:Path)->str:
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()
def is_digest(v):return isinstance(v,str) and bool(HEX.fullmatch(v))
def scalar(s):
    if s in ('true','false'):return s=='true'
    return float(s) if '.' in s else int(s)
def controls():
    rows=[];counts=Counter()
    for line in (ROOT/'matrix/controls.psv').read_text(encoding='utf-8').splitlines():
        if not line or line.startswith('#'):continue
        parts=line.split('|')
        if len(parts)!=len(FIELDS):raise ValueError("bad control row")
        x=dict(zip(FIELDS,parts));counts[x['domain']]+=1
        x['control_id']=f"{x['domain'].upper()}-{counts[x['domain']]:02d}"
        x['limit']=scalar(x['limit'])
        if x['mode'] not in ('auto','human','hybrid') or x['severity'] not in ('critical','major','minor') or x['operator'] not in ('eq','le','ge'):raise ValueError(x)
        rows.append(x)
    if len(rows)!=200 or len(counts)!=20 or set(counts.values())!={10} or len({r['metric'] for r in rows})!=200:raise ValueError("matrix inventory mismatch")
    return rows
def value_valid(v,limit):
    if isinstance(limit,bool):return type(v) is bool
    return type(v) in (int,float) and math.isfinite(v)
def compare(v,op,limit):
    if not value_valid(v,limit):return 'HOLD'
    return 'PASS' if {'eq':lambda:v==limit,'le':lambda:v<=limit,'ge':lambda:v>=limit}[op]() else 'FAIL'
def decide(c,e,artifact_sha,*,allow_na=False):
    """Pure rule decision. receipt_verified must be set by trusted local validator, not by untrusted input."""
    if not isinstance(e,dict) or not is_digest(artifact_sha):return 'HOLD','missing or invalid evidence/artifact'
    if e.get('control_id')!=c['control_id']:return 'HOLD','wrong control'
    if e.get('artifact_sha256')!=artifact_sha:return 'HOLD','evidence belongs to a different artifact'
    if e.get('conflict') is not False:return 'HOLD','unresolved conflict or absent conflict status'
    if e.get('receipt_verified') is not True:return 'HOLD','receipt not verified'
    if e.get('scope')=='not_applicable':
        if allow_na and e.get('na_reason') and e.get('na_approved_by') and e.get('reviewer_approved') is True and e.get('reviewer'):return 'NA','explicit reviewed non-applicability'
        return 'HOLD','non-applicability not authorized'
    if e.get('scope')!='applicable':return 'HOLD','scope unknown'
    if c['mode'] in ('human','hybrid') and (e.get('reviewer_approved') is not True or not e.get('reviewer')):return 'HOLD','human review required'
    if e.get('metric')!=c['metric'] or 'value' not in e:return 'HOLD','missing or wrong metric'
    if not value_valid(e['value'],c['limit']):return 'HOLD','wrong evidence type or nonfinite value'
    return compare(e['value'],c['operator'],c['limit']),'observed criterion'
def fixture_values(c):
    limit=c['limit'];op=c['operator']
    if type(limit) is bool:return limit,not limit,limit
    step=1 if type(limit) is int else max(abs(limit)*.1,0.01)
    # count/seconds cannot be negative. For zero ceiling, nominal and boundary share value,
    # but the boundary scenario uses a separate fully reviewed supporting receipt.
    if op=='le':return max(0,limit-step) if limit>=0 else limit-step,limit+step,limit
    if op=='ge':return limit+step,limit-step,limit
    return limit,limit+step,limit
def cases():
    a='a'*64;rows=[]
    for c in controls():
        good,bad,bound=fixture_values(c)
        choices=[
          ('nominal',good,'PASS',f"Observed conforming evidence for {c['control']}; {c['evidence_method']}"),
          ('defect',bad,'FAIL',f"Observed defect on current artifact: {c['defect_example']}"),
          ('boundary',bound,'PASS',f"Independently corroborated alternate valid observation for {c['control']}; exact configured limit for a numeric check."),
          ('missing',None,'HOLD',f"Evidence for {c['metric']} is missing or cannot be reopened; no guessed value allowed."),
          ('conflict',good,'HOLD',f"Otherwise passing {c['metric']} evidence conflicts with a second receipt or references a previous artifact.")
        ]
        for variant,value,expected,scenario in choices:
            e={'control_id':c['control_id'],'artifact_sha256':a,'conflict':False,'receipt_verified':True,'scope':'applicable','metric':c['metric'],'value':value,'reviewer_approved':True,'reviewer':'synthetic-reviewer','evidence_id':f"fixture-{c['control_id']}-{variant}"}
            if variant=='missing':e.pop('value');e['receipt_verified']=False
            if variant=='conflict':
                # Alternate failure mode deterministically across controls.
                if int(c['control_id'][-2:])%2:e['conflict']=True
                else:e['artifact_sha256']='b'*64
            case={**{k:c[k] for k in ['control_id','domain','control','mode','severity','evidence_method','operator','limit','unit','repair']},'case_id':f"{c['control_id']}-{variant.upper()}",'variant':variant,'scenario':scenario,'sample_value':value,'expected_decision':expected,'execution_scope':'synthetic decision evidence only','evidence':e,'artifact_sha256':a}
            rows.append(case)
    assert len(rows)==1000 and len({x['case_id'] for x in rows})==1000
    return rows
def build_matrix():
    rows=cases()
    (ROOT/'matrix/cases.jsonl').write_text(''.join(json.dumps(x,ensure_ascii=False,separators=(',',':'))+'\n' for x in rows),encoding='utf-8')
    with (ROOT/'matrix/matrix.csv').open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=CASE_FIELDS,extrasaction='ignore');w.writeheader();w.writerows(rows)
    return {'controls':200,'cases':1000,'domains':20,'variants':dict(Counter(x['variant'] for x in rows))}
def selftest():
    cs={x['control_id']:x for x in controls()};results=[]
    for case in cases():
        actual,why=decide(cs[case['control_id']],case['evidence'],case['artifact_sha256'])
        results.append({'case_id':case['case_id'],'actual':actual,'expected':case['expected_decision'],'matched':actual==case['expected_decision'],'reason':why})
    return {'execution_scope':'1000 synthetic rule-routing/decision cases; not 1000 observed video defects nor human approvals','case_count':len(results),'matched':sum(x['matched'] for x in results),'distribution':dict(Counter(r['actual'] for r in results)),'cases':results}
def safe_receipt(root:Path,e:dict)->bool:
    try:
        rel=Path(e['receipt_path'])
        if rel.is_absolute() or '..' in rel.parts:return False
        path=(root/rel).resolve(strict=True)
        if not path.is_relative_to(root.resolve()) or not path.is_file():return False
        if not is_digest(e.get('receipt_sha256')) or digest(path)!=e['receipt_sha256']:return False
        source=json.loads(path.read_text(encoding='utf-8'))
        if source.get('artifact_sha256')!=e.get('artifact_sha256') or 'synthetic' in str(source.get('execution_scope','')).lower():return False
        if e.get('evidence_kind')=='local-measurement':
            m=source.get('metrics',{}).get(e.get('metric'),{})
            # Boolean equals integer in Python; enforce exact typed value too.
            return 'value' in m and type(m['value']) is type(e.get('value')) and m['value']==e.get('value')
        if e.get('evidence_kind') in ('human-review','hybrid-reviewed'):
            if source.get('control_id')!=e.get('control_id') or source.get('reviewer')!=e.get('reviewer') or not source.get('evidence_locator') or source.get('reviewer_approved') is not True:return False
            if e.get('scope')=='not_applicable':return source.get('na_reason')==e.get('na_reason') and source.get('na_approved_by')==e.get('na_approved_by')
            return source.get('metric')==e.get('metric') and 'value' in source and type(source['value']) is type(e.get('value')) and source['value']==e.get('value')
        return False
    except (OSError,ValueError,KeyError,TypeError,AttributeError):return False
def review(artifact:Path,ev:Path,profile_path:Path|None):
    # Only local user-provided inputs. No posting, network access, writes to source, or arbitrary code.
    artifact_sha=digest(artifact);top=json.loads(ev.read_text(encoding='utf-8'))
    if top.get('artifact_sha256')!=artifact_sha:raise ValueError("Evidence file references a different artifact")
    if not isinstance(top.get('observations'),list):raise ValueError('observations must be a list')
    if 'synthetic' in str(top.get('execution_scope','')).lower():raise ValueError('Synthetic decision fixtures cannot authorize real media review.')
    profile=json.loads(profile_path.read_text()) if profile_path else {}
    overrides=profile.get('limits',{})
    critiques=controls();ids={c['control_id'] for c in critiques}
    if not set(overrides)<=ids:raise ValueError('unknown profile control override')
    grouped={}
    for e in top['observations']:
        if not isinstance(e,dict) or e.get('control_id') not in ids:raise ValueError('unknown or invalid observation')
        grouped.setdefault(e['control_id'],[]).append(e)
    ledger=[]
    for c in critiques:
        c=c.copy()
        if c['control_id'] in overrides:
            if not value_valid(overrides[c['control_id']],c['limit']):raise ValueError('invalid profile limit')
            c['limit']=overrides[c['control_id']]
        inputs=grouped.get(c['control_id'],[])
        if len(inputs)!=1:outcome,why='HOLD','missing or duplicate/conflicting current observations'
        else:
            e=dict(inputs[0]);e['receipt_verified']=safe_receipt(ev.parent,e)
            if e.get('evidence_kind') not in ('local-measurement','human-review','hybrid-reviewed'):e['receipt_verified']=False
            outcome,why=decide(c,e,artifact_sha,allow_na=profile.get('allow_reviewed_na') is True)
        ledger.append({'control_id':c['control_id'],'severity':c['severity'],'mode':c['mode'],'control':c['control'],'decision':outcome,'reason':why,'repair':c['repair'] if outcome!='PASS' else None})
    counts=Counter(x['decision'] for x in ledger);critical=[x['control_id'] for x in ledger if x['severity']=='critical' and x['decision'] not in ('PASS','NA')]
    # Strict default: all applicable holds and failures block release readiness, even minor defects.
    ready=not critical and counts['FAIL']==0 and counts['HOLD']==0
    return {'execution_scope':'actual artifact evidence ledger; not an authorization to publish','artifact_sha256':artifact_sha,'counts':dict(counts),'critical_nonpasses':critical,'release_review':'READY_FOR_HUMAN_APPROVAL' if ready else 'HOLD','controls':ledger}
def main():
    ap=argparse.ArgumentParser(description=__doc__);sub=ap.add_subparsers(dest='cmd',required=True);sub.add_parser('build');a=sub.add_parser('selftest');a.add_argument('--out',type=Path)
    a=sub.add_parser('review');a.add_argument('artifact',type=Path);a.add_argument('evidence',type=Path);a.add_argument('--profile',type=Path);a.add_argument('--out',type=Path)
    args=ap.parse_args()
    if args.cmd=='build':print(json.dumps(build_matrix(),indent=2));return 0
    if args.cmd=='selftest':r=selftest();code=0 if r['matched']==1000 else 1
    else:r=review(args.artifact,args.evidence,args.profile);code=0 if r['release_review']=='READY_FOR_HUMAN_APPROVAL' else 2
    if args.out:
        with args.out.open('x',encoding='utf-8') as f:f.write(json.dumps(r,indent=2)+'\n')
    print(json.dumps({k:v for k,v in r.items() if k not in ('cases','controls')},indent=2));return code
if __name__=='__main__':sys.exit(main())
