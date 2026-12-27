#!/usr/bin/env python3
"""Local, manually anchored visual diagnostics. Does not detect corners or segment foreground."""
import argparse,io,json,math,subprocess
from pathlib import Path
from detectors import digest
try:
    import numpy as np
    from PIL import Image
except ImportError:
    np=Image=None

def deps():
    if np is None or Image is None:raise RuntimeError("HOLD: install qualified NumPy and Pillow")
    if np.__version__!="2.3.5" or Image.__version__!="13.0.0":raise RuntimeError("HOLD: unqualified NumPy/Pillow versions")

def get_image(path,frame=None):
    deps()
    if frame is None:return Image.open(path).convert("RGB")
    if type(frame) is not int or frame<0:raise ValueError("invalid frame index")
    r=subprocess.run(["ffmpeg","-v","error","-xerror","-i",str(path),"-map","0:v:0","-vf",f"select=eq(n\\,{frame})","-frames:v","1","-threads","1","-f","image2pipe","-vcodec","png","-"],capture_output=True,check=True,timeout=300)
    if not r.stdout:raise ValueError("requested decoded frame unavailable")
    return Image.open(io.BytesIO(r.stdout)).convert("RGB")

def valid_quad(q,w,h):
    q=np.asarray(q,float)
    if q.shape!=(4,2) or not np.isfinite(q).all():raise ValueError("four finite corners required in TL/TR/BR/BL order")
    if ((q[:,0]<0)|(q[:,0]>=w)|(q[:,1]<0)|(q[:,1]>=h)).any():raise ValueError("HOLD: at least one quad corner outside canvas")
    edges=np.roll(q,-1,axis=0)-q
    nxt=np.roll(edges,-1,axis=0);cross=edges[:,0]*nxt[:,1]-edges[:,1]*nxt[:,0]
    if not (cross>1).all():raise ValueError("HOLD: degenerate/non-convex quad or wrong winding")
    return q

def rectify(im,quad,size=(160,160)):
    deps();q=valid_quad(quad,*im.size);w,h=size
    if not (8<=w<=512 and 8<=h<=512):raise ValueError("invalid canonical size")
    src=[(0,0),(w-1,0),(w-1,h-1),(0,h-1)]
    A=[];b=[]
    for (x,y),(u,v) in zip(src,q):
        A.extend(([x,y,1,0,0,0,-u*x,-u*y],[0,0,0,x,y,1,-v*x,-v*y]));b.extend((u,v))
    coef=np.linalg.solve(np.asarray(A,float),np.asarray(b,float))
    return im.transform(size,Image.Transform.PERSPECTIVE,coef.tolist(),Image.Resampling.BICUBIC)

def difference(a,b,roi=None,threshold=25):
    if a.size!=b.size:raise ValueError("aligned equal-size images required")
    if not math.isfinite(threshold) or not 0<=threshold<=255:raise ValueError("invalid pixel threshold")
    w,h=a.size
    if roi is not None:
        x,y,z,k=roi
        if not 0<=x<z<=w or not 0<=y<k<=h:raise ValueError("invalid ROI")
        a=a.crop(roi);b=b.crop(roi)
    d=np.abs(np.asarray(a,dtype=float)-np.asarray(b,dtype=float))
    return {"mean_absolute_rgb_0_255":round(float(d.mean()),6),"fraction_any_channel_over_threshold":round(float((d.max(axis=2)>threshold).mean()),6),"threshold_0_255":threshold,"pixel_count":int(d.shape[0]*d.shape[1])}

def planar_pair(a,b,qa,qb,observed_all,size=(160,160)):
    if observed_all is not True:return {"status":"HOLD_UNOBSERVED_CORNERS"}
    try: x=valid_quad(qa,*a.size);y=valid_quad(qb,*b.size);ar=rectify(a,x,size);br=rectify(b,y,size)
    except (ValueError,np.linalg.LinAlgError) as e:return {"status":"HOLD_INVALID_GEOMETRY","reason":str(e)}
    return {"status":"REVIEW_CANDIDATES","canonical_px":list(size),"mean_corner_displacement_px":float(np.linalg.norm(y-x,axis=1).mean()),"rectified_residual":difference(ar,br,roi=(8,8,size[0]-8,size[1]-8)),"note":"Manual or prior observed anchors; residual is not independent tracking, semantic occlusion or perfect UV proof."}

def phone_clearance(boxes,safe,canvas):
    w,h=canvas;x,y,z,k=safe
    if not 0<=x<z<=w or not 0<=y<k<=h:raise ValueError("safe rectangle outside canvas")
    out=[]
    for entry in boxes:
        a,b,c,d=entry["box_px"]
        if not 0<=a<a+c<=w or not 0<=b<b+d<=h:raise ValueError("box outside canvas")
        margins=[a-x,b-y,z-(a+c),k-(b+d)]
        out.append({"label":entry["label"],"margins_ltrb_px":margins,"within_declared_safe":min(margins)>=0})
    return {"status":"REVIEW_CANDIDATES","safe_rect_px":safe,"canvas_px":canvas,"boxes":out,"note":"Declared review envelope only; not native UI overlay verification."}

def camera_metrics(im):
    deps();a=np.asarray(im.convert("L"),dtype=float)
    if min(a.shape)<3:raise ValueError("image too small")
    center=a[1:-1,1:-1];lap=a[:-2,1:-1]+a[2:,1:-1]+a[1:-1,:-2]+a[1:-1,2:]-4*center
    return {"mean_luma_0_255":round(float(a.mean()),6),"dark_fraction_le16":round(float((a<=16).mean()),6),"near_white_fraction_ge239":round(float((a>=239).mean()),6),"laplacian_variance":round(float(lap.var()),6),"status":"REVIEW_CANDIDATES","note":"Focus/exposure candidates only: texture, lighting, intentional blur and HDR affect these metrics. No universal pass thresholds."}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("plan",type=Path);p.add_argument("--out",type=Path,required=True);args=p.parse_args()
    plan=json.loads(args.plan.read_text());results=[]
    for item in plan:
        kind=item["kind"]
        if kind=="camera":
            path=Path(item["a"]);result=camera_metrics(get_image(path,item.get("a_frame")));result.update({"a_sha256":digest(path),"a_frame":item.get("a_frame")})
        elif kind=="clearance":
            result=phone_clearance(item["boxes"],item["safe_rect_px"],item["canvas_px"])
        else:
            files=[Path(item[k]) for k in ("a","b")]
            a,b=[get_image(f,item.get(k+"_frame")) for f,k in zip(files,("a","b"))]
            if kind=="planar":result=planar_pair(a,b,item["qa"],item["qb"],item.get("observed_all"))
            elif kind=="guard_roi":result={"status":"REVIEW_CANDIDATES",**difference(a,b,item["roi"],item.get("threshold",25)),"note":"Registered source-relative outside-board/foreground ROI only; visual and alignment review required."}
            else:raise ValueError("unknown check kind")
            result.update({"a_sha256":digest(files[0]),"b_sha256":digest(files[1]),"a_frame":item.get("a_frame"),"b_frame":item.get("b_frame")})
        results.append({"id":item["id"],"kind":kind,**result})
    with args.out.open("x") as f:json.dump({"scope":"private visual diagnostic only", "numpy_version":getattr(np,"__version__",None),"pillow_version":getattr(Image,"__version__",None),"plan_sha256":digest(args.plan),"results":results},f,indent=2);f.write("\n")
if __name__=="__main__":main()
