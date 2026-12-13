#!/usr/bin/env python3
"""BẢN84: deterministic, offline 3D editorial pilot. Python 3.10+, numpy, Pillow, ffmpeg."""
from pathlib import Path
import argparse
import json
import math
import shutil
import subprocess
import tempfile
import wave
from functools import lru_cache
from fractions import Fraction
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
CREAM, GOLD, LIGHT, MUTED = "#F6F0E4", "#FFBF30", "#D9E2EC", "#A9BBD0"
BRASS, NAVY, BLUE, STONE, WARM, DARK = (
    (.83,.53,.19), (.06,.14,.24), (.14,.25,.37), (.69,.72,.72), (.98,.64,.28), (.07,.09,.12)
)
SHOTS = (0, 5, 10.5, 17, 24)

def model(path):
    data = json.loads(path.read_text(encoding="utf-8"))
    for k in ("rooms","days","fixedVnd","contributionVnd"):
        if type(data.get(k)) is not int or data[k] <= 0:
            raise ValueError(f"{k} must be a positive integer")
    if data["illustrative"] is not True or data["seconds"] != 24 or data["fps"] != 30:
        raise ValueError("This pilot is locked to an illustrative 24 s / 30 fps storyboard")
    if not 1 <= data["rooms"] <= 30 or not 1 <= data["days"] <= 31 or data["fixedVnd"] > 999_000_000 or data["contributionVnd"] > 9_999_999:
        raise ValueError("Input exceeds the mobile typography bounds")
    cap = data["rooms"] * data["days"]
    needed = (data["fixedVnd"] + data["contributionVnd"] - 1) // data["contributionVnd"]
    return data | {"cap": cap, "needed": needed, "ratio": Fraction(needed, cap)}

def ease(x):
    x = min(1.,max(0.,x))
    return x*x*(3-2*x)

def rgb(x):
    return tuple(np.clip(np.round(x*255),0,255).astype('uint8'))

def ang(a):
    c,s=math.cos(a),math.sin(a)
    return np.array([[c,-s,0],[s,c,0],[0,0,1]])

class Mesh:
    def __init__(self):
        self.vertices, self.faces, self.paint, self.order = [], [], [], []
        self.layer = 0
    def face(self, ids, mat):
        self.faces.append(ids)
        self.paint.append(mat)
        self.order.append(self.layer)
    def prism(self, pts, bottom, top, mat, upper=None, transform=None):
        n=len(pts); off=len(self.vertices)
        vs=np.array([(x,y,z) for z in (bottom,top) for x,y in pts],dtype=float)
        if transform is not None:
            rot, origin=transform
            vs=vs@rot.T+origin
        self.vertices.extend(vs)
        self.face([off+k for k in range(n-1,-1,-1)], mat)
        # A radial fan reduces painter-sort occlusion from wide flat meter faces.
        if n>12:
            hub=len(self.vertices)
            self.vertices.append(vs[n:].mean(axis=0))
            for j in range(n):
                self.face([hub,off+n+j,off+n+(j+1)%n],upper or mat)
        else:
            self.face([off+n+k for k in range(n)], upper or mat)
        for j in range(n):
            k=(j+1)%n
            self.face([off+j,off+k,off+n+k,off+n+j],mat)
    def box(self,c, dims, mat, *, turns=0, cut=.035, top=None):
        x,y,z=c
        a,b,h=np.array(dims)/2
        d=min(cut,.45*a,.45*b)
        pts=[(-a+d,-b),(a-d,-b),(a,-b+d),(a,b-d),(a-d,b),(-a+d,b),(-a,b-d),(-a,-b+d)]
        self.prism(pts,-h,h,mat,top,(ang(turns),np.array([x,y,z])))
    def cylinder(self,c,r,h,mat,n=32,top=None):
        x,y,z=c
        pts=[(x+r*math.cos(a),y+r*math.sin(a)) for a in np.arange(n)*math.tau/n]
        self.prism(pts,z-h/2,z+h/2,mat,top)
    def ring(self,c,r,w,h,mat,a=0,b=math.tau,steps=40):
        x,y,z=c
        for i in range(steps):
            j=a+(b-a)*i/steps; k=a+(b-a)*(i+1)/steps
            pts=[(x+rr*math.cos(aa),y+rr*math.sin(aa)) for rr,aa in [(r-w,j),(r,j),(r,k),(r-w,k)]]
            self.prism(pts,z-h/2,z+h/2,mat)
    def line(self,a,b,z,width,mat):
        x,y=(np.array(a)+b)*.5
        dx,dy=np.array(b)-a
        self.box((x,y,z),(math.hypot(dx,dy),width,.04), mat, turns=math.atan2(dy,dx),cut=.02)

def render3d(im, mesh, eye, aim, zoom, center=(.48,.485)):
    verts=np.array(mesh.vertices)
    eye,aim=np.array(eye),np.array(aim)
    toward=aim-eye; toward=toward/np.linalg.norm(toward)
    right=np.cross(toward,(0,0,1)); right/=np.linalg.norm(right)
    up=np.cross(right,toward)
    delta=verts-eye
    depths=delta@toward
    persp=np.linalg.norm(aim-eye)/np.maximum(depths,.4)
    w,h=im.size; s=w*zoom
    xy=np.column_stack((center[0]*w+(delta@right)*s*persp,center[1]*h-(delta@up)*s*persp))
    polys=mesh.faces
    ids=np.array([ps[:3] for ps in polys])
    p,q,r=(verts[ids[:,i]] for i in range(3))
    normals=np.cross(q-p,r-p)
    normals/=np.maximum(.0000001,np.linalg.norm(normals,axis=1)[:,None])
    front=(normals*(eye-p)).sum(axis=1)>0
    key=np.array([-0.46,-0.56,0.69]); fill=np.array([.75,.40,.53]); warm=np.array([-.5,.8,.32])
    diff=np.maximum(0,normals@key)
    bounce=np.maximum(0,normals@fill)
    rim=np.maximum(0,normals@warm)
    mats=np.array(mesh.paint)
    tone=mats*(.34+.64*diff[:,None]+.28*bounce[:,None]) + rim[:,None] * np.array([.095,.068,.031])
    tone=np.clip((np.clip(tone,0,1))**.92,0,1)
    ds=[np.mean(depths[face]) for face in polys]
    draw=ImageDraw.Draw(im)
    for i in np.lexsort((-np.array(ds),np.array(mesh.order))):
        if front[i]:
            pts=[tuple(xy[v]) for v in polys[i]]
            draw.polygon(pts,fill=rgb(tone[i]))

def building(m,x,y,w,d,n,flo=.57, offset=0, light=True):
    for k in range(n):
        z=.17+flo*(k+.5)+offset*(k+1)
        m.box((x,y,z),(w,d,flo*.91),STONE if k%3 else (.59,.64,.67),cut=.035)
        m.box((x,y,z+flo*.46),(w+.07,d+.07,.055),NAVY,cut=.025)
        for j in (-1,0,1):
            px=x+j*w*.27
            m.box((px,y-d/2-.013,z),(w*.20,.036,flo*.63),NAVY,cut=.007)
            m.box((px,y-d/2-.038,z),(w*.13,.022,flo*.45),WARM if light and (j+k)%4!=1 else BLUE,cut=.005)
            m.box((px,y-d/2-.054,z),(.024,.015,flo*.47),NAVY,cut=.003)
        for j in (-1,1):
            py=y+j*d*.24
            m.box((x+w/2+.016,py,z),(.03,d*.29,flo*.55),BLUE,cut=.007)
            if light and (j+k)%3==0:
                m.box((x+w/2+.036,py,z),(.02,d*.19,flo*.39),WARM,cut=.004)
    z=.165+flo*n+offset*n
    m.box((x,y,z+.055),(w+.11,d+.11,.14),NAVY)
    m.box((x+.12,y+.08,z+.19),(w*.55,d*.58,.16),BLUE,cut=.02)
    for j in (-1,0,1):
        m.box((x+.12+j*w*.1,y+.08,z+.277),(.043,d*.42,.015),BRASS,cut=.004)

def block(m,x,y,z,w,d,h):
    m.box((x,y,z),(w,d,h),BLUE,cut=.14)
    m.box((x,y,z+h*.50),(w*1.008,d*1.008,.045),BRASS,cut=.14)
    m.box((x,y,z+h*.58),(w*.986,d*.986,.07),NAVY,cut=.13)

def keyprop(m, z, rot=0):
    mat=BRASS
    # Uniquely BẢN84: rounded key head, matte dark insert and gold blade.
    def pos(x,y,z): return tuple(ang(rot)@np.array([x,y,z]))
    m.ring(pos(-.77,0,z),.54,.17,.14,mat,steps=32)
    def bar(x,y,ww,hh):
        m.box(pos(x,y,z),(ww,hh,.14),mat,turns=rot,cut=.045)
    bar(.15,0,1,.245); bar(.82,0,.45,.245)
    bar(.65,-.18,.18,.30);bar(.99,-.12,.16,.26)
    m.box(pos(.38,.02,z+.079),(.67,.045,.018),(.96,.73,.34),turns=rot,cut=.01)

def meshshot(i, lt, r):
    t=ease(lt/(SHOTS[i+1]-SHOTS[i]))
    m=Mesh()
    if i==0:
        block(m,0,0,0,3.92,2.85,.29)
        for j in range(9):
            m.box((-1.43+j*.35,-1.02,.18),(.12,.11,.014),BRASS,cut=.015)
        building(m,-.86,.04,1.26,1.16,4,.55)
        building(m,.54,.27,1.36,1.48,6,.47)
        building(m,1.35,-.64,.94,.94,2,.56)
        eye=(5.0-2.9*t,-7.4-.5*t,4.7+.4*t);aim=(0,0,1.45)
        return m,eye,aim,.168+.016*t,(.48,.502)
    if i==1:
        block(m,0,0,0,3.7,2.63,.27)
        building(m,-.58,.32,1.71,1.28,3,.50,.17*ease((lt-.15)/1.35))
        z=.43+1.22*ease((lt-.15)/1.4)+.12*math.sin(t*math.pi)
        # Pedestal connects ownership layer and operations to a different object.
        m.cylinder((.95,-.53,.27),.69,.25,BLUE,top=NAVY)
        m.cylinder((.95,-.53,.405),.70,.038,BRASS)
        k=Mesh();keyprop(k,z,-.33+.26*t)
        off=len(m.vertices)
        m.vertices.extend([v+np.array([.87,-.62,0]) for v in k.vertices])
        m.faces.extend([[a+off for a in f] for f in k.faces]);m.paint.extend(k.paint);m.order.extend(k.order)
        return m,(4.15-1.5*t,-7.6,6.8-.7*t),(0,0,1.05),.19,(.48,.485)
    if i==2:
        block(m,0,0,0,3.64,2.64,.28)
        # Thirty segments illustrate days; the caption supplies actual room-night totals.
        for n in range(30):
            col=n%6;row=n//6
            x=(col-2.5)*.51;y=(row-2)*.42
            pulse=ease((lt-.45-n*.050)/.62)
            m.box((x,y,.22+.17*pulse),(.415,.31,.15+.34*pulse),BRASS if pulse>.52 else BLUE,cut=.055)
            m.box((x,y,.32+.34*pulse),(.21,.052,.027),WARM if pulse>.52 else STONE,cut=.012)
        return m,(3.3-1.9*t,-4.9,8.2),(0,0,.24),.204,(.48,.483)
    lim=min(1,float(r))
    arc=lim*ease((lt-.25)/2.08)
    block(m,0,0,0,3.5,3.2,.25)
    for (x,y) in [(-1.40,-1.23),(1.40,-1.23),(-1.40,1.23),(1.40,1.23)]:
        m.cylinder((x,y,.18),.055,.039,BRASS,n=14)
    m.cylinder((0,0,.24),1.31,.29,NAVY,n=48,top=BLUE)
    m.layer=1
    m.ring((0,0,.41),1.34,.078,.085,BRASS,steps=48)
    m.ring((0,0,.405),1.16,.11,.076,(.10,.17,.25),a=-math.pi*.23,b=math.pi*1.23,steps=38)
    m.layer=2
    if arc>.005:
        m.ring((0,0,.43),1.16,.16,.077,BRASS,a=math.pi*1.23-arc*math.pi*1.46,b=math.pi*1.23,steps=max(3,int(arc*36)))
    for j in range(21):
        a=math.pi*(1.23-j*1.46/20)
        dx,dy=math.cos(a),math.sin(a)
        m.line((.78*dx,.78*dy),(.92*dx,.92*dy),.414,.024 if j%5 else .05,STONE)
    m.layer=3
    a=math.pi*(1.23-arc*1.46)
    m.line((0,0),(.76*math.cos(a),.76*math.sin(a)),.525,.074,WARM)
    m.cylinder((0,0,.52),.118,.11,BRASS,top=WARM,n=24)
    return m,(3.25-1.7*t,-5.25,7.38),(0,0,.30),.199,(.48,.495)

@lru_cache(maxsize=8)
def background(w,h,i):
    x=(np.arange(w,dtype=np.float32)[None,:]-w*.37)/w
    y=(np.arange(h,dtype=np.float32)[:,None]-h*.43)/h
    rr=np.exp(-4.6*(x*x+2.4*y*y))
    amber=np.exp(-19*((x+.18)**2+4*(y-.12)**2))
    shade=np.exp(-14*((x-.12)**2+18*(y-.17)**2))
    grain=np.random.default_rng(84+i).uniform(-1,1,(h,w))
    img=np.zeros((h,w,3),dtype=np.uint8)
    for c,(base,light,amb,sh) in enumerate([(6,16,12,9),(15,28,8,13),(30,40,0,21)]):
        img[:,:,c]=np.clip(base+rr*light+amber*amb-shade*sh+grain*.75,0,255)
    return Image.fromarray(img)

@lru_cache(maxsize=96)
def font(px,bold):
    # Repository does not bundle typefaces. Noto Sans supports Vietnamese.
    options = ["BeVietnamPro-Bold.ttf" if bold else "BeVietnamPro-Regular.ttf",
               "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf",
               "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"]
    for name in options:
        try:
            return ImageFont.truetype(name,px)
        except OSError:
            continue
    raise RuntimeError("Install Be Vietnam Pro or Noto Sans (Vietnamese) before rendering")

def fmt(n):
    return f"{n:,}".replace(",", ".")

def million(n):
    if n%1_000_000==0: return f"{fmt(n//1_000_000)} triệu"
    return f"{fmt(n)}đ"

def storyboard(data):
    return [
      ("01  /  CÂU HỎI",["Không mua nhà.","Vẫn mở khách sạn?"],"Thuê mặt bằng để vận hành lưu trú","MÔ HÌNH MINH HỌA  /  KHÔNG PHẢI M VILLAGE"),
      ("02  /  MÔ HÌNH",["Thuê nhà.","Bán đêm phòng."],"Vẫn phải trả tiền thuê và đầu tư sửa sang.","MẶT BẰNG  •  CẢI TẠO  •  VẬN HÀNH"),
      ("03  /  PHÉP TÍNH",[f"{fmt(data['cap'])} đêm phòng", "có thể bán"],f"{data['rooms']} phòng × {data['days']} đêm trong tháng","MỖI ĐÊM BÁN ĐƯỢC = 1 ĐÊM PHÒNG"),
      ("04  /  ĐIỂM HÒA VỐN",["Cần đạt", f"{float(data['ratio'])*100:.1f}".removesuffix(".0").replace(".",",")+"% công suất"],f"{fmt(data['needed'])} / {fmt(data['cap'])} đêm phòng", "VÍ DỤ GIẢ ĐỊNH  •  KHÔNG PHẢI DỰ BÁO"),
    ]

def mainframe(size,i,lt,data,logo,caption):
    w,h=size; k=w/720
    art=background(w,h,i).copy()
    mesh,eye,aim,zoom,center=meshshot(i,lt,data['ratio'])
    render3d(art,mesh,eye,aim,zoom,center)
    d=ImageDraw.Draw(art)
    spec, head, desc, foot=caption[i]
    colx=58*k
    def tx(value,x,y,n,col=CREAM,b=True,limit=550):
        f=font(round(n*k),b)
        while d.textlength(value,font=f)>limit*k and n>14:
            n-=1;f=font(max(1,round(n*k)),b)
        d.text((round(x),round(y*k)),value,font=f,fill=col,anchor="lt")
    def rule(y,l,col):
        d.line((colx,y*k,(58+l)*k,y*k),fill=col,width=max(1,round(k)))
    if logo:
        art.paste(logo,(round(colx),round(103*k)),logo)
        tx("BẢN84  STUDIO",colx+68*k,116,19,CREAM)
        tx("KINH DOANH  /  MÔ HÌNH",colx+68*k,143,13,MUTED)
    else:
        tx("BẢN84  STUDIO",colx,110,22,GOLD)
        tx("KINH DOANH  /  MÔ HÌNH",colx,142,14,MUTED)
    rule(181,557,"#30475F")
    tx(spec,colx,211,18,GOLD)
    rise=11*(1-ease(lt/.55))
    for j,line in enumerate(head):
        tx(line,colx,250+rise+65*j,60 if i!=3 else 66,GOLD if j else CREAM,limit=545)
    # Keep native overlays clear of typical short-video controls.
    rule(941,52,GOLD)
    if i==3:
        pct=ease((lt-.2)/2.18)
        raw=f"{million(data['fixedVnd'])} ÷ {fmt(data['contributionVnd'])}đ = {fmt(data['needed'])} đêm"
        tx(raw,colx,966,37,CREAM,limit=545)
        tx("Cố định/tháng ÷ Phần còn lại mỗi đêm bán",colx,1012,20,MUTED,False)
        tx(f"{desc} khả dụng",colx,1062,34,GOLD,limit=545)
        d.rounded_rectangle((colx,1117*k,(58+530)*k,1125*k),radius=3*k,fill="#294057")
        fill=530*min(1,float(data['ratio']))*pct
        if fill>5:
            d.rounded_rectangle((colx,1117*k,(58+fill)*k,1125*k),radius=3*k,fill=GOLD)
    else:
        tx(desc,colx,971,28,CREAM,True,limit=540)
        if i==1:
            tx("Không mua tòa nhà; rủi ro phòng trống vẫn còn.",colx,1018,19,MUTED,False)
        elif i==2:
            tx("Công suất tối đa nếu phòng nào cũng bán được.",colx,1018,19,MUTED,False)
        else:
            tx("Nhìn cách một khoản tiền thuê biến thành bài toán lấp phòng.",colx,1018,18,MUTED,False)
    tx(foot,colx,1169,14,MUTED)
    for q in range(4):
        d.rectangle((colx+q*39*k,1200*k,colx+(q*39+30)*k,1203*k),fill=GOLD if i==q else "#334B62")
    return art

def sfx(path,duration):
    sr=48000
    t=np.arange(duration*sr,dtype=np.float64)/sr
    # Original, synthesized score and mechanical ticks. No licensed track or third-party clip audio.
    low=sum(np.sin(math.tau*hz*t+np.sin(t*.21+j)*.13)*w for j,(hz,w) in enumerate([(55,.065),(82.4069,.032),(110,.020),(164.8138,.012)]))
    low *= (.63+.14*np.sin(math.tau*t/4.8))
    clicks=np.zeros_like(t)
    rng=np.random.default_rng(84)
    for j,x in enumerate([.15,1.31,4.95,5.6,6.3,10.45,11.,11.26,11.5,11.76,12.,12.27,13.,16.95,17.38,17.74,18.1,18.47,19.17]):
        st=int(x*sr); n=int(.22*sr); u=np.arange(n)/sr
        clicks[st:st+n]+=(.075*np.sin((3500+(j%4)*220)*u)*np.exp(-u*57)+rng.normal(0,.026,n)*np.exp(-u*130))
    y=(low+clicks)*np.minimum(1,t/.24)*np.minimum(1,(duration-t)/.7)
    track=np.column_stack((y,np.roll(y,13)))*32767
    with wave.open(str(path),'wb') as fd:
        fd.setparams((2,2,sr,0,'NONE','not compressed'))
        fd.writeframes(track.astype('<i2').tobytes())

def encode(data,args):
    w,h=args.width,args.width*16//9
    if w%2 or h%2 or w*16!=h*9:
        raise SystemExit("--width must give exact even 9:16 (try 720 or 1080)")
    out=args.output.resolve();out.parent.mkdir(parents=True,exist_ok=True)
    captions=storyboard(data)
    brand=None
    if args.logo:
        brand=Image.open(args.logo).convert('RGBA')
        brand.thumbnail((round(w*.075),round(w*.075)),Image.Resampling.LANCZOS)
    def frame(t):
        i=max(j for j,s in enumerate(SHOTS[:-1]) if s<=t)
        lt=t-SHOTS[i]
        a=mainframe((w,h),i,lt,data,brand,captions)
        if i and lt<.24:
            prev=mainframe((w,h),i-1,SHOTS[i]-SHOTS[i-1]-.001,data,brand,captions)
            a=Image.blend(prev,a,ease(lt/.24))
        return a
    if args.stills:
        out.mkdir(parents=True,exist_ok=True)
        for i,t in enumerate((2.9,8.15,14.8,21.65),1):
            frame(t).save(out/f'shot-{i}.png')
        return
    with tempfile.TemporaryDirectory() as tmp:
        audio=Path(tmp)/"audio.wav"
        sfx(audio,data["seconds"])
        cmd=[args.ffmpeg,'-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{w}x{h}',
             '-r',str(data['fps']),'-i','-','-i',str(audio),'-map','0:v:0','-map','1:a:0','-c:v','libx264','-threads','4',
             '-preset','fast','-crf','19','-pix_fmt','yuv420p','-c:a','aac','-b:a','128k','-movflags','+faststart',
             '-metadata','title=BẢN84 | Thuê nhà để vận hành lưu trú','-metadata','comment=Ví dụ minh họa; số liệu giả định.',str(out)]
        # Write atomically: don't leave a partial output if render/ffmpeg stops.
        partial=out.with_name(out.stem+'.partial'+out.suffix)
        cmd[-1]=str(partial)
        try:
            with subprocess.Popen(cmd,stdin=subprocess.PIPE) as p:
                assert p.stdin is not None
                for j in range(data["seconds"]*data["fps"]):
                    p.stdin.write(frame(j/data['fps']).tobytes())
                    if j%150==0: print(f'{j}/{data["seconds"]*data["fps"]}',flush=True)
                p.stdin.close()
                if p.wait()!=0: raise RuntimeError("FFmpeg could not encode the clip")
            partial.replace(out)
        finally:
            partial.unlink(missing_ok=True)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--brief',type=Path,default=ROOT/'pilot.json')
    ap.add_argument('--output',type=Path,required=True)
    ap.add_argument('--logo',type=Path)
    ap.add_argument('--width',type=int,default=720)
    ap.add_argument('--ffmpeg',default=shutil.which('ffmpeg') or 'ffmpeg')
    ap.add_argument('--stills',action='store_true')
    args=ap.parse_args()
    encode(model(args.brief),args)
if __name__=='__main__':
    main()
