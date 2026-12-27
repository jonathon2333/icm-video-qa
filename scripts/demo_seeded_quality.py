#!/usr/bin/env python3
"""Generate controlled QA fixtures from qualified CC0 camera footage or synthetic animation.
No editing of owner media, no download, no publishing. Output must be a fresh directory.
"""
import argparse,hashlib,json,math,subprocess
from pathlib import Path
from detectors import digest
from visual_continuity import camera_metrics,difference,deps,np,Image

WIDTH,HEIGHT,FPS,COUNT=640,360,12,72
SOURCE_SHA256="10e8a00c1599ab3a97af282da67e2ba7a7cbd0740914e3d8ba5b7c407f3a573b"
SEEDS={"blur":(12,24),"dark":(24,36),"crop":(36,48),"freeze":(48,66)}
THRESHOLDS={"blur_laplacian_ratio_below":.30,"dark_luma_ratio_below":.65,"crop_reference_mae_above":12.0,"freeze_consecutive_equal_frame":True}

def command(args,**kw):
    return subprocess.run(args,capture_output=True,check=True,timeout=300,**kw)

def camera_input(path):
    if digest(path)!=SOURCE_SHA256:raise ValueError("HOLD: source does not match qualified CC0 camera file")
    meta=json.loads(command(["ffprobe","-v","error","-show_streams","-show_format","-of","json",str(path)]).stdout)
    if len(meta["streams"])!=1 or meta["streams"][0]["codec_type"]!="video":raise ValueError("HOLD: expected exactly one silent video stream")
    raw=command(["ffmpeg","-v","error","-xerror","-i",str(path),"-map","0:v:0","-an","-vf",f"fps={FPS},scale={WIDTH}:{HEIGHT}:flags=lanczos","-frames:v",str(COUNT),"-pix_fmt","rgb24","-f","rawvideo","-"]).stdout
    arr=np.frombuffer(raw,np.uint8)
    if arr.size!=COUNT*WIDTH*HEIGHT*3:raise RuntimeError("unexpected frame count")
    return arr.reshape(COUNT,HEIGHT,WIDTH,3).copy()

def animation_input():
    from PIL import ImageDraw
    frames=[]
    for i in range(COUNT):
        im=Image.new("RGB",(WIDTH,HEIGHT),"#123243");d=ImageDraw.Draw(im)
        x=32+i*3;d.rectangle((x,46,x+310,272),fill="#31584a",outline="#efc56a",width=4)
        d.text((x+25,86),"FICTIONAL BOARD",fill="white");d.text((x+25,130),"Fixed text on moving surface",fill="white")
        for j in range(12):d.rectangle((x+25+j*22,177,x+35+j*22,222),fill=("#f0c770" if j%2==0 else "#eaeaea"))
        frames.append(np.asarray(im).copy())
    return np.stack(frames)

def active(i):
    return next((kind for kind,(a,b) in SEEDS.items() if a<=i<b),"control")

def make_seeds(frames):
    from PIL import ImageFilter,ImageEnhance
    result=frames.copy()
    for i,x in enumerate(frames):
        kind=active(i);im=Image.fromarray(x)
        if kind=="blur":result[i]=np.asarray(im.filter(ImageFilter.GaussianBlur(4.0)))
        elif kind=="dark":result[i]=np.asarray(ImageEnhance.Brightness(im).enhance(.35))
        elif kind=="crop":result[i]=np.asarray(im.crop((80,45,560,315)).resize((WIDTH,HEIGHT),Image.Resampling.BICUBIC))
        elif kind=="freeze":result[i]=frames[SEEDS["freeze"][0]]
    return result

def encode(path,frames):
    command(["ffmpeg","-v","error","-f","rawvideo","-pixel_format","rgb24","-video_size",f"{WIDTH}x{HEIGHT}","-framerate",str(FPS),"-i","-","-an","-c:v","ffv1","-pix_fmt","bgr0","-threads","1",str(path)],input=frames.tobytes())

def decode(path):
    raw=command(["ffmpeg","-v","error","-xerror","-i",str(path),"-map","0:v:0","-pix_fmt","rgb24","-f","rawvideo","-"]).stdout
    return np.frombuffer(raw,np.uint8).reshape(-1,HEIGHT,WIDTH,3)

def evaluate(base,seed,restored):
    if any(x.shape!=(COUNT,HEIGHT,WIDTH,3) for x in (base,seed,restored)):raise ValueError("expected exact matched fixture geometry")
    if not np.array_equal(base,restored):raise RuntimeError("restored fixture is not exact decoded reference")
    rows=[]
    for i,(a,b) in enumerate(zip(base,seed)):
        A=camera_metrics(Image.fromarray(a));B=camera_metrics(Image.fromarray(b));dif=difference(Image.fromarray(a),Image.fromarray(b))
        lr=B["laplacian_variance"]/max(A["laplacian_variance"],1e-9);dr=B["mean_luma_0_255"]/max(A["mean_luma_0_255"],1e-9);mae=dif["mean_absolute_rgb_0_255"]
        # The crop flag is reference-difference triage, not a general crop classifier.
        hits={"blur":lr<THRESHOLDS["blur_laplacian_ratio_below"],"dark":dr<THRESHOLDS["dark_luma_ratio_below"],"crop":mae>THRESHOLDS["crop_reference_mae_above"],"freeze":i>0 and np.array_equal(seed[i],seed[i-1]) and not np.array_equal(base[i],base[i-1])}
        rows.append({"frame":i,"timestamp_s":i/FPS,"ground_truth":active(i),"laplacian_ratio":round(lr,6),"luma_ratio":round(dr,6),"reference_mae":mae,"candidates":hits})
    summary={}
    for kind,(lo,hi) in SEEDS.items():
        inside=rows[lo:hi];outside=[r for r in rows if r["ground_truth"]!=kind];controls=[r for r in rows if r["ground_truth"]=="control"]
        summary[kind]={"seed_frames":hi-lo,"hits_in_seed_span":sum(r["candidates"][kind] for r in inside),"hits_outside_seed_span":sum(r["candidates"][kind] for r in outside),"hits_in_control_span":sum(r["candidates"][kind] for r in controls)}
    return {"summary":summary,"thresholds":THRESHOLDS,"rows":rows,"restored_reference_exact_decoded_frames":COUNT,"status":"HOLD","note":"Deliberately seeded matched-reference tests, not blind defect detection or production correction. Cross-flags and first freeze onset are expected limitations. Human review remains required."}

def make_review(path,base,seed,lane):
    from PIL import ImageDraw,ImageFont
    fontfile=Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")
    if not fontfile.is_file():raise RuntimeError("optional review font missing")
    font=ImageFont.truetype(str(fontfile),22);small=ImageFont.truetype(str(fontfile),14)
    frames=[]
    for i,(a,b) in enumerate(zip(base,seed)):
        im=Image.new("RGB",(1280,440),"#13222b");d=ImageDraw.Draw(im);d.text((18,8),f"SEEDED QA TEST  |  {active(i).upper()}",font=font,fill="white");d.text((658,8),"REFERENCE / RESTORED DEMO",font=font,fill="white")
        im.paste(Image.fromarray(b),(0,42));im.paste(Image.fromarray(a),(640,42))
        label="Camera: Tom Hannen, CC0 1.0 / Wikimedia Commons; deliberate local test alterations." if lane=="camera" else "Synthetic animation fixture; deliberate local test alterations."
        d.text((18,416),label,font=small,fill="#e9e9e9");frames.append(np.asarray(im))
    command(["ffmpeg","-v","error","-f","rawvideo","-pixel_format","rgb24","-video_size","1280x440","-framerate",str(FPS),"-i","-","-c:v","libx264","-preset","veryfast","-crf","22","-pix_fmt","yuv420p","-an","-movflags","+faststart",str(path)],input=np.stack(frames).tobytes())

def build(out,lane,source=None,review=False):
    deps();out.mkdir(parents=True,exist_ok=False)
    if lane=="camera":base=camera_input(source)
    elif lane=="animation":base=animation_input()
    else:raise ValueError("unsupported lane")
    seed=make_seeds(base);restored=base.copy()
    for key,data in (("baseline",base),("seeded",seed),("restored",restored)):encode(out/(key+".mkv"),data)
    actual=[decode(out/(k+".mkv")) for k in ("baseline","seeded","restored")]
    report=evaluate(*actual);report.update({"lane":lane,"source_sha256":digest(source) if source else None,"seed_spans_half_open_frames":SEEDS,"width":WIDTH,"height":HEIGHT,"fps":FPS,"tool_versions":{"numpy":np.__version__,"pillow":Image.__version__,"ffmpeg":command(["ffmpeg","-version"]).stdout.decode().splitlines()[0]},"artifact_sha256":{k:digest(out/(k+".mkv")) for k in ("baseline","seeded","restored")}})
    (out/"report.json").write_text(json.dumps(report,indent=2)+"\n")
    if review:make_review(out/"review.mp4",actual[0],actual[1],lane)
    return report

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--lane",choices=["camera","animation"],required=True);p.add_argument("--source",type=Path);p.add_argument("--out",type=Path,required=True);p.add_argument("--review",action="store_true");a=p.parse_args()
    if (a.lane=="camera") != bool(a.source):p.error("camera lane requires qualified source, animation must omit source")
    r=build(a.out,a.lane,a.source,a.review);print(json.dumps({"lane":r["lane"],"summary":r["summary"],"status":r["status"]},indent=2))
if __name__=="__main__":main()
