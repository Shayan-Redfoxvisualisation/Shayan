import bpy, math, random, sys, json
from mathutils import Vector, Matrix
from bpy_extras.object_utils import world_to_camera_view
args=sys.argv[1:]; MODE=args[0]; CAM=args[1]; OUT=args[2]; SCALE=float(args[3]); SPP=int(args[4])
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene; random.seed(7)
def P(n,**k):
    for a,b in k.items():
        if a in n.inputs: n.inputs[a].default_value=b
def mat(name,col,rough=.5,metal=0,noise=0,scale=5,bump=0,stretch=(1,1,1),kind='noise',**k):
    m=bpy.data.materials.new(name); m.use_nodes=True; t=m.node_tree; b=t.nodes['Principled BSDF']
    P(b,**{'Base Color':(*col,1),'Roughness':rough,'Metallic':metal}); P(b,**k)
    if noise or bump:
        c=t.nodes.new('ShaderNodeTexCoord'); mp=t.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=stretch
        n=t.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=scale; n.inputs['Detail'].default_value=8
        t.links.new(c.outputs['Object'],mp.inputs[0]); t.links.new(mp.outputs[0],n.inputs['Vector'])
        r=t.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position=.3; r.color_ramp.elements[1].position=.7
        r.color_ramp.elements[0].color=(*[x*(1-noise) for x in col],1); r.color_ramp.elements[1].color=(*[min(1,x*(1+noise)) for x in col],1)
        t.links.new(n.outputs[0],r.inputs[0]); t.links.new(r.outputs[0],b.inputs['Base Color'])
        if bump:
            bp=t.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=bump; bp.inputs['Distance'].default_value=.02
            t.links.new(n.outputs[0],bp.inputs['Height']); t.links.new(bp.outputs[0],b.inputs['Normal'])
    return m
def emit(name,col,s):
    m=bpy.data.materials.new(name); m.use_nodes=True; P(m.node_tree.nodes['Principled BSDF'],**{'Base Color':(*col,1),'Emission Color':(*col,1),'Emission Strength':s}); return m
DUSK=MODE=='dusk'; SKYD=MODE in('dusk','off')
conc=mat('conc',(.36,.35,.335),.75,noise=.22,scale=1.3,bump=.25)
plast=mat('plast',(.74,.72,.68),.7,noise=.04,scale=3)
wood=mat('wood',(.30,.15,.07),.5,noise=.45,scale=2.2,bump=.2,stretch=(6,6,.35))
deck=mat('deck',(.30,.19,.11),.55,noise=.35,scale=2,bump=.2,stretch=(.4,7,7))
stone=mat('stone',(.42,.40,.37),.45,noise=.15,scale=2,bump=.1)
black=mat('black',(.012,.012,.013),.35,metal=.6)
grass=mat('grass',(.045,.085,.022),.9,noise=.5,scale=6,bump=.6)
leaf=mat('leaf',(.05,.11,.025),.6,noise=.5,scale=1.5)
blade=mat('blade',(.075,.14,.03),.6,noise=.4,scale=.7)
bark=mat('bark',(.10,.07,.05),.9,noise=.4,scale=8,bump=.5)
fabric=mat('fabric',(.50,.45,.38),.95); rust=mat('rust',(.42,.13,.05),.9)
floor=mat('floor',(.38,.27,.18),.35,noise=.2,scale=2,stretch=(.4,5,1))
tile=mat('tile',(.03,.10,.12),.3)
glow=emit('glow',(1,.60,.27),16 if DUSK else 0.6 if MODE=='day' else 0); strip=emit('strip',(1,.62,.30),9 if DUSK else 0)
poolglow=emit('pg',(.25,.75,.85),7 if DUSK else 0)
glass=bpy.data.materials.new('glass'); glass.use_nodes=True; t=glass.node_tree; t.nodes.clear()
o=t.nodes.new('ShaderNodeOutputMaterial'); mx=t.nodes.new('ShaderNodeMixShader'); tr=t.nodes.new('ShaderNodeBsdfTransparent'); gl=t.nodes.new('ShaderNodeBsdfGlossy'); fr=t.nodes.new('ShaderNodeFresnel')
gl.inputs['Roughness'].default_value=0; fr.inputs[0].default_value=1.5; tr.inputs[0].default_value=(.93,.96,.95,1)
lw=t.nodes.new('ShaderNodeLayerWeight'); pw=t.nodes.new('ShaderNodeMath'); pw.operation='POWER'; pw.inputs[1].default_value=5; ma=t.nodes.new('ShaderNodeMath'); ma.operation='MULTIPLY_ADD'; ma.inputs[1].default_value=.85; ma.inputs[2].default_value=.05
t.links.new(lw.outputs['Facing'],pw.inputs[0]); t.links.new(pw.outputs[0],ma.inputs[0]); t.links.new(ma.outputs[0],mx.inputs[0]); t.links.new(tr.outputs[0],mx.inputs[1]); t.links.new(gl.outputs[0],mx.inputs[2]); t.links.new(mx.outputs[0],o.inputs[0])
water=mat('water',(.6,.85,.88),.0,**{'Transmission Weight':1.0,'IOR':1.33}); t=water.node_tree
n=t.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=1.6; n.inputs['Detail'].default_value=3; c=t.nodes.new('ShaderNodeTexCoord'); bp=t.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=.10; bp.inputs['Distance'].default_value=.05
t.links.new(c.outputs['Object'],n.inputs['Vector']); t.links.new(n.outputs[0],bp.inputs['Height']); t.links.new(bp.outputs[0],t.nodes['Principled BSDF'].inputs['Normal'])
LINES=[]
def box(x0,x1,y0,y1,z0,z1,m,line=True,bev=.012,name='b'):
    v=[(x,y,z) for x in(x0,x1) for y in(y0,y1) for z in(z0,z1)]
    f=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
    me=bpy.data.meshes.new(name); me.from_pydata(v,[],f); me.materials.append(m); ob=bpy.data.objects.new(name,me); sc.collection.objects.link(ob)
    if bev and min(x1-x0,y1-y0,z1-z0)>bev*3:
        b=ob.modifiers.new('b','BEVEL'); b.width=bev; b.segments=2
    if line:
        E=[(0,1),(2,3),(4,5),(6,7),(0,2),(1,3),(4,6),(5,7),(0,4),(1,5),(2,6),(3,7)]
        LINES.extend((v[a],v[b]) for a,b in E)
    return ob
# ---- ground, terrace, pool
box(-60,-4.6,-40,60,-.3,0,grass,False,0); box(5.6,60,-40,60,-.3,0,grass,False,0); box(-4.6,5.6,9,60,-.3,0,grass,False,0); box(-4.6,5.6,-40,-13.2,-.3,0,grass,False,0)
PX0,PX1,PY0,PY1=-3.6,2.6,-12.6,-3.6
box(-4.6,5.6,-3.6,9,-.3,.06,stone); box(-4.6,PX0,-13.2,-3.6,-.3,.06,stone); box(PX1,5.6,-13.2,-3.6,-.3,.06,deck); box(PX0,PX1,-13.2,PY0,-.3,.06,stone)
box(PX0,PX1,PY0,PY1,-1.5,-1.4,tile,False,0); box(PX0-.05,PX0,PY0,PY1,-1.5,-.3,tile,False,0); box(PX1,PX1+.05,PY0,PY1,-1.5,-.3,tile,False,0); box(PX0,PX1,PY1,PY1+.05,-1.5,-.3,tile,False,0); box(PX0,PX1,PY0-.05,PY0,-1.5,-.3,tile,False,0)
for y in(-11,-8.5,-6): box(PX1-.02,PX1-.005,y-.15,y+.15,-.9,-.7,poolglow,False,0)
me=bpy.data.meshes.new('w'); me.from_pydata([(PX0,PY0,-.06),(PX1,PY0,-.06),(PX1,PY1,-.06),(PX0,PY1,-.06)],[],[(0,1,2,3)]); me.materials.append(water); wob=bpy.data.objects.new('water',me); sc.collection.objects.link(wob)
# ---- ground floor
box(-4,4.6,7.7,8,.06,3.2,plast); box(-4,-3.7,0,8,.06,3.2,conc); box(-4,4.6,0,8,.06,.1,floor,False,0)
box(-4.4,5,-.6,8.4,3.2,3.55,plast)     # slab
def glazing(x0,x1,y,z0,z1,n):
    box(x0,x1,y-.01,y+.01,z0,z1,glass,False,0,'glass')
    for i in range(n+1):
        x=x0+(x1-x0)*i/n; box(x-.03,x+.03,y-.05,y+.05,z0,z1,black)
    box(x0,x1,y-.05,y+.05,z0,z0+.06,black,False,0); box(x0,x1,y-.05,y+.05,z1-.07,z1,black,False,0)
glazing(-3.7,1.9,.5,.1,3.2,4)
# ---- concrete tower + timber door
box(1.9,4.6,-.9,7,.06,3.2,conc) if False else None
box(1.9,2.25,-1.0,7,.06,9.6,conc); box(4.3,4.65,-1.0,7,.06,9.6,conc); box(1.9,4.65,-1.0,7,9.6,9.9,conc)
box(2.25,4.3,.6,.8,.06,2.7,wood); box(2.25,4.3,.55,.8,2.7,3.2,conc)
glazing(2.25,4.3,.2,3.55,9.6,2)
box(3.95,3.99,.52,.58,.9,1.9,black,False)
# ---- first floor: timber cantilever
F=-2.4
box(-5.2,1.9,F,7.5,3.55,3.85,wood); box(-5.2,1.9,F,7.5,6.75,7.1,wood); box(-5.2,-4.9,F,7.5,3.85,6.75,wood); box(-4.9,1.9,7.2,7.5,3.85,6.75,plast)
glazing(-4.9,-.3,F+.7,3.85,6.75,3)
# vertical timber fins right part
box(-.3,1.9,F+.55,F+.6,3.85,6.75,black,False,0)
for i in range(15):
    x=-.26+i*.148; box(x,x+.06,F+.05,F+.3,3.85,6.75,wood,i%2==0,0)
# ---- roof pavilion
box(-3.2,1.9,.6,7,7.1,7.2,stone); glazing(-3.0,1.9,1.4,7.2,9.6,3); box(-3.2,-2.95,1.2,7,7.2,9.6,plast); box(-2.95,1.9,6.7,7,7.2,9.6,plast); box(-4.0,1.9,-.2,7.2,9.6,9.85,plast)
box(-5.1,1.9,F+.08,F+.1,7.1,7.95,glass,False,0,'glass'); box(-5.1,1.9,F+.06,F+.12,7.93,7.97,black)
# ---- interiors
def lamp(x,y,z,r=.16,top=None):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r,location=(x,y,z),segments=24,ring_count=12); o=bpy.context.object; o.data.materials.append(glow); bpy.ops.object.shade_smooth()
    if top: box(x-.008,x+.008,y-.008,y+.008,z,top,black,False,0)
def area(x,y,z,sx,sy,e,col=(1,.66,.36),rot=(0,0,0)):
    l=bpy.data.lights.new('a','AREA'); l.shape='RECTANGLE'; l.size=sx; l.size_y=sy; l.energy=e; l.color=col; ob=bpy.data.objects.new('a',l); ob.location=(x,y,z); ob.rotation_euler=rot; ob.visible_camera=False; ob.visible_glossy=False; sc.collection.objects.link(ob)
for x in(-2.6,-1.9,-1.2): lamp(x,4.2,2.15,.15,3.2)
box(-3.0,-.8,3.8,4.6,.78,.84,wood,False); 
for x in(-2.9,-.95): box(x,x+.06,3.85,4.55,.1,.78,black,False,0)
box(-.2,1.7,3.2,4.1,.1,.5,fabric,False,.06); box(-.2,1.7,4.0,4.25,.3,.95,fabric,False,.06); box(.3,.8,3.9,4.05,.55,.95,rust,False,.05)
box(.1,1.2,1.9,2.6,.1,.42,black,False)
box(-3.6,1.8,7.5,7.7,.1,3.2,wood,False); box(-3.2,-1.4,7.4,7.5,1.1,2.4,rust,False)
box(-4.5,-1.6,2.4,4.6,3.85,4.35,fabric,False,.08); box(-4.7,-1.2,4.6,4.75,3.85,5.4,wood,False); lamp(-1.35,4.3,4.9,.15); lamp(-4.75,4.3,4.9,.12); box(-4.9,1.8,7.0,7.2,3.85,6.75,plast,False)
lamp(-1,3.4,8.7,.22,9.6); box(-2,0,3,4,7.95,8.0,wood,False)
for i in range(7):  # curtains
    x=-4.85+i*.1; box(x,x+.06,F+.95,F+1.05,3.87,6.7,plast,False,.02)
for i in range(12): box(2.3,4.25,1.4+i*.3,1.75+i*.3,.3+i*.29,.36+i*.29,wood,False)  # stair
for z in(5.0,6.6,8.2): lamp(3.28,1.2,z,.17,9.6)
if DUSK:
    area(-1,3.8,3.1,5,5,330); area(-1.6,3,6.65,5.5,5,300); area(-.6,3.8,9.5,4,4,190); area(3.28,3,9.5,1.8,4,190); area(3.28,-.2,3.15,1.5,.8,40)
    area(-1.6,-1.2,3.5,6,.5,35)
box(-5.0,1.8,F+.15,F+.19,3.50,3.55,strip,False,0); box(-3.8,1.8,.0,.04,9.55,9.6,strip,False,0)
box(4.72,4.76,-.9,6.8,.07,.1,strip,False,0)
# loungers, planters
for y in(-9.4,-7.0):
    box(3.3,3.95,y,y+1.5,.28,.42,fabric,False,.04); o=box(3.3,3.95,0,.7,0,.12,fabric,False,.04); o.location=(0,y+1.45,.32); o.rotation_euler=(math.radians(50),0,0); box(3.35,3.9,y+.1,y+1.4,.06,.28,black,False)
# ---- vegetation
def leafmesh(n,w,l,m,nm):
    pass
def tree(x,y,h,sp,nl,seed,m=leaf):
    r=random.Random(seed); V=[];F=[]; tips=[]; bv=[];bf=[]
    def seg(a,b,r0,r1):
        d=(b-a).normalized(); u=d.orthogonal().normalized(); w=d.cross(u); i0=len(bv)
        for c,rr in((a,r0),(b,r1)):
            for k in range(7): an=k*math.tau/7; bv.append(c+(u*math.cos(an)+w*math.sin(an))*rr)
        for k in range(7): bf.append((i0+k,i0+(k+1)%7,i0+7+(k+1)%7,i0+7+k))
    def grow(a,d,L,rad,dep):
        b=a+d*L; seg(a,b,rad,rad*.68)
        if dep<=2: tips.append((a,b))
        if dep==0: return
        for k in range(3 if dep<4 else 4):
            nd=(d+Vector((r.uniform(-1,1),r.uniform(-1,1),r.uniform(-.25,.75)))*sp).normalized(); grow(b,nd,L*r.uniform(.68,.88),rad*.6,dep-1)
    grow(Vector((x,y,0)),Vector((r.uniform(-.1,.1),r.uniform(-.1,.1),1)).normalized(),h*.27,h*.016,5)
    for i in range(nl):
        a,b=tips[r.randrange(len(tips))]; c=a.lerp(b,r.random())+Vector((r.gauss(0,.16),r.gauss(0,.16),r.gauss(0,.13)))*h/8
        d=Vector((r.gauss(0,1),r.gauss(0,1),r.gauss(-.3,.7))).normalized(); u=d.orthogonal().normalized(); s=r.uniform(.05,.10)*(h/8)**.5
        i0=len(V); V+= [c,c+d*s+u*s*.45,c+d*s*2.1,c+d*s-u*s*.45]; F.append((i0,i0+1,i0+2,i0+3))
    for vv,ff,mm in((bv,bf,bark),(V,F,m)):
        me=bpy.data.meshes.new('t'); me.from_pydata([tuple(q) for q in vv],[],ff); me.materials.append(mm); o=bpy.data.objects.new('tree',me); sc.collection.objects.link(o)
tree(-7.6,1.5,9.5,.62,45000,3); tree(7.6,3.5,11.5,.6,50000,5)
for i in range(13): tree(-27+i*4.4+random.uniform(-1,1),17+random.uniform(0,8),random.uniform(8,13),.65,16000,20+i)
def tufts(n,reg,h,m,seed):
    r=random.Random(seed);V=[];F=[]
    for i in range(n):
        x0,x1,y0,y1=reg[r.randrange(len(reg))]; x=r.uniform(x0,x1);y=r.uniform(y0,y1); a=r.uniform(0,6.28); hh=h*r.uniform(.5,1.2); w=.006+h*.012; l=Vector((math.cos(a),math.sin(a),0))*hh*r.uniform(.1,.6); u=Vector((-math.sin(a),math.cos(a),0))*w; p=Vector((x,y,0)); i0=len(V)
        V+=[p-u,p+u,p+u*.7+l*.4+Vector((0,0,hh*.65)),p-u*.7+l*.4+Vector((0,0,hh*.65)),p+l+Vector((0,0,hh))]; F+=[(i0,i0+1,i0+2,i0+3),(i0+3,i0+2,i0+4)]
    me=bpy.data.meshes.new('g'); me.from_pydata([tuple(q) for q in V],[],F); me.materials.append(m); sc.collection.objects.link(bpy.data.objects.new('grass',me))
tufts(260000,[(-11,-4.62,-16,3),(5.62,11,-16,3),(-5,6,-17,-13.25)],.09,blade,1)
tufts(16000,[(-5.5,-4.65,-13,-1),(5.0,5.58,-13,-2),(-4.55,-4.05,0,7)],.75,blade,2)
for (x,y) in[(-5.6,-1.5),(-5.3,.6),(5.9,-1.5),(6.3,.5),(-6.4,-3.4),(6.6,-4)]:
    r=random.Random(int(x*10+y)); V=[];F=[]
    for i in range(5000):
        d=Vector((r.gauss(0,1),r.gauss(0,1),abs(r.gauss(0,1)))).normalized(); c=Vector((x,y,.05))+Vector((d.x*.62,d.y*.62,d.z*.75))*r.uniform(.75,1.05); e=Vector((r.gauss(0,1),r.gauss(0,1),r.gauss(0,1))).normalized(); u=e.orthogonal().normalized(); i0=len(V); V+=[c,c+e*.05+u*.022,c+e*.1,c+e*.05-u*.022]; F.append((i0,i0+1,i0+2,i0+3))
    me=bpy.data.meshes.new('s'); me.from_pydata([tuple(q) for q in V],[],F); me.materials.append(leaf); sc.collection.objects.link(bpy.data.objects.new('shrub',me))
# ---- cameras
CAMS={'A':((-6.2,-23,1.75),(-.05,0,1.75),32,.215),'B':((-1.3,-11.6,.32),(-.9,0,.32),25,.20),'C':((7.4,-9.5,1.5),(1.0,0,1.5),34,.26),'D':((-.6,-2.9,1.55),(-1.55,6,1.45),30,.0)}
loc,tgt,fl,sh=CAMS[CAM]; cd=bpy.data.cameras.new('c'); cam=bpy.data.objects.new('c',cd); sc.collection.objects.link(cam); cam.location=loc; cam.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); cd.sensor_fit='VERTICAL'; cd.sensor_height=36; cd.lens=fl; cd.shift_y=sh; sc.camera=cam
if CAM in'BD': cd.dof.use_dof=True; cd.dof.focus_distance=10 if CAM=='B' else 6.5; cd.dof.aperture_fstop=2.8
# ---- world
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; t=w.node_tree; bg=t.nodes['Background']
if SKYD:
    tc=t.nodes.new('ShaderNodeTexCoord'); sx=t.nodes.new('ShaderNodeSeparateXYZ'); r=t.nodes.new('ShaderNodeValToRGB'); t.links.new(tc.outputs['Generated'],sx.inputs[0]); t.links.new(sx.outputs[2],r.inputs[0]); e=r.color_ramp.elements
    e[0].position=0; e[0].color=(.62,.24,.11,1); e[1].position=.75; e[1].color=(.012,.03,.10,1)
    for p,c in((.10,(.50,.24,.19)),(.24,(.17,.15,.25)),(.45,(.045,.075,.19))): q=e.new(p); q.color=(*c,1)
    n=t.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=2.2; n.inputs['Detail'].default_value=7; mp=t.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(1,1,5); t.links.new(tc.outputs['Generated'],mp.inputs[0]); t.links.new(mp.outputs[0],n.inputs['Vector'])
    r2=t.nodes.new('ShaderNodeValToRGB'); r2.color_ramp.elements[0].position=.5; r2.color_ramp.elements[1].position=.78; r2.color_ramp.elements[0].color=(0,0,0,1); r2.color_ramp.elements[1].color=(.16,.075,.075,1); t.links.new(n.outputs[0],r2.inputs[0])
    ad=t.nodes.new('ShaderNodeVectorMath'); ad.operation='ADD'; t.links.new(r.outputs[0],ad.inputs[0]); t.links.new(r2.outputs[0],ad.inputs[1]); t.links.new(ad.outputs[0],bg.inputs[0]); bg.inputs[1].default_value=.75
elif MODE=='day':
    s=t.nodes.new('ShaderNodeTexSky'); print([i.identifier for i in s.bl_rna.properties['sky_type'].enum_items]); s.sun_elevation=math.radians(34); s.sun_rotation=math.radians(215); s.sun_size=math.radians(1.2); t.links.new(s.outputs[0],bg.inputs[0]); bg.inputs[1].default_value=.10
else:
    bg.inputs[0].default_value=(.80,.82,.85,1); bg.inputs[1].default_value=.75
    l=bpy.data.lights.new('s','SUN'); l.energy=2.6; l.angle=.06; ob=bpy.data.objects.new('s',l); ob.rotation_euler=(math.radians(52),0,math.radians(-38)); sc.collection.objects.link(ob)
    cl=mat('clay',(.72,.71,.69),.9)
    for ob in list(sc.objects):
        if ob.name.startswith('glass'): ob.hide_render=True
        elif ob.type=='MESH':
            ob.data.materials.clear(); ob.data.materials.append(cl)
sc.render.engine='CYCLES'; c=sc.cycles; c.samples=SPP; c.use_adaptive_sampling=True; c.adaptive_threshold=.035; c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'; c.max_bounces=8; c.transparent_max_bounces=16; c.sample_clamp_indirect=4; c.caustics_refractive=False; c.caustics_reflective=False
sc.render.resolution_x=int(1080*SCALE); sc.render.resolution_y=int(1920*SCALE); sc.render.resolution_percentage=100
sc.view_settings.view_transform='AgX'
sc.view_settings.look='AgX - Medium High Contrast' if MODE!='clay' else 'None'
sc.view_settings.exposure={'dusk':.75,'off':.75,'day':0,'clay':-.1}[MODE]
sc.render.image_settings.file_format='PNG'; sc.render.filepath=OUT
if MODE=='clay' and CAM=='A':
    bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get(); res=[]
    for a,b in LINES:
        a,b=Vector(a),Vector(b); p,q=world_to_camera_view(sc,cam,a),world_to_camera_view(sc,cam,b)
        if min(p.z,q.z)<.2: continue
        vis=0
        for k in range(7):
            pt=a.lerp(b,(k+.5)/7); d=pt-cam.location; L=d.length
            hit,loc_,*_=sc.ray_cast(dg,cam.location,d.normalized(),distance=L-.08)
            vis+=not hit
        res.append([round(p.x*1080,1),round((1-p.y)*1920,1),round(q.x*1080,1),round((1-q.y)*1920,1),vis,round((a.z+b.z)/2,2)])
    json.dump(res,open('lines.json','w')); print('lines',len(res))
bpy.ops.render.render(write_still=True)
