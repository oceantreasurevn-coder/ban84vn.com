"""Cut / grade / typography / original sound design for BẢN84 Studio's cinema pilot."""
import argparse, bisect, math, os, subprocess, tempfile, wave
from functools import lru_cache
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps
from facts import load, vnd, millions, percent

HERE=Path(__file__).resolve().parent
S=(0.,6.,11.5,17.,24.)
D=24.; FPS=30
BEAT=(5.90,11.43,16.95)
TR=(.53,.53,.53)
ACC=("#FFD18A","#FFAC9F","#9AF8E4","#FFD68D")
PAPER="#FAF2E4"; LIGHT="#DBE2EA"
SAFE_R=.85
SFX_MOODS=((55.,82.4069,110.),(51.9131,77.7817,123.47),(46.25,69.2957,110.),(55.,82.4069,130.8127))
EX=load()
def script(ex):return [
 ("KINH DOANH  /  LƯU TRÚ",["Không mua nhà.","Vẫn mở khách sạn?"],"Một mô hình kinh doanh nhìn từ bên trong.","ĐIỂM HÒA VỐN   /   TẬP 01"),
 ("01  /  MÔ HÌNH",["Thuê mặt bằng.","Bán đêm phòng."],"Vẫn phải trả tiền thuê, cải tạo và vận hành.","CHI PHÍ CỐ ĐỊNH VẪN CÒN"),
 ("02  /  CÔNG SUẤT",[vnd(ex.capacity),"đêm phòng khả dụng"],f"{ex.rooms} phòng × {ex.days} đêm","GIẢ SỬ TẤT CẢ PHÒNG ĐỀU CÓ THỂ BÁN"),
 ("03  /  ĐIỂM HÒA VỐN",[percent(ex.ratio),"công suất để hòa vốn" if ex.ratio<=1 else "vượt công suất khả dụng"],f"{vnd(ex.needed)} / {vnd(ex.capacity)} đêm phòng","SỐ LIỆU GIẢ ĐỊNH • HÒA VỐN VẬN HÀNH")
]
def sat(x):return max(0.,min(1.,x))
def ease(x):
    x=sat(x);return x*x*(3-2*x)
def out(x):return 1-(1-sat(x))**3
def fitlogo(path,width):
    if not path:return None
    raw=Image.open(path).convert('RGBA')
    return ImageOps.contain(raw,(width,width),Image.Resampling.LANCZOS)
@lru_cache(maxsize=120)
def font(p,bold=False):
    for s in (("BeVietnamPro-Bold.ttf","/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf","DejaVuSans-Bold.ttf") if bold else
              ("BeVietnamPro-Regular.ttf","/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf","DejaVuSans.ttf")):
      try:return ImageFont.truetype(s,p)
      except OSError:continue
    raise RuntimeError("Install a Vietnamese-capable font (Noto Sans or Be Vietnam Pro)")
def label_size(t,sz,bold,k,maxw):
    while sz>12:
      f=font(max(1,round(sz*k)),bold)
      if f.getlength(t)<=maxw*k:return f
      sz-=1
    return font(max(1,round(sz*k)),bold)
@lru_cache(maxsize=8)
def axes(w,h):
    a=(np.arange(w,dtype=np.float32)[None,:]+.5)/w
    b=(np.arange(h,dtype=np.float32)[:,None]+.5)/h
    return a,b
@lru_cache(maxsize=8)
def mats(w,h):
    x,y=axes(w,h)
    e=(np.abs(x-.5)**2*1.64+np.abs(y-.50)**2*.44)
    vign=np.clip(1.014-e*.45,.76,1.)
    # Two separate gradients retain the floor and keep the upper blue sky from entering title legibility.
    bands=(.70*np.clip((.36-y)/.36,0,1)**1.65 + .68*np.clip((y-.66)/.34,0,1)**1.72)
    bgy=np.array([6,8,16],dtype=np.float32)
    m=(1-bands)*vign
    return m[:,:,None],(bands[:,:,None]*bgy)
def grade(rgb,i,output,denoise=False):
    if denoise:
      # Low-sample CPU preview: suppress chatter in the stage/floor;
      # keep window mullions, machining edges and dial ticks crisp.
      med=rgb.filter(ImageFilter.MedianFilter(3))
      soft=Image.blend(med,med.filter(ImageFilter.GaussianBlur(2.0)),.86)
      edge=med.convert('L').filter(ImageFilter.GaussianBlur(.55)).filter(ImageFilter.FIND_EDGES)
      edge=edge.point(lambda v:max(0,min(255,(v-11)*12)))
      rgb=Image.composite(Image.blend(med,rgb,.62),soft,edge)
    rgb=rgb.resize(output,Image.Resampling.LANCZOS)
    w,h=output
    ml,bg=mats(w,h)
    a=np.asarray(rgb,dtype=np.float32)
    mask=np.clip((a.max(axis=2)-157)*1.6,0,143).astype(np.uint8)
    halo=np.asarray(Image.fromarray(mask).resize((w//4,h//4),Image.Resampling.BILINEAR).filter(ImageFilter.GaussianBlur(5)).resize(output,Image.Resampling.BILINEAR),dtype=np.float32)
    smoky=np.array([[.74,1.01,1.40],[1.30,.73,1.03],[.78,1.32,1.16],[1.14,.83,1.43]],dtype=np.float32)[i]
    arr=a*ml + bg + (.13*halo[:,:,None])*smoky
    return Image.fromarray(np.clip(arr,0,255).astype(np.uint8),'RGB')
def zoom(img,z,dx=0.,dy=0.):
    w,h=img.size;cx=w*(.5+dx);cy=h*(.5+dy)
    aw=(w/2)/z;ah=(h/2)/z
    x=min(max(cx-aw,0),w-2*aw);y=min(max(cy-ah,0),h-2*ah)
    return img.transform((w,h),Image.Transform.EXTENT,(x,y,x+aw*2,y+ah*2),resample=Image.Resampling.BICUBIC)
def bridge(old,new,cut,u):
    if u<=0:return old
    if u>=1:return new
    v=ease(u);w,h=old.size;x,y=axes(w,h); pulse=math.sin(math.pi*u);di=1 if cut!=2 else -1
    if cut==1:
      # The brass key bow motivates this soft circular match into the top-down teal board.
      d=np.sqrt(((x-.48)*.79)**2+(y-.492)**2); r=1.16*v-.09
      mask=np.clip(.5+(r-d)/.065,0,1)
      ridge=np.exp(-((r-d)/.018)**2)
      old=zoom(old,1+.10*pulse,(.49-.5)*pulse,0)
      new=zoom(new,1+.09*(1-u),0,.014*(1-u))
      edge=(143,210,187)
    else:
      # Practical-light/foreground occlusion followed by a quick deceleration of the incoming dolly.
      a=(x if di>0 else 1-x)+(.20 if cut==0 else -.26)*(y-.5)
      q=1.37*v-.20
      mask=np.clip(.5+(q-a)/.104,0,1)
      ridge=np.exp(-((q-a)/.034)**2)
      old=zoom(old,1+.20*pulse,.08*pulse*di,-.027*pulse)
      new=zoom(new,1+.16*(1-u),-.057*(1-u)*di,.018*(1-u))
      edge=(221,140,106) if cut==0 else (190,152,223)
    panel=Image.composite(new,old,Image.fromarray((mask*255).astype(np.uint8),'L'))
    flash=Image.fromarray(np.uint8(np.clip(ridge*pulse*77,0,255)),'L')
    if cut!=1 and .25<u<.72:
      panel=Image.blend(panel,panel.filter(ImageFilter.GaussianBlur(2.8*pulse)),.49)
    return Image.composite(Image.new('RGB',panel.size,edge),panel,flash)

def type_layer(img,i,t,logo,cutalpha=1.):
    w,h=img.size;k=w/720; alpha=lambda o: int(255*sat(o)*cutalpha)
    lyr=Image.new('RGBA',(w,h)); d=ImageDraw.Draw(lyr)
    a=ACC[i]
    running=out(t/.50);lift=12*(1-running)
    def xy(x,y):return (round(x*k),round(y*k))
    def text(t,x,y,sz,fill=PAPER,bold=True,maxw=548,opacity=1):
      f=label_size(t,sz,bold,k,maxw)
      d.text(xy(x,y),t,font=f,fill=fill+f'{alpha(opacity):02x}',anchor='lt',stroke_width=0)
    def line(x,y,x2,y2,fill,op=1,width=1):
      d.line((xy(x,y),xy(x2,y2)),fill=fill+f'{alpha(op):02x}',width=max(1,round(width*k)))
    def tracking(s,x,y,size,scale,fill=a,op=1):
      f=font(max(1,round(size*k)),True);nx=x*k;ny=y*k
      for m in s:
       d.text((nx,ny),m,font=f,fill=fill+f'{alpha(op):02x}',anchor='lt')
       nx+=f.getlength(m)+scale*k
    if logo:
      mark=logo.copy()
      if cutalpha<.99:mark.putalpha(mark.getchannel('A').point(lambda p:int(p*cutalpha)))
      lyr.alpha_composite(mark,xy(52,96))
      tracking("BẢN84 STUDIO",113,105,17,1.52,PAPER)
      tracking("PHIM GIẢI THÍCH",114,131,10,1.53,LIGHT,.87)
    else:
      tracking("BẢN84 STUDIO",54,112,18,1.7,PAPER)
    line(53,169,607,169,PAPER,.21)
    colx=54;spec,head,sub,tail=script(EX)[i]
    tracking(spec,colx,202+lift,15,1.30,a,running)
    if i<2:
      text(head[0],colx,240+lift,53,PAPER,opacity=running)
      text(head[1],colx,300+lift,53,a,opacity=running)
    elif i==2:
      n=out((t-.15)/.85)
      text(head[0],colx,231+17*(1-n),98,a,opacity=n)
      text(head[1],colx,337+5*(1-n),37,PAPER,opacity=n)
    else:
      n=out((t-1.79)/.83)
      if n<.999:text("Điểm hòa vốn",colx,259,52,PAPER,opacity=(1-n)*running)
      text(head[0],colx,222+17*(1-n),107,a,opacity=n)
      text(head[1],colx,339+5*(1-n),34,PAPER,opacity=n)
    lx=53
    foot=out((t-.25 if i<3 else t-1.50)/.62)
    ornament=foot*(1 if cutalpha>.99 else cutalpha)
    line(lx,936,lx+65*ornament,936,a,.97*foot,2)
    if i==3:
      op="=" if EX.fixed % EX.contribution == 0 else "; cần"
      text(f"{millions(EX.fixed)} ÷ {vnd(EX.contribution)}đ {op} {vnd(EX.needed)} đêm",lx,967,34,PAPER,maxw=544,opacity=foot)
      text(sub,lx,1020,31,a,opacity=foot)
    elif i==2:
      text(sub,lx,979,39,PAPER,opacity=foot)
      text("Mỗi lượt bán một phòng trong một đêm.",lx,1036,21,LIGHT,False,opacity=foot)
    else:
      text(sub,lx,979,28,PAPER,opacity=foot)
    tracking(tail,lx,1123,12.5,1.05,LIGHT,.72*foot)
    for j in range(4):
      line(lx+j*30,1166,lx+j*30+21,1166,a if i==j else PAPER,1. if i==j else .26,3)
    return Image.alpha_composite(img.convert('RGBA'),lyr).convert('RGB')

def sfx(path):
    sr=48000; t=np.arange(round(D*sr))/sr; rng=np.random.default_rng(104)
    arr=np.zeros((len(t),2),dtype=np.float64)
    for i,(start,end,hzs) in enumerate(zip(S[:-1],S[1:],SFX_MOODS)):
      s=np.clip((t-(start-.34))/.85,0,1) if i else np.minimum(1,t/.3)
      s*=np.clip(((end+.42)-t)/.91,0,1)
      for j,f in enumerate(hzs):
       osc=np.sin(2*np.pi*f*t + np.sin(t*.34+j)*.15)+.14*np.sin(2*np.pi*(f*2.001)*t+j)
       for ch in range(2):
        arr[:,ch]+=osc*s*(.038-j*.008)*(0.82+.18*np.sin(.77*t +ch*.9+j))
    def event(at,l,amp,kind,pan=.5):
      off=round(at*sr);n=min(len(t)-off,round(sr*l))
      if n<=0:return
      x=np.arange(n)/sr; noise=rng.normal(0,1,n)
      if kind=='impact':
       z=np.sin(2*pi*(44*x+1.65*(1-np.exp(-x*9))))*np.exp(-x*7)
      elif kind=='tick':
       z=(.44*np.sin((3340+120*pan)*x)*np.exp(-x*33)+noise*.12*np.exp(-x*102))
      elif kind=='swell':
       smooth=np.convolve(noise,np.ones(33)/math.sqrt(33),mode='same')
       z=.35*smooth*np.sin(pi*x/l)**2*(.7+.3*np.sin(2*pi*x*8))
      else:
       z=(.36*np.sin(2*pi*(590*x+40*x*x))+.17*np.sin(2*pi*923*x))*np.exp(-x*10)
      arr[off:off+n,:]+=np.column_stack((z*math.sqrt(1-pan),z*math.sqrt(pan)))*amp
    pi=math.pi
    for i,tt in enumerate([.10,*BEAT,19.91]):
      if tt>.3:event(tt-.34,.69,.13,'swell',.33 if i%2 else .65)
      event(tt,.73,.18 if i else .12,'impact',.5)
      if i:event(tt+.095,.21,.11,'metal',.44)
    for i,tt in enumerate([6.42,7.23,11.89,12.16,12.39,12.66,12.90,13.18,13.43,17.55,17.90,18.22,18.61,18.98,19.38,19.88]):
      event(tt,.18,.112,'tick',.24+(i%5)*.12)
    for i in range(1,31):
      at=.2+i*.74
      if min([abs(at-m) for m in BEAT])>.28:event(at,.24,.030,'metal',.65 if i%2 else .35)
    arr*=np.minimum(1.,t/.15)[:,None]*np.minimum(1.,(D-t)/.80)[:,None]
    # consistent preview headroom, no clipping
    arr*= (.67 / max(.16,np.abs(arr).max()))
    with wave.open(str(path),'wb') as fd:
      fd.setparams((2,2,sr,0,'NONE','not compressed'));fd.writeframes((np.clip(arr,-1,1)*32767).astype('<i2').tobytes())

def frame_paths(src, i, nr):
    a=[src/('shot%02d-%04d.png'%(i+1,j)) for j in range(nr)]
    if all(p.is_file() for p in a):return a
    missing=[p.name for p in a if not p.is_file()]
    raise ValueError('Missing frames: '+', '.join(missing[:8]))
def main():
    p=argparse.ArgumentParser()
    p.add_argument('--frames',type=Path,required=True);p.add_argument('--native-fps',type=int,default=15)
    p.add_argument('--width',type=int,default=720);p.add_argument('--logo',type=Path)
    p.add_argument('--output',type=Path,required=True);p.add_argument('--denoise',action='store_true');p.add_argument('--pilot',type=Path)
    p.add_argument('--stills',action='store_true')
    global EX
    b=p.parse_args();EX=load(b.pilot);size=(b.width,b.width*16//9);w,h=size
    if not w*16==h*9 or w%2 or h%2:raise ValueError('exact even 9:16 resolution necessary')
    logo=fitlogo(b.logo,round(47*w/720)); fps=b.native_fps
    b.output.parent.mkdir(parents=True,exist_ok=True)
    if b.stills:
      b.output.mkdir(parents=True,exist_ok=True)
      for i,t in enumerate([2.2,3.1,3.45,5.2]):
        src=b.frames/('shot%02d-0000.png'%(i+1))
        with Image.open(src) as im: f=grade(im.convert('RGB'),i,size,b.denoise)
        type_layer(f,i,t,logo).save(b.output/(f'preview-{i+1}.jpg'),quality=94)
      return
    paths=[frame_paths(b.frames,i,round((S[i+1]-S[i])*fps)) for i in range(4)]
    @lru_cache(maxsize=24)
    def source(i,j):
      with Image.open(paths[i][j]) as im:return grade(im.convert('RGB'),i,size,b.denoise)
    def plate(i,t):
      f=sat((t-S[i])/(S[i+1]-S[i]))*(S[i+1]-S[i])*fps
      j=min(len(paths[i])-1,math.floor(f));m=min(len(paths[i])-1,j+1)
      return source(i,j) if j==m or f-j<.0001 else Image.blend(source(i,j),source(i,m),f-j)
    def assemble(t):
      i=bisect.bisect_right(S,t)-1
      for q,pivot in enumerate(BEAT):
        low=pivot-TR[q]/2;hi=pivot+TR[q]/2
        if low<t<hi:
         u=(t-low)/(hi-low)
         raw=bridge(plate(q,t),plate(q+1,t),q,u)
         if u<.37:return type_layer(raw,q,t-S[q],logo,1-ease(u/.37))
         if u>.66:return type_layer(raw,q+1,max(.18,t-S[q+1]+.10),logo,ease((u-.66)/.34))
         return raw
        if hi<=t<S[q+1]: i=q+1
      return type_layer(plate(i,t),i,max(0.,t-S[i]),logo)
    with tempfile.TemporaryDirectory() as d:
      wav=Path(d)/'score.wav';sfx(wav)
      part=b.output.with_name('.'+b.output.stem+'.partial.mp4')
      cmd=['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{w}x{h}',
           '-r',str(FPS),'-i','-','-i',str(wav),'-map','0:v','-map','1:a','-c:v','libx264',
           '-threads','4','-preset','medium','-crf','18','-maxrate','2050k','-bufsize','3500k',
           '-pix_fmt','yuv420p','-c:a','aac','-b:a','128k','-movflags','+faststart',
           '-metadata','title=BẢN84 Studio | Hòa vốn, bản điện ảnh',
           '-metadata','comment=Hình ảnh 3D nguyên bản và số liệu giả định.',str(part)]
      try:
        with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
          for j in range(round(D*FPS)):
            proc.stdin.write(assemble(j/FPS).tobytes())
            if j%150==0:print(f'CUT {j}/{round(D*FPS)}',flush=True)
          proc.stdin.close()
          if proc.wait():raise RuntimeError('FFmpeg encoding failed')
        os.replace(part,b.output)
      finally:
        part.unlink(missing_ok=True)
if __name__=='__main__':main()
