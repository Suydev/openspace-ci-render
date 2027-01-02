#!/usr/bin/env python3
"""V5 TRUE 3D one-shot: nested dioramas in ONE Blender scene along +X.
Court -> stadium -> Dubai miniature -> Earth -> rotating solar system ->
stars -> galaxy. Ball travels+grows stage to stage, camera orbits+dollys
continuously (keyframes sampled from smooth path, NO cuts). Cycles CPU."""
import bpy, math, os, random, sys
from mathutils import Vector
random.seed(7)
ROOT=os.environ.get("TENNIS_ROOT",os.path.expanduser("~/workspace/zack-d-3d-shorts/tennis-ball-inflating"))
TEX=os.environ.get("TENNIS_TEX",f"{ROOT}/assets-space/solar-9plus/textures")
argv=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
MODE=argv[0] if argv else 'stills'   # stills | anim
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.render.engine='CYCLES'; sc.cycles.samples=16; sc.cycles.use_denoising=True
sc.cycles.device='CPU'; sc.render.resolution_x=540; sc.render.resolution_y=960
sc.render.fps=24; sc.render.use_motion_blur=True; sc.render.motion_blur_shutter=0.7; sc.frame_start=1; sc.frame_end=384  # 16s
sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Punchy'
# world: deep space, stars via noise
w=bpy.data.worlds.new('W'); sc.world=w; w.use_nodes=True
bg=w.node_tree.nodes['Background']; bg.inputs[1].default_value=0.85
for _f,_c in [(1,(0.30,0.58,0.90,1)),(120,(0.22,0.45,0.80,1)),(175,(0.05,0.10,0.28,1)),(220,(0.004,0.006,0.02,1)),(384,(0.004,0.006,0.02,1))]:
    bg.inputs[0].default_value=_c; bg.inputs[0].keyframe_insert('default_value',frame=_f)

def mat(name,color,rough=0.85,metal=0.0,emit=None,emit_s=2.0,alpha=1.0):
    m=bpy.data.materials.new(name); m.use_nodes=True
    b=m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=(*color,1); b.inputs['Roughness'].default_value=rough
    b.inputs['Metallic'].default_value=metal; b.inputs['Alpha'].default_value=alpha
    if emit: b.inputs['Emission Color'].default_value=(*emit,1); b.inputs['Emission Strength'].default_value=emit_s
    return m
def texmat(name,path,emit_s=0.0,rough=0.8):
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree
    b=nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value=rough
    t=nt.nodes.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(path)
    if t.image.size[0]>1024: t.image.scale(1024,1024*t.image.size[1]//t.image.size[0])
    nt.links.new(t.outputs['Color'],b.inputs['Base Color'])
    if emit_s:
        nt.links.new(t.outputs['Color'],b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value=emit_s
    return m
def box(name,loc,dim,material,rz=0,ry=0,rx=0,bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(location=loc); o=bpy.context.object; o.name=name
    o.dimensions=dim; o.rotation_euler=(rx,ry,rz)
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    if bevel:
        mod=o.modifiers.new('bev','BEVEL'); mod.width=bevel; mod.segments=2
    if material: o.data.materials.append(material)
    return o
def cyl(name,loc,r,h,material,verts=24,rz=0,rx=0):
    bpy.ops.mesh.primitive_cylinder_add(location=loc,radius=r,depth=h,vertices=verts)
    o=bpy.context.object; o.name=name; o.rotation_euler=(rx,0,rz)
    if material: o.data.materials.append(material)
    return o
def sph(name,loc,r,material,seg=48):
    bpy.ops.mesh.primitive_uv_sphere_add(location=loc,radius=r,segments=seg,ring_count=max(12,seg//2))
    o=bpy.context.object; o.name=name
    bpy.ops.object.shade_smooth()
    if material: o.data.materials.append(material)
    return o
def cone(name,loc,r,h,material):
    bpy.ops.mesh.primitive_cone_add(location=loc,radius1=r,radius2=0,depth=h,vertices=20)
    o=bpy.context.object; o.name=name
    if material: o.data.materials.append(material)
    return o
def torus(name,loc,R,r,material,rx=0):
    bpy.ops.mesh.primitive_torus_add(location=loc,major_radius=R,minor_radius=r,major_segments=64,minor_segments=8)
    o=bpy.context.object; o.name=name; o.rotation_euler=(rx,0,0)
    if material: o.data.materials.append(material)
    return o
def label(text,loc,size=2.2,color=(1,1,1)):
    cu=bpy.data.curves.new(text,'FONT'); cu.body=text; cu.size=size; cu.align_x='CENTER'
    o=bpy.data.objects.new('lbl_'+text,cu); sc.collection.objects.link(o); o.location=loc
    o.data.materials.append(mat('lm_'+text,color,0.5,emit=color,emit_s=0.7)); o.rotation_euler=(math.radians(62),0,0)
    return o
def light(name,loc,energy,color=(1,0.95,0.88),typ='SUN',angle=0.6):
    ld=bpy.data.lights.new(name,typ); ld.energy=energy; ld.color=color
    if typ=='SUN': ld.angle=angle
    o=bpy.data.objects.new(name,ld); sc.collection.objects.link(o); o.location=loc
    o.rotation_euler=(math.radians(52),math.radians(18),math.radians(-35))
    return o
light('sun_key',(0,0,80),3.2)
light('fill',(-40,-60,40),0.7,(0.75,0.85,1.0))
light('earth_fill',(330,-120,90),1.6,(0.9,0.95,1.0))

M={
 'court':mat('court',(0.08,0.30,0.62),0.9),'courtG':mat('courtG',(0.10,0.42,0.30),0.95),
 'line':mat('line',(0.96,0.96,0.94),0.8),'grassA':mat('grassA',(0.13,0.40,0.13),1),
 'grassB':mat('grassB',(0.18,0.50,0.16),1),'seat':mat('seat',(0.06,0.32,0.48),0.9),
 'seat2':mat('seat2',(0.85,0.88,0.90),0.9),'wall':mat('wall',(0.78,0.76,0.72),0.7),
 'roof':mat('roof',(0.90,0.91,0.92),0.4,0.4),'sand':mat('sand',(0.76,0.66,0.48),1),
 'lake':mat('lake',(0.05,0.55,0.62),0.15,0.1),'glass':mat('glass',(0.35,0.55,0.72),0.18,0.55),
 'glass2':mat('glass2',(0.62,0.72,0.80),0.22,0.5),'warm':mat('warm',(0.82,0.74,0.62),0.8),
 'white':mat('white',(0.92,0.92,0.90),0.75),'dark':mat('dark',(0.08,0.09,0.11),0.8),
 'palm':mat('palm',(0.12,0.45,0.20),1),'trunk':mat('trunk',(0.35,0.25,0.16),1),
 'lamp':mat('lamp',(1,1,1),0.3,emit=(1,0.98,0.9),emit_s=3),
 'ring':mat('ring',(0.55,0.68,0.90),0.5,emit=(0.4,0.55,0.9),emit_s=0.35),
}


# ---------- STAGE 1 court x=0 (miniature diorama base) ----------
box('court_base',(0,0,-0.7),(34,26,1.4),M['sand'],bevel=0.4)
box('court_out',(0,0,0.05),(24,15,0.2),M['courtG'])
box('court_in',(0,0,0.18),(18,10,0.15),M['court'])
for i,(x,y,dx,dy) in enumerate([(0,4.4,16,0.18),(0,-4.4,16,0.18),(0,0,0.18,8.8),(-8,0,0.18,8.8),(8,0,0.18,8.8)]):
    box(f'line{i}',(x,y,0.30),(dx,dy,0.06),M['line'])
box('net',(0,0,0.75),(0.12,10.5,1.1),M['dark'])
cyl('netpost1',(0,5.4,0.7),0.09,1.4,M['white']); cyl('netpost2',(0,-5.4,0.7),0.09,1.4,M['white'])
for i,(x,y) in enumerate([(-11,7),(11,7),(-11,-7),(11,-7)]):  # floodlights
    cyl(f'flood{i}',(x,y,3.4),0.12,6.8,M['dark']); box(f'flamp{i}',(x,y,7.0),(1.6,0.3,0.9),M['lamp'])
for i in range(14):  # fence posts + trees
    x=-15.5+i*2.4; cyl(f'fence{i}',(x,9.5,1.2),0.05,2.4,M['dark'],verts=8)
for i,(x,y) in enumerate([(-14,-9),(-9,-10),(13,-9),(15,4),(-15,3)]):
    cyl(f'trunk{i}',(x,y,1.0),0.14,2.0,M['trunk']); sph(f'tree{i}',(x,y,2.6),1.05,M['palm'],seg=20)
label('TENNIS COURT',(0,-13.5,1.5),1.6,(1,0.85,0.3))
# ---------- STAGE 2 stadium x=70 ----------
SX=70
box('stad_base',(SX,0,-1.2),(78,60,2.4),M['sand'],bevel=0.6)
for i in range(10):
    box(f'pitch{i}',(SX-22.5+i*5,0,0.1),(5,34,0.2),M['grassA'] if i%2 else M['grassB'])
box('pitch_line_c',(SX,0,0.25),(0.25,34,0.06),M['line'])
torus('centre_circle',(SX,0,0.28),6,0.09,M['line'])
for s in (-1,1):  # goals
    box(f'goal{s}',(SX+s*24,0,1.4),(0.25,8,2.8),M['white'])
for tier in range(3):  # stands: 4 sides, tiered, seat colours
    d=6+tier*4.5; h=2.2+tier*2.4; mm=M['seat'] if tier%2==0 else M['seat2']
    box(f'standN{tier}',(SX,21+d,h/2),(62+d*1.4,4.2,h),mm)
    box(f'standS{tier}',(SX,-21-d,h*0.28),(62+d*1.4,4.2,h*0.55),mm)
    box(f'standE{tier}',(SX+30+d,0,h/2),(4.2,42,h),mm)
    box(f'standW{tier}',(SX-30-d,0,h/2),(4.2,42,h),mm)
for s in (-1,1):  # roof slabs
    box(f'roof{s}',(SX,s*33,11.5),(84,12,0.7),M['roof'],rx=s*0.10)
for i,(x,y) in enumerate([(SX-36,26),(SX+36,26),(SX-36,-26),(SX+36,-26)]):
    cyl(f'sflood{i}',(x,y,8),0.25,16,M['dark']); box(f'slamp{i}',(x,y,16.5),(3.4,0.5,1.8),M['lamp'])
label('FOOTBALL STADIUM',(SX,-38,2),2.6,(1,0.85,0.3))
# ---------- STAGE 3 Dubai miniature x=190 ----------
DX=190
box('dubai_base',(DX,0,-2),(150,115,4),M['sand'],bevel=1.0)
cyl('lake',(DX-28,-22,0.25),30,0.5,M['lake'],verts=48)
box('sea',(DX-58,38,0.2),(34,38,0.4),M['lake'])
for i in range(150):  # city towers, denser near centre, avoid lake
    while True:
        x=DX+random.gauss(8,34); y=random.gauss(2,26)
        if (x-(DX-28))**2+(y+22)**2>34**2 and abs(x-DX)<68 and abs(y)<50: break
    h=random.uniform(5,30)*(1.25-0.008*abs(x-DX))
    box(f'tower{i}',(x,y,h/2),(random.uniform(3.5,7),random.uniform(3.5,7),h),
        random.choice([M['glass'],M['glass2'],M['warm'],M['white']]),rz=random.choice([0,0,0.4,-0.3]))
# Burj Khalifa: stacked tapering tiers + spire, tallest
bz=0
for i,(r,h) in enumerate([(5.2,16),(4.4,14),(3.6,13),(2.8,12),(2.0,11),(1.3,10)]):
    cyl(f'burj{i}',(DX+16,10,bz+h/2),r,h,M['glass2'],verts=12); bz+=h
cone('burj_spire',(DX+16,10,bz+7),0.9,14,M['glass2'])
for i in range(26):  # palms around lake
    a=i/26*2*math.pi; x,y=DX-28+33*math.cos(a),-22+33*math.sin(a)
    cyl(f'ptrunk{i}',(x,y,1.4),0.16,2.8,M['trunk'],verts=8); sph(f'palm{i}',(x,y,3.6),1.7,M['palm'],seg=16)
label('DUBAI - BURJ KHALIFA 828m',(DX,-62,3),3.4,(1,0.85,0.3))
# ---------- STAGE 4 Earth x=330 ----------
EX=330
earth=sph('Earth',(EX,0,26),24,texmat('earth',f"{TEX}/earth-day.jpg" if os.path.exists(f"{TEX}/earth-day.jpg") else f"{ROOT}/assets-space/earth-9plus/textures/earth-day-8192.jpg",emit_s=0.55,rough=0.55),seg=64)
moon=sph('Moon',(EX+38,-26,12),6.5,texmat('moon',f"{TEX}/moon-8k.jpg"),seg=40)
label('EARTH 12,742 km',(EX,-36,2),3.6,(0.6,0.85,1))
# ---------- STAGE 5 rotating solar system x=500 ----------
OX=500; OZ=30
sun=sph('Sun',(OX,0,OZ),17,texmat('sun',f"{TEX}/sun-4k.jpg",emit_s=2.6,rough=1),seg=56)
light('sun_glow',(OX,0,OZ),900,(1,0.85,0.6),typ='POINT')
PLANETS=[('Mercury','mercury-8k.jpg',24,1.15,2.6),('Venus','venus-4k.jpg',32,2.0,1.9),
 ('Earth','earth-8k.jpg',41,2.1,1.55),('Mars','mars-8k.jpg',50,1.6,1.25),
 ('Jupiter',None,64,6.2,0.75),('Saturn','saturn-4k.jpg',82,5.2,0.55),
 ('Uranus','uranus-2k.jpg',98,3.6,0.4),('Neptune','neptune-2k.jpg',112,3.5,0.32)]
orbit_empties=[]
for name,tx,rad,r,speed in PLANETS:
    torus(f'orbit_{name}',(OX,0,OZ),rad,0.10,M['ring'])
    emp=bpy.data.objects.new(f'orb_{name}',None); sc.collection.objects.link(emp); emp.location=(OX,0,OZ)
    if name=='Jupiter':
        jup=bpy.data.images.load(f"{TEX}/jupiter.jpg" if os.path.exists(f"{TEX}/jupiter.jpg") else f"{TEX}/jupiter-cassini-PIA07782.tif")
        mm=bpy.data.materials.new('jup'); mm.use_nodes=True
        t=mm.node_tree.nodes.new('ShaderNodeTexImage'); t.image=jup
        mm.node_tree.links.new(t.outputs['Color'],mm.node_tree.nodes['Principled BSDF'].inputs['Base Color'])
        p=sph(name,(rad,0,0),r,mm,seg=48)
    else:
        p=sph(name,(rad,0,0),r,texmat(name.lower(),f"{TEX}/{tx}"),seg=44)
    p.parent=emp
    if name=='Saturn':
        ring=torus('SaturnRing',(0,0,0),r*1.75,r*0.16,mat('sring',(0.78,0.70,0.58),0.7),rx=math.radians(72))
        ring.scale=(1,1,0.22); ring.parent=p
    if name=='Earth':
        m2=sph('Moon2',(3.6,0,0.6),0.57,texmat('moon2',f"{TEX}/moon-8k.jpg"),seg=24); m2.parent=p
    # orbit animation: linear rotation, 16s
    emp.rotation_euler=(0,0,random.uniform(0,6.28)); emp.keyframe_insert('rotation_euler',frame=1)
    emp.rotation_euler=(0,0,emp.rotation_euler.z+speed*2*math.pi); emp.keyframe_insert('rotation_euler',frame=384)
    orbit_empties.append(emp)
label('SOLAR SYSTEM - planets true order/size',(OX,-128,4),4.2,(1,0.85,0.3))
# ---------- STAGE 6 stars x=720 ----------
STX=720
stars=[('Proxima - closest star',(1.15,0.42,0.28),13,STX-70,34),('Sirius',(0.75,0.85,1.3),19,STX-15,44),
       ('Betelgeuse',(1.2,0.48,0.26),30,STX+55,58),('UY Scuti - largest',(1.2,0.55,0.30),38,STX+140,70)]
for name,tint,r,x,z in stars:
    mm=texmat('st_'+name,f"{TEX}/sun-4k.jpg",emit_s=2.2,rough=1)
    b=mm.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(*tint,1)
    sph(name,(x,0,z),r,mm,seg=48)
    label(name,(x,-r-14,4),3.4,(1,0.8,0.5))
# ---------- STAGE 7 galaxy particle disc x=980 ----------
GX=980; GZ=55
verts=[]; 
for i in range(9000):
    arm=i%2; t=random.random()**0.65; ang=arm*math.pi+t*4.4+random.gauss(0,0.16+0.25*t)
    rad=4+t*78; x=GX+rad*math.cos(ang); y=rad*math.sin(ang)*0.55
    z=GZ+rad*math.sin(ang)*0.34+random.gauss(0,2.6*(1-t)+0.5)
    verts.append((x,y,z))
for i in range(1200):  # bulge
    verts.append((GX+random.gauss(0,9),random.gauss(0,8),GZ+random.gauss(0,4)))
me=bpy.data.meshes.new('galaxy'); me.from_pydata(verts,[],[]); me.update()
gal=bpy.data.objects.new('MilkyWay',me); sc.collection.objects.link(gal)
gal.instance_type='VERTS'
_star=sph('StarInst',(0,0,0),0.42,mat('starinst',(0.85,0.80,0.70),1,emit=(0.95,0.85,0.65),emit_s=1.1),seg=8); _star.parent=gal
gm=mat('galmat',(1,0.9,0.75),1,emit=(1,0.88,0.70),emit_s=1.6); gal.data.materials.append(gm)
# incline baked into verts below
verts2=[]
for i in range(5000):
    arm=i%2; t=0.45+0.55*random.random(); ang=arm*math.pi+t*4.4+random.gauss(0,0.30)
    rad=4+t*78; verts2.append((GX+rad*math.cos(ang),rad*math.sin(ang)*0.55,GZ+rad*math.sin(ang)*0.34+random.gauss(0,1.2)))
me2=bpy.data.meshes.new('galaxyblue'); me2.from_pydata(verts2,[],[]); me2.update()
gal2=bpy.data.objects.new('MilkyWayBlue',me2); sc.collection.objects.link(gal2); gal2.instance_type='VERTS'
_star3=sph('StarInst3',(0,0,0),0.38,mat('starinst3',(0.55,0.70,1.0),1,emit=(0.45,0.62,1.0),emit_s=1.2),seg=8); _star3.parent=gal2
label('MILKY WAY 100,000 light-years',(GX,-92,4),4.6,(0.75,0.85,1))
# background star points everywhere
verts=[(random.uniform(-80,1120),random.uniform(-260,260),random.uniform(-40,240)) for _ in range(2500)]
me=bpy.data.meshes.new('bgstars'); me.from_pydata(verts,[],[]); me.update()
bs=bpy.data.objects.new('BGStars',me); sc.collection.objects.link(bs)
bs.instance_type='VERTS'
_star2=sph('StarInst2',(0,0,0),0.26,mat('starinst2',(1,1,1),1,emit=(0.9,0.94,1),emit_s=1.6),seg=8); _star2.parent=bs
bs.data.materials.append(mat('bgstarmat',(1,1,1),1,emit=(0.9,0.94,1),emit_s=1.4))

# ---------- DETAIL PASS: every little texture ----------
def speckle(name,c1,c2,scale=40,rough=0.95):
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree
    b=nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value=rough
    tc=nt.nodes.new('ShaderNodeTexCoord'); nz=nt.nodes.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value=scale; nz.inputs['Detail'].default_value=4; nz.inputs['Roughness'].default_value=0.8
    ramp=nt.nodes.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].color=(*c1,1); ramp.color_ramp.elements[1].color=(*c2,1)
    bump=nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value=0.25
    nt.links.new(tc.outputs['Object'],nz.inputs['Vector']); nt.links.new(nz.outputs['Fac'],ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'],b.inputs['Base Color']); nt.links.new(nz.outputs['Fac'],bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'],b.inputs['Normal']); return m
def windowmat(name,base,win):
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree
    b=nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value=0.25; b.inputs['Metallic'].default_value=0.4
    tc=nt.nodes.new('ShaderNodeTexCoord'); brick=nt.nodes.new('ShaderNodeTexBrick')
    brick.inputs['Scale'].default_value=6; brick.inputs['Mortar Size'].default_value=0.035
    brick.inputs['Brick Width'].default_value=0.32; brick.inputs['Row Height'].default_value=0.16
    brick.inputs['Color1'].default_value=(*win,1); brick.inputs['Color2'].default_value=(*base,1)
    brick.inputs['Mortar'].default_value=(*base,1)
    nt.links.new(tc.outputs['Generated'],brick.inputs['Vector']); nt.links.new(brick.outputs['Color'],b.inputs['Base Color'])
    nt.links.new(brick.outputs['Color'],b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value=0.18
    return m
# retexture towers with window grids, stands speckle, pitch/court speckle
win_mats=[windowmat('win_glass',(0.30,0.48,0.66),(0.75,0.88,1.0)),windowmat('win_warm',(0.72,0.64,0.52),(1.0,0.90,0.70)),
          windowmat('win_white',(0.82,0.84,0.86),(0.55,0.70,0.90))]
seat_sp=speckle('seat_sp',(0.05,0.28,0.45),(0.80,0.85,0.88),90)
grass_sp=speckle('grass_sp',(0.10,0.36,0.10),(0.22,0.55,0.18),70)
court_sp=speckle('court_sp',(0.06,0.26,0.58),(0.12,0.36,0.70),55,0.85)
sand_sp=speckle('sand_sp',(0.70,0.60,0.43),(0.82,0.73,0.55),45)
for o in bpy.data.objects:
    if o.name.startswith('tower') and o.type=='MESH':
        o.data.materials.clear(); o.data.materials.append(random.choice(win_mats))
    elif o.name.startswith('stand') and o.type=='MESH':
        o.data.materials.clear(); o.data.materials.append(seat_sp)
    elif o.name.startswith('pitch') and o.type=='MESH':
        o.data.materials.clear(); o.data.materials.append(grass_sp)
    elif o.name in ('court_in',):
        o.data.materials.clear(); o.data.materials.append(court_sp)
    elif o.name.endswith('_base'):
        o.data.materials.clear(); o.data.materials.append(sand_sp)
# court props: umpire chair, benches, ball basket, scoreboard
box('umpire_seat',(0,7.6,2.6),(1.2,1.0,0.25),M['white'])
for dx in (-0.5,0.5):
    cyl('umpire_leg',(dx,7.6,1.3),0.07,2.6,M['dark'],verts=8)
box('bench1',(-6,7.8,0.6),(4.5,0.9,0.25),M['warm']); box('bench2',(6,7.8,0.6),(4.5,0.9,0.25),M['warm'])
box('scoreboard',(-13.5,0,3.2),(0.4,5.5,3.2),mat('score',(0.05,0.10,0.25),0.5,emit=(0.2,0.5,1.0),emit_s=0.8))
cyl('basket',(3.2,6.6,0.55),0.55,1.1,M['dark'],verts=14)
for i in range(7):
    sph(f'miniball{i}',(3.2+random.uniform(-0.3,0.3),6.6+random.uniform(-0.3,0.3),1.25),0.22,
        mat(f'mb{i}',(0.55,0.80,0.10),1),seg=16)
# stadium ad boards + corner flags
for i in range(10):
    box(f'ad{i}',(SX-27+i*6,19.2,1.0),(5.6,0.35,2.0),
        mat(f'adm{i}',random.choice([(0.05,0.35,0.65),(0.85,0.20,0.20),(0.95,0.75,0.10),(0.10,0.60,0.35)]),0.6,emit=(0.3,0.3,0.3),emit_s=0.25))
    box(f'adb{i}',(SX-27+i*6,-19.2,1.0),(5.6,0.35,2.0),M['white'])
for i,(x,y) in enumerate([(SX-25,17),(SX+25,17),(SX-25,-17),(SX+25,-17)]):
    cyl(f'flagpole{i}',(x,y,1.6),0.06,3.2,M['lamp'],verts=8)
    box(f'flag{i}',(x+0.55,y,2.9),(1.1,0.06,0.7),mat(f'flagm{i}',(0.95,0.75,0.08),0.8))
# Dubai roads, lane dashes, cars, fountain jets, clouds
road=mat('road',(0.16,0.17,0.19),0.95)
for i,(x,y,dx,dy,rz) in enumerate([(DX,34,130,5,0),(DX,-46,130,5,0),(DX+44,0,5,100,0),(DX-52,0,5,100,0),(DX+6,18,110,4.4,0.35)]):
    box(f'road{i}',(x,y,0.32),(dx,dy,0.18),road,rz=rz)
for i in range(46):
    box(f'dash{i}',(DX-62+i*2.8,34,0.45),(1.4,0.28,0.06),M['line'])
car_cols=[(0.85,0.85,0.88),(0.15,0.15,0.18),(0.75,0.15,0.15),(0.15,0.35,0.75),(0.90,0.70,0.15)]
for i in range(64):
    lane=random.choice([(DX+random.uniform(-62,62),32.6,0),(DX+random.uniform(-62,62),35.4,0),
                        (DX+random.uniform(-62,62),-47.4,0),(DX+42.6,random.uniform(-46,46),1.57),(DX+45.4,random.uniform(-46,46),1.57)])
    cm=mat(f'car{i}',random.choice(car_cols),0.35,0.5)
    box(f'car{i}',(lane[0],lane[1],0.85),(2.6,1.25,0.75),cm,rz=lane[2],bevel=0.18)
    box(f'carcab{i}',(lane[0],lane[1],1.35),(1.3,1.1,0.55),M['glass'],rz=lane[2],bevel=0.15)
jet=mat('jet',(0.75,0.92,1.0),0.2,alpha=0.55,emit=(0.6,0.85,1.0),emit_s=0.5)
for i in range(28):
    a=i/28*2*math.pi
    cone(f'jet{i}',(DX-28+15*math.cos(a),-22+15*math.sin(a),5.5),0.55,11,jet)
cone('jet_centre',(DX-28,-22,10),1.1,20,jet)
cloudm=mat('cloud',(0.97,0.98,1.0),1,alpha=0.42,emit=(1,1,1),emit_s=0.15)
cloudm.blend_method='BLEND'
for i in range(16):
    c=sph(f'cloud{i}',(DX+random.uniform(-80,80),random.uniform(18,58),random.uniform(52,72)),
          random.uniform(3.5,6.5),cloudm,seg=20); c.scale=(1.8,1.0,0.38)
# Earth cloud shell + atmosphere rim
cl=sph('EarthClouds',(EX,0,26),24.5,texmat('clouds',f"{TEX}/earth-clouds-8k.jpg" if os.path.exists(f"{TEX}/earth-clouds-8k.jpg") else f"{ROOT}/assets-space/earth-9plus/textures/earth-clouds-8k.jpg",rough=1),seg=48)
clm=cl.data.materials[0]; clm.blend_method='BLEND'
nt=clm.node_tree; b=nt.nodes['Principled BSDF']
texn=[n for n in nt.nodes if n.type=='TEX_IMAGE'][0]
nt.links.new(texn.outputs['Color'],b.inputs['Alpha']); b.inputs['Alpha'].default_value=0.75
atm=sph('Atmosphere',(EX,0,26),25.6,mat('atm',(0.30,0.55,1.0),1,alpha=0.07,emit=(0.30,0.55,1.0),emit_s=0.55),seg=48)
atm.data.materials[0].blend_method='BLEND'
# Sun corona shell + asteroid belt + planet labels
cor=sph('Corona',(OX,0,OZ),21,mat('corona',(1.0,0.62,0.20),1,alpha=0.09,emit=(1.0,0.58,0.16),emit_s=1.1),seg=40)
cor.data.materials[0].blend_method='BLEND'
verts=[(OX+57*math.cos(a),57*math.sin(a),OZ+random.gauss(0,1.4)) for a in [random.uniform(0,6.283) for _ in range(900)]]
me=bpy.data.meshes.new('belt'); me.from_pydata(verts,[],[]); me.update()
belt=bpy.data.objects.new('AsteroidBelt',me); sc.collection.objects.link(belt); belt.instance_type='VERTS'
_rock=sph('RockInst',(0,0,0),0.34,speckle('rock',(0.30,0.26,0.22),(0.55,0.48,0.40),30),seg=8); _rock.parent=belt
for name,tx,rad,r,speed in PLANETS:
    label(name,(OX+rad*0.72,-rad*0.72,OZ+r+3.2),2.0,(0.85,0.92,1.0))

# ---------- BALL: felt + seam texture, travels & grows ----------
ball_mat=bpy.data.materials.new('felt'); ball_mat.use_nodes=True; nt=ball_mat.node_tree
b=nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value=1.0
b.inputs['Sheen Weight'].default_value=0.7; 
tc=nt.nodes.new('ShaderNodeTexCoord'); nz=nt.nodes.new('ShaderNodeTexNoise')
nz.inputs['Scale'].default_value=55; nz.inputs['Detail'].default_value=3
ramp=nt.nodes.new('ShaderNodeValToRGB')
ramp.color_ramp.elements[0].color=(0.22,0.52,0.01,1); ramp.color_ramp.elements[1].color=(0.42,0.78,0.04,1)
b.inputs['Emission Color'].default_value=(0.18,0.42,0.02,1); b.inputs['Emission Strength'].default_value=0.22
nt.links.new(tc.outputs['Object'],nz.inputs['Vector']); nt.links.new(nz.outputs['Fac'],ramp.inputs['Fac'])
nt.links.new(ramp.outputs['Color'],b.inputs['Base Color'])
bump=nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value=0.35
nt.links.new(nz.outputs['Fac'],bump.inputs['Height']); nt.links.new(bump.outputs['Normal'],b.inputs['Normal'])
ball=sph('BALL',(0,0,1.2),1.0,ball_mat,seg=64)
# seam: two warped torus curves hugging sphere (parented, scale with ball)
for k,phase in enumerate((0,math.pi)):
    cu=bpy.data.curves.new(f'seam{k}','CURVE'); cu.dimensions='3D'; cu.bevel_depth=0.035; cu.bevel_resolution=3
    sp=cu.splines.new('POLY'); pts=72; sp.points.add(pts-1)
    for i in range(pts):
        a=i/pts*2*math.pi; lat=0.62*math.sin(a+phase)
        sp.points[i].co=(math.cos(lat)*math.cos(a),math.cos(lat)*math.sin(a),math.sin(lat),1)
    sp.use_cyclic_u=True
    so=bpy.data.objects.new(f'Seam{k}',cu); sc.collection.objects.link(so)
    so.data.materials.append(M['white']); so.parent=ball
# ---------- camera + ball path (continuous, sampled smooth) ----------
# keyframes: frame, ball_loc, ball_radius, cam_loc
KEYS=[
 (1,   (0,0,1.3),        0.55, (-13,-19,9)),
 (48,  (8,0,3.5),        2.2,  (-16,-30,17)),
 (96,  (SX,0,9),         7.5,  (SX-42,-72,42)),
 (150, (DX-6,4,20),      15,   (DX-72,-118,72)),
 (198, (EX+40,4,26),     22,   (EX+6,-128,62)),
 (246, (OX+6,-58,OZ+6),  15,   (OX-30,-185,120)),
 (294, (OX+6,-58,OZ+6),  21,   (OX+95,-215,150)),
 (336, (STX+18,-52,52),  27,   (STX+10,-235,130)),
 (384, (GX+62,-66,GZ-6),    30,   (GX-10,-290,165)),
]
def smooth(t): return t*t*(3-2*t)
def interp(f):
    for i in range(len(KEYS)-1):
        f0,b0,r0,c0=KEYS[i]; f1,b1,r1,c1=KEYS[i+1]
        if f0<=f<=f1:
            u=smooth((f-f0)/(f1-f0))
            ball_loc=tuple(b0[j]+(b1[j]-b0[j])*u for j in range(3))
            # exponential radius growth (doubling feel), never shrinks
            r=r0*(r1/r0)**u
            # camera: lerp + orbit sway for parallax
            cam=tuple(c0[j]+(c1[j]-c0[j])*u for j in range(3))
            sway=math.sin(f/384*math.pi*3)*6
            return ball_loc,r,(cam[0]+sway,cam[1],cam[2]+math.sin(f/384*math.pi*2)*4)
    return KEYS[-1][1],KEYS[-1][2],KEYS[-1][3]
cam_data=bpy.data.cameras.new('Cam'); cam_data.lens=34; cam_data.clip_end=3000
cam=bpy.data.objects.new('Cam',cam_data); sc.collection.objects.link(cam); sc.camera=cam
target=bpy.data.objects.new('Target',None); sc.collection.objects.link(target)
con=cam.constraints.new('TRACK_TO'); con.target=target; con.track_axis='TRACK_NEGATIVE_Z'; con.up_axis='UP_Y'
for f in range(1,385,4):
    bl,r,cl=interp(f)
    ball.location=bl; ball.scale=(r,r,r); ball.rotation_euler=(0.3,f*0.012,f*0.02)
    ball.keyframe_insert('location',frame=f); ball.keyframe_insert('scale',frame=f)
    ball.keyframe_insert('rotation_euler',frame=f)
    cam.location=cl; cam.keyframe_insert('location',frame=f)
    target.location=(bl[0],bl[1],bl[2]+r*0.15); target.keyframe_insert('location',frame=f)
# earth/moon/sun slow rotation
for obj,sp in [(earth,0.9),(moon,0.4),(sun,0.25)]:
    obj.rotation_euler=(0.15,0,0); obj.keyframe_insert('rotation_euler',frame=1)
    obj.rotation_euler=(0.15,0,sp); obj.keyframe_insert('rotation_euler',frame=384)
out=os.environ.get("TENNIS_OUT",f"{ROOT}/anim-v5"); os.makedirs(f"{out}/frames",exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=f"{out}/scene-v5.blend")
if MODE=='stills':
    for f in [1,48,96,150,198,246,294,336,384]:
        sc.frame_set(f); sc.render.filepath=f"{out}/still-{f:03d}.png"
        bpy.ops.render.render(write_still=True); print('still',f)
elif MODE=='anim':
    sc.render.filepath=f"{out}/frames/"; sc.render.image_settings.file_format='PNG'
    bpy.ops.render.render(animation=True)
print('DONE',MODE)
