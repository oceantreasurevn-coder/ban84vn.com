"""BẢN84 Studio — Hòa vốn / cinematic cut. Blender 4.3+."""
import argparse, bpy, math, random, sys, time
from mathutils import Vector
from pathlib import Path
from math import cos, sin, pi
sys.path.insert(0,str(Path(__file__).resolve().parent))
from facts import load
P=argparse.ArgumentParser()
P.add_argument('--out',type=Path,required=True);P.add_argument('--fps',type=int,default=15)
P.add_argument('--width',type=int,default=432);P.add_argument('--samples',type=int,default=8)
P.add_argument('--engine',choices=('cycles','eevee'),default='eevee')
P.add_argument('--mode',choices=('stills','animation','project'),default='animation')
P.add_argument('--shots',default='1,2,3,4');P.add_argument('--threads',type=int,default=8)
P.add_argument('--pilot',type=Path)
A=P.parse_args(sys.argv[sys.argv.index('--')+1:])
A.out.mkdir(parents=True,exist_ok=True)
EX=load(A.pilot)
RUNS=(6.0,5.5,5.5,7.0)
RNG=random.Random(84)

def sat(t): return min(1,max(0,t))
def sm(t):
 t=sat(t);return t*t*(3-2*t)
def lerp(a,b,t): return a+(b-a)*t
def mixv(a,b,t): return tuple(map(lambda c:lerp(*c,t),zip(a,b)))
def lin(c): return c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4
def H(v): return tuple(lin(int(v[i:i+2],16)/255) for i in (0,2,4))
def mat(name,color,metal=0,rough=.35,emit=None,strength=0,texture=0,coat=0):
 m=bpy.data.materials.new(name);m.use_nodes=True;m.diffuse_color=(*H(color),1)
 sd=m.node_tree.nodes.get('Principled BSDF'); sd.inputs['Base Color'].default_value=(*H(color),1)
 sd.inputs['Metallic'].default_value=metal;sd.inputs['Roughness'].default_value=rough
 sd.inputs['Coat Weight'].default_value=coat;sd.inputs['Coat Roughness'].default_value=.27
 if emit:
  sd.inputs['Emission Color'].default_value=(*H(emit),1);sd.inputs['Emission Strength'].default_value=strength
 if texture:
  n=m.node_tree.nodes.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=99
  n.inputs['Detail'].default_value=2.1
  tc=m.node_tree.nodes.new('ShaderNodeTexCoord');m.node_tree.links.new(tc.outputs['Object'],n.inputs['Vector'])
  b=m.node_tree.nodes.new('ShaderNodeBump');b.inputs['Strength'].default_value=texture
  b.inputs['Distance'].default_value=.014
  m.node_tree.links.new(n.outputs['Fac'],b.inputs['Height']);m.node_tree.links.new(b.outputs['Normal'],sd.inputs['Normal'])
 return m
def shape(name,data,faces,loc,material,r=0):
 mesh=bpy.data.meshes.new(name);mesh.from_pydata(data,[],faces);mesh.update()
 o=bpy.data.objects.new(name,mesh);bpy.context.collection.objects.link(o);o.location=loc
 if material:o.data.materials.append(material)
 if r: bevel(o,r)
 return o
def bevel(o,r,seg=3):
 mod=o.modifiers.new('Machined bevel','BEVEL');mod.width=r;mod.segments=seg
 norm=o.modifiers.new('Weighted normals','WEIGHTED_NORMAL');norm.keep_sharp=True
def box(name,loc,dim,m,r=.03):
 x,y,z=[d*.5 for d in dim]
 return shape(name,[(-x,-y,-z),(x,-y,-z),(x,y,-z),(-x,y,-z),(-x,-y,z),(x,-y,z),(x,y,z),(-x,y,z)],
   [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],loc,m,r)
def prism(name,pts,loc,d,m,r=.016):
 n=len(pts)
 verts=[(x,y,z) for z in (-d/2,d/2) for x,y in pts]
 faces=[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
 return shape(name,verts,faces,loc,m,r)
def disk(name,loc,r,h,m,edge=.017,n=64):
 return prism(name,[(r*cos(i*2*pi/n),r*sin(i*2*pi/n)) for i in range(n)],loc,h,m,edge)
def arc(name,loc,ro,ri,dep,m,a=0,b=2*pi,n=96,edge=.007):
 vs=[];f=[]
 for k in range(n+1):
  z=a+(b-a)*k/n;co=cos(z);si=sin(z)
  vs += [(ri*co,ri*si,-dep/2),(ro*co,ro*si,-dep/2),(ri*co,ri*si,dep/2),(ro*co,ro*si,dep/2)]
 for k in range(n):
  i=k*4;f += [(i,i+4,i+5,i+1),(i+2,i+3,i+7,i+6),(i+1,i+5,i+7,i+3),(i,i+2,i+6,i+4)]
 f += [(0,1,3,2),(4*n,4*n+2,4*n+3,4*n+1)]
 return shape(name,vs,f,loc,m,edge)
def lamp(name,xyz,power,col,size,target=(0,0,0)):
 d=bpy.data.lights.new(name,'AREA');d.energy=power;d.color=H(col);d.shape='DISK';d.size=size
 o=bpy.data.objects.new(name,d);bpy.context.collection.objects.link(o);o.location=xyz;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
 return o
def camera(s):
 d=bpy.data.cameras.new('Cinema perspective');o=bpy.data.objects.new('Camera',d);bpy.context.collection.objects.link(o);s.camera=o
 d.lens=46;d.sensor_fit='HORIZONTAL';d.clip_end=100
 d.dof.use_dof=True;d.dof.aperture_fstop=5.6;d.dof.aperture_blades=7
 return o
def lens(o,loc,target,mm=46,focus=None,stop=5.6,roll=0):
 o.location=loc;vec=Vector(target)-o.location
 rot=vec.to_track_quat('-Z','Y')
 if roll:
  from mathutils import Quaternion
  rot=rot@Quaternion((0,0,1),roll)
 o.rotation_euler=rot.to_euler();o.data.lens=mm;o.data.dof.focus_distance=(Vector(focus or target)-o.location).length;o.data.dof.aperture_fstop=stop
def world(color):
 w=bpy.data.worlds.new('Studio ambience');w.use_nodes=True
 bg=w.node_tree.nodes.get('Background');bg.inputs[0].default_value=(*H(color),1);bg.inputs[1].default_value=.38
 return w
def setup(i):
 bpy.ops.wm.read_factory_settings(use_empty=True)
 s=bpy.context.scene
 s.render.resolution_x=A.width; s.render.resolution_y=round(A.width*16/9); s.render.resolution_percentage=100
 s.render.threads_mode='FIXED';s.render.threads=A.threads
 s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.image_settings.compression=6
 s.render.fps=A.fps
 s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
 s.view_settings.exposure=.12
 s.render.engine='CYCLES' if A.engine=='cycles' else 'BLENDER_EEVEE_NEXT'
 if A.engine=='cycles':
  s.cycles.samples=A.samples;s.cycles.use_denoising=False;s.cycles.use_animated_seed=False
  s.cycles.max_bounces=2;s.cycles.diffuse_bounces=1;s.cycles.glossy_bounces=2
  s.cycles.use_adaptive_sampling=False
  s.cycles.sample_clamp_indirect=3
  s.render.use_persistent_data=True
 else:
  s.eevee.taa_render_samples=A.samples
  s.eevee.use_raytracing=False
 s.world=world(('769DDE','837275','68978D','8583AC')[i-1])
 return s,camera(s)
def floor(m): box('Seamless floor',(0,0,-.12),(120,120,.22),m,0)
def build_city(c):
 floor(mat('Wet blue stone','142A43',.24,.34,texture=.24))
 copper=mat('Burnished dark bronze','7F5856',.66,.31,texture=.15)
 beige=mat('Travertine','CDBCB0',.05,.52,texture=.23)
 dusk=mat('Bluestone','455B77',.14,.41,texture=.15)
 black=mat('Night window','1C263A',.56,.25)
 lit=[mat('Occupied room '+str(i),'DDAB67',.09,.42,col,s) for i,(col,s) in enumerate([('FFB464',1.8),('F8CC83',1.55),('EF9278',1.3)])]
 teal=mat('Canopy cyan neon','6ECFE4',.06,.2,'69CFEF',2.6)
 gold=mat('Entrance diffuse gold','FFD7A0',.03,.38,'FFBE64',2.1)
 paint=mat('Road paint','9DADBD',0,.61)
 grit=mat('Road','20364D',.25,.34,texture=.26)
 haze=mat('Backdrop deep cobalt','172B4B',0,.67)
 box('Continuous city backdrop',(0,14,14),(90,.75,28),haze,0)
 def building(x,y,w,d,fl,h,hero=False):
  full=fl*h
  box('Stone tower',(x,y,full/2+.05),(w,d,full+.1),beige if hero else dusk,.022)
  for k in range(fl):
   z=h*k+.11
   box('Floor cornice',(x,y,z+h*.86),(w+.09,d+.09,.07),copper if hero else black,.014)
   for side in range(2):
    count=4 if side==0 else 2
    for j in range(count):
     a=(j-(count-1)/2)
     zz=z+h*.37
     if side==0:
      px=x+a*w/count
      box('Window casing',(px,y-d/2-.014,zz),(w/count*.69,.055,h*.64),black,.008)
      light=lit[(j+k)%len(lit)] if (j+2*k)%5 not in (1,) else black
      box('Behind glass',(px,y-d/2-.043,zz),(w/count*.53,.01,h*.42),light,.003)
      box('Window divider',(px,y-d/2-.052,zz),(.023,.027,h*.55),copper,0)
     else:
      py=y+a*d/count
      box('Side glass',(x+w/2+.016,py,zz),(.033,d/count*.65,h*.55),lit[(j+k)%3] if (j+k)%3==1 else black,.003)
  box('Roof ledge',(x,y,full+.14),(w+.16,d+.16,.13),black,.026)
  box('Roof block',(x-.12,y+.08,full+.28),(w*.49,d*.59,.20),dusk,.021)
 building(.45,.67,2.17,1.68,6,.67,True)
 building(-1.48,1.47,1.45,1.39,4,.58)
 building(2.02,-.05,1.02,1.22,3,.60)
 box('Entry portal',(.45,-.35,.41),(1.32,.27,.85),black,.05)
 box('Glowing lobby',(.45,-.50,.41),(.99,.021,.59),gold,.034)
 for x in (.08,.45,.82):box('Door mullion',(x,-.533,.43),(.046,.045,.63),copper,.008)
 box('Canopy plate',(.45,-.67,.88),(1.53,.85,.096),black,.045)
 box('Canopy light',(.45,-1.08,.88),(1.18,.018,.019),teal,.004)
 box('Sidewalk',(0,-.28,.045),(6.7,3.67,.10),dusk,.08)
 box('Wet street',(0,-3.04,.015),(14,1.76,.028),grit,.018)
 for x in range(-5,6):
  box('Lane division',(x*.8,-3.0,.035),(.45,.027,.006),paint,.003)
 for x in [-2.35,2.71]:
  box('Street column',(x,-1.86,.52),(.029,.029,1.06),copper,.005)
  disk('Luminous street lamp',(x,-1.86,1.045),.102,.072,gold,.014,n=20)
 # Tall recesses behind the primary diorama create actual parallax, without secondary copy.
 for x,y,h in [(-5,5.6,3.9),(-3.9,5,4.9),(3.9,6,4.6),(4.9,5,5.4),(-.9,7,3.2)]:
  box('Background facade',(x,y,h/2),(1.4,1.3,h),dusk,.065)
  for k in range(3):
   box('Far warm windows',(x,y-.66,.85+k*.63),(.65,.017,.071),lit[k],.01)
 lamp('Blue dusk',(-4,-3,8),1250,'84B9FF',8)
 lamp('Warm street bounce',(3,-2,4),420,'FFD2AE',3,(0,0,1))
 lamp('Icy edge',(1,4,5),950,'8DDCFF',4,(0,0,2))
 lamp('Entrance bounce',(.45,-2.4,1.2),32,'FFC48E',1,(.4,-.11,.55))
 def pose(t):
  u=sm(t/5.95); g=sm((t-5.15)/.85)
  lens(c,mixv((6.1,-10.5,4.27),(2.45,-8.88,3.83),u),mixv((.30,.2,2.77),(.37,.16,2.55),u),lerp(45,51,u)+2*g,focus=(.55,-.15,2),stop=6.1,roll=.035*(1-u))
 return pose
def build_key(c):
 floor(mat('Oxblood atelier','471E35',.22,.34,texture=.34))
 ox=mat('Crimson envelope','7E2441',.07,.41,texture=.25)
 paper=mat('Muted rose ivory stock','C5ACAA',.02,.63,texture=.12)
 ink=mat('Blind-embossed lines','5E5362',.02,.66)
 brass=mat('Brushed champagne brass','E1B06D',.76,.27,texture=.18,coat=.21)
 gloss=mat('Polished corner gold','F3D192',.8,.22,texture=.10,coat=.26)
 copper=mat('Carmine copper','AE5040',.66,.24,texture=.23)
 coral=mat('Reflected coral light','FD8270',.15,.30,'F87971',.95)
 black=mat('Satin inset','332232',.43,.34,texture=.18)
 for j in range(3):
  y=j*.052
  o=box('Contract paper',(-.45+y,.26-y,.055+j*.021),(3.2,2.5,.024),paper,.012);o.rotation_euler.z=-.14+j*.018
 p=box('Wine leather folio',(-.75,.46,.056),(3.68,2.78,.084),ox,.09);p.rotation_euler.z=-.21
 p=box('Visible agreement',(-.62,.08,.118),(2.81,2.34,.015),paper,.010);p.rotation_euler.z=-.09
 for j in range(7):
  b=box('Blind print',(-1.01,.81-j*.20,.129),((1.17 if j%3 else .82),.014,.0025),ink,0);b.rotation_euler.z=-.09
 loc=(.69,.14,.27)
 disk('Oval platform',loc,.84,.24,black,.065)
 arc('Copper inset',(.69,.14,.405),.85,.806,.022,copper)
 arc('Coral reflected edge',(.69,.14,.424),.728,.705,.014,coral,a=1.7,b=5.4,n=48)
 key=bpy.data.objects.new('Lease key motion',None);bpy.context.collection.objects.link(key)
 def fix(o): o.parent=key
 fix(arc('Chamfered key bow',(-.66,0,0),.53,.295,.144,brass,n=72,edge=.033))
 fix(arc('Machined bow highlight',(-.66,0,.062),.472,.446,.021,gloss,n=72,edge=.004))
 fix(prism('Key blade',[(-.21,-.145),(.88,-.145),(.88,-.27),(1.03,-.27),(1.03,-.146),(1.16,-.146),(1.16,-.247),(1.30,-.247),(1.30,-.137),(1.47,-.137),(1.49,.066),(1.38,.143),(-.21,.143)],(0,0,0),.145,brass,.024))
 fix(box('Key blade machining grooves',(.58,.049,.080),(1.32,.022,.013),gloss,.006))
 tie=arc('Split retaining ring',(-1.24,-.14,.052),.245,.195,.053,copper,a=.15,b=6.21,edge=.01);fix(tie)
 lamp('Soft coral',(-3,-3.6,5.8),620,'FFBEBA',5)
 lamp('Fuchsia rim',(2.3,2.0,3.7),410,'E8A1FF',3)
 lamp('Warm metallic streak',(1,-2.4,2.2),185,'FFD0A0',1.7)
 lamp('Distant teal reflection',(-3,2.3,3),205,'9BDCF7',2.8)
 def pose(t):
  u=sm(t/5.5); b=sm((t-.25)/1.7);q=sm((t-4.45)/1.05)
  key.location=(.03+.35*u,.11-.15*u,.89+.30*sin(pi*b)-.25*u)
  key.rotation_euler=(.11+.18*sin(pi*u),-.22+.21*u,-.45+.47*u)
  lens(c,mixv((3.65,-5.95,6.8),(.50,-3.43,7.15),u),mixv((.02,.12,.34),(.00,.02,.58),u),lerp(45,57,u)+3*q,focus=(.15,.04,.71),stop=4.6,roll=.09*(1-u)-.055*u)
 return pose
def build_grid(c):
 floor(mat('Deep jade studio','153E3E',.20,.38,texture=.30))
 obs=mat('Petrol ceramic enclosure','25535A',.34,.27,texture=.19,coat=.28)
 edge=mat('Pale silver frame','CBD4C5',.78,.28,texture=.14)
 jade=mat('Translucent-appearance jade','38998D',.26,.22,texture=.14,coat=.43)
 mint=mat('Frosted turquoise','73CBC4',.10,.21,'3EC8AE',.22,texture=.08,coat=.25)
 silk=mat('Ivory guide','EDF3CA',.12,.34)
 dim=mat('Circuit inset','356568',.54,.38)
 lining=mat('Turquoise edge light','8EDAD1',.11,.29,'64E8DF',1.0)
 box('Booking calendar board',(0,0,.185),(4.05,3.20,.38),obs,.17)
 box('Thin nickel surround',(0,0,.349),(4.05,3.2,.033),edge,.12)
 box('Calendar matte inlay',(0,0,.385),(3.91,3.06,.080),obs,.14)
 for j in [-1,1]:
  box('Calendar handling rail',(0,1.44*j,.45),(3.27,.019,.02),lining,.007)
 for j in [-1,1]:
  for k in [-1,1]:
   disk('Fine fixture',(1.88*j,1.39*k,.455),.034,.02,edge,.009,n=20)
 objs=[]
 for n in range(30):
  row=n//6;col=n%6;x=(col-2.5)*.538;y=(row-2)*.475
  box('Calendar slot',(x,y,.439),(.50,.43,.028),dim,.036)
  o=bpy.data.objects.new('Calendar tile spring %02d'%(n+1),None);bpy.context.collection.objects.link(o);o.location=(x,y,.43);objs.append(o)
  ob=box('Chamfered jade ceramic',(0,0,.083),(.432,.355,.17),jade if (row+col)%3 else mint,.051);ob.parent=o
  ob=box('White day index: mark',(0,.051,.176),(.148,.023,.012),silk,.006);ob.parent=o
 lamp('Aqua top',(1.3,-2.9,6.1),700,'A5FFF1',5)
 lamp('Ice cyan edge',(-4,3.7,4.2),445,'A1E4FF',4)
 lamp('Gold opposite',(4.2,.7,4.1),290,'FFD898',3)
 def pose(t):
  u=sm(t/5.5)
  for i,o in enumerate(objs):
   row=i//6;col=i%6;k=sat((t-.27-row*.18-col*.086)/1.25);o.location.z=.23+.31*sm(k)+.115*sin(k*pi)**2
   o.rotation_euler.x=.18*sin(pi*k)*((-1)**row)
  lens(c,mixv((2.75,-5.9,7.9),(.62,-4.58,8.45),u),(0,0,.39),lerp(45.5,54,u),focus=(.03,0,.59),stop=5,roll=lerp(.075,-.10,u))
 return pose
def build_meter(c):
 floor(mat('Indigo night desk','322641',.25,.34,texture=.22))
 bronze=mat('High brass','E8B570',.83,.225,texture=.21,coat=.24)
 outer=mat('Bronzed rivet','BF866D',.68,.28,texture=.20)
 shell=mat('Violet anodized aluminium','554673',.63,.28,texture=.15,coat=.28)
 dmat=mat('Black violet instrument face','292642',.24,.38,texture=.12)
 blank=mat('Unknown capacity','514B63',.42,.37)
 chalk=mat('Soft pearl markers','F0DFC2',.32,.34,'F7D7A5',.16)
 warm=mat('Amber luminous readout','FFD474',.42,.23,'FFAF46',1.0)
 rose=mat('Coral needle','F18778',.52,.24,'F87667',.26)
 box('Instrument base',(0,0,.145),(3.9,3.25,.31),shell,.18)
 bx=box('Inset high edge',(0,0,.298),(3.83,3.18,.048),outer,.13)
 box('Plate',(0,0,.317),(3.76,3.10,.067),shell,.12)
 for x in [-1.73,1.73]:
  for y in [-1.37,1.37]:
   disk('Countersunk screw',(x,y,.354),.065,.026,bronze,.012,n=24)
   ob=box('Screw slot',(x,y,.372),(.11,.019,.008),blank,.003);ob.rotation_euler.z=.37*y
 disk('Gauge bearing',(0,0,.44),1.40,.145,outer,.032)
 disk('Gauge face',(0,0,.538),1.31,.081,dmat,.026)
 arc('Precision brass flange',(0,0,.565),1.422,1.305,.089,bronze,edge=.018)
 arc('Tapered inactive track',(0,0,.594),1.19,1.105,.018,blank, a= -.23*pi,b=1.23*pi,edge=.006)
 segs=[]
 for j in range(40):
  a=pi*(1.23-(j+1)*1.46/40+.006);b=pi*(1.23-j*1.46/40-.006)
  o=arc('Meter copper segment %02d'%j,(0,0,.609),1.195,1.094,.025,warm,a=a,b=b,n=3,edge=.005);segs.append(o)
 for j in range(21):
  a=pi*(1.23-j*1.46/20)
  o=box('Brass major or minor tick',(.98*cos(a),.98*sin(a),.603),(.151 if j%5==0 else .093,.034 if j%5==0 else .019,.022),chalk,.008)
  o.rotation_euler.z=a
 pivot=bpy.data.objects.new('Occupancy needle',None);bpy.context.collection.objects.link(pivot);pivot.location=(0,0,.653)
 needle=prism('Tapered enameled needle',[(-.32,-.047),(.38,-.040),(.967,-.013),(.986,0),(.967,.013),(.38,.036),(-.32,.045)],(0,0,0),.055,rose,.013);needle.parent=pivot
 disk('Needle cap',(0,0,.689),.128,.09,bronze,.018)
 disk('Needle cap satin center',(0,0,.739),.071,.014,outer,.007)
 lamp('Lilac soft box',(-4,-3.5,6.2),795,'D8C1FF',5.3)
 lamp('Gold key',(3,-2.5,4.2),470,'FFD3A2',3.3)
 lamp('Blue-violet rim',(.7,3.7,5),540,'ACB6FF',4)
 lamp('Moving highlight base',(-1,-2.6,3.5),92,'FFBCC0',2)
 target=float(EX.ratio)
 def pose(t):
  u=sm(t/7); q=sm((t-.34)/2.50); g=sm((t-3.1)/.7)
  h=min(1,target)*q+sin(max(0,t-2.48)*12)*.011*(1-sm(max(0,t-2.48)/.74))*g
  pivot.rotation_euler.z=pi*(1.23-1.46*h)
  for j,o in enumerate(segs):o.hide_render=(j+1)/40>h+.0001
  lens(c,mixv((2.75,-5.4,7.5),(.60,-4.42,8.25),u),(0,0,.59),lerp(48,55,u),focus=(.03,0,.63),stop=5,roll=lerp(.08,-.078,u))
 return pose
BUILD=(build_city,build_key,build_grid,build_meter)
STILL=(2.2,3.1,3.45,5.2)
for i in dict.fromkeys(int(k) for k in A.shots.split(',')):
 s,c=setup(i);pose=BUILD[i-1](c)
 if A.mode=='project':
  end=round(RUNS[i-1]*A.fps)
  s.frame_start=1;s.frame_end=end;s.render.filepath='//frames/shot%d-'%i
  for o in list(bpy.data.objects):
   if o==c or o.type=='EMPTY' or o.name.startswith('Meter copper segment'):
    for fi in range(1,end+1):
     pose((fi-1)/A.fps)
     if o.name.startswith('Meter copper segment'):o.keyframe_insert('hide_render',frame=fi);continue
     for key in ('location','rotation_euler'): o.keyframe_insert(key,frame=fi)
     if o==c:
      o.data.keyframe_insert('lens',frame=fi);o.data.keyframe_insert('dof.focus_distance',frame=fi,group='Depth of field');o.data.keyframe_insert('dof.aperture_fstop',frame=fi,group='Depth of field')
  s.frame_set(round(STILL[i-1]*A.fps)+1);bpy.ops.wm.save_as_mainfile(filepath=str((A.out/('scene-%d.blend'%i)).resolve()));continue
 times=[(0,STILL[i-1])] if A.mode=='stills' else [(f,f/A.fps) for f in range(round(RUNS[i-1]*A.fps))]
 for j,t in times:
  fn=A.out/('shot%02d-%04d.png'%(i,j))
  if fn.exists():continue
  s.frame_set(j+1);pose(t)
  s.render.filepath=str(fn.resolve()); start=time.monotonic()
  bpy.ops.render.render(write_still=True)
  print("STUDIO",i,j,round(time.monotonic()-start,2),flush=True)
