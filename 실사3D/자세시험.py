"""MPFB(MakeHuman) 인물 .blend 에 자세를 잡아 찍어 보기 — 관절이 자세대로 꺾이는지 확인용 (사용자 2026-12-04 다리 꼰 연주·스케이트보드·경사대 점프)
사용: .bpy_venv/bin/python -I 실사3D/자세시험.py <인물.blend> <자세: 다리꼰연주|스케이트보드|점프> <결과 이름> → <결과>_0..2.png(정면·오른쪽·왼쪽) + .blend
방법: 뼈마다 "이 방향을 가리켜라"(aim, 앞 = -Y, 인물 왼쪽 = +X, 위 = +Z)로 잡음. 기타·보드·쿼터파이프는 시험용 단순 모형
알아 둔 것: 긴 치마(toigo_long_full_skirt)는 다리를 움직이면 풍선처럼 부풀어 다리를 가림 → 다리 자세는 바지 차림으로 보거나 천 흉내(cloth) 필요
"""
import bpy,sys,math
from mathutils import Vector as V, Matrix, Quaternion
src,pose,out=sys.argv[-3:]
bpy.ops.wm.open_mainfile(filepath=src); sc=bpy.context.scene
rig=next(o for o in sc.objects if o.type=='ARMATURE'); P=rig.pose.bones
for o in list(sc.objects):
    if o.type in('CAMERA','LIGHT'): bpy.data.objects.remove(o)
def up(): bpy.context.view_layer.update()
def aim(n,d):
    up(); pb=P[n]; M=pb.matrix.copy(); cur=(M.to_3x3()@V((0,1,0))).normalized()
    q=cur.rotation_difference(V(d).normalized()); R=(q.to_matrix()@M.to_3x3()).to_4x4(); R.translation=M.translation; pb.matrix=R
def turn(n,axis,deg):
    up(); pb=P[n]; M=pb.matrix.copy(); q=Quaternion(V(axis),math.radians(deg))
    R=(q.to_matrix()@M.to_3x3()).to_4x4(); R.translation=M.translation; pb.matrix=R
def leg(s,thigh,shin,foot):
    for b in("upperleg01","upperleg02"): aim(f"{b}.{s}",thigh)
    for b in("lowerleg01","lowerleg02"): aim(f"{b}.{s}",shin)
    aim(f"foot.{s}",foot)
def arm(s,ua,la,wr=None):
    for b in("upperarm01","upperarm02"): aim(f"{b}.{s}",ua)
    for b in("lowerarm01","lowerarm02"): aim(f"{b}.{s}",la)
    if wr: aim(f"wrist.{s}",wr)
def mat(nm,col,rough=0.5):
    m=bpy.data.materials.new(nm); m.use_nodes=True; b=m.node_tree.nodes["Principled BSDF"]; b.inputs[0].default_value=(*col,1); b.inputs["Roughness"].default_value=rough; return m
def prim(kind,loc,scale,rot=(0,0,0),m=None,**kw):
    getattr(bpy.ops.mesh,"primitive_"+kind+"_add")(location=loc,rotation=rot,**kw); o=bpy.context.object; o.scale=scale
    if m: o.data.materials.append(m)
    bpy.ops.object.shade_smooth(); return o
def bone_tail(n): up(); return rig.matrix_world@P[n].tail
def bone_head(n): up(); return rig.matrix_world@P[n].head
props=[]
if pose=="다리꼰연주":
    SEAT=0.48
    for b in("spine03","spine02"): aim(b,(0,-0.12,1))
    for b in("neck01","neck02","neck03"): aim(b,(0.05,-0.3,1))
    aim("head",(0.1,-0.35,1))
    leg("L",(0.12,-1,0.04),(0.03,0.12,-1),(0,-1,-0.35))
    leg("R",(0.32,-1,0.2),(0.3,0.02,-1),(0.15,-0.75,-0.6))
    arm("R",(-0.3,-0.3,-0.9),(0.55,-0.55,-0.45),(0.6,-0.5,-0.6))
    arm("L",(0.45,-0.55,-0.7),(0.6,-0.65,0.45),(0.7,-0.3,0.65))
    up(); pel=bone_head("upperleg01.L"); rig.location.z+=SEAT+0.07-pel.z; rig.location.y+=0.05; up()
    wood=mat("wood",(0.35,0.2,0.1),0.45)
    prim("cylinder",(0,0.02,SEAT/2),(0.2,0.2,SEAT/2),m=mat("seat",(0.12,0.1,0.09)),vertices=32)
    # 간단한 통기타: 몸통(납작한 공 두 개) + 목
    hipz=SEAT+0.07; c=V((-0.04,-0.24,hipz+0.17)); ang=-0.45
    g=[prim("uv_sphere",c+V((-0.07,0,-0.04)),(0.2,0.05,0.18),m=wood,segments=32,ring_count=16),
       prim("uv_sphere",c+V((0.1,0,0.04)),(0.15,0.05,0.13),m=wood,segments=32,ring_count=16),
       prim("cube",c+V((0.42,0,0.22)),(0.24,0.022,0.025),rot=(0,ang,0),m=mat("neck",(0.18,0.1,0.05)))]
    hole=prim("cylinder",c+V((0.02,-0.052,0.0)),(0.045,0.045,0.003),rot=(math.pi/2,0,0),m=mat("hole",(0.02,0.015,0.01)),vertices=32)
    for o in g[:2]: o.rotation_euler=(0,ang,0)
    CAMS=[(0,-3.2,0.9,0),(1.9,-2.6,1.0,0),(-1.9,-2.6,1.0,0)]
elif pose=="스케이트보드":
    DECK=0.11
    for b in("spine03","spine02"): aim(b,(0.06,-0.15,1))
    leg("L",(0.32,-0.25,-0.92),(0.08,0.25,-1),(0.05,-1,-0.2))
    leg("R",(-0.32,-0.25,-0.92),(-0.08,0.25,-1),(-0.05,-1,-0.2))
    arm("L",(1,-0.15,-0.35),(1,-0.3,-0.05)); arm("R",(-1,0.1,-0.45),(-0.9,0.15,-0.3))
    turn("head",(0,0,1),55); turn("neck02",(0,0,1),15)
    up(); fz=min(bone_tail("lowerleg02.L").z,bone_tail("lowerleg02.R").z); rig.location.z+=DECK+0.035-fz; up()
    fx=(bone_tail("lowerleg02.L").x+bone_tail("lowerleg02.R").x)/2; fy=(bone_tail("lowerleg02.L").y+bone_tail("lowerleg02.R").y)/2
    deck=prim("cube",(fx,fy-0.03,DECK),(0.41,0.11,0.008),m=mat("deck",(0.08,0.08,0.09),0.8))
    for dx in(-0.28,0.28):
        prim("cube",(fx+dx,fy-0.03,DECK-0.03),(0.03,0.08,0.02),m=mat("truck",(0.6,0.6,0.62),0.3))
        for dy in(-0.085,0.085): prim("cylinder",(fx+dx,fy-0.03+dy,0.028),(0.028,0.028,0.02),rot=(math.pi/2,0,0),m=mat("wheel",(0.9,0.85,0.6),0.4),vertices=24)
    CAMS=[(0,-3.2,0.9,0),(2.0,-2.5,1.0,0),(-2.0,-2.5,1.0,0)]
elif pose=="점프":
    for b in("spine05","spine04"): aim(b,(0.05,-0.3,1))
    for b in("spine03","spine02"): aim(b,(0.08,-0.4,1))
    leg("L",(0.3,-0.8,-0.5),(0.1,0.55,-0.85),(0.1,-1,-0.1))
    leg("R",(-0.3,-0.8,-0.5),(-0.1,0.55,-0.85),(-0.1,-1,-0.1))
    arm("R",(-0.05,-0.55,-0.85),(0.15,-0.35,-0.95))
    arm("L",(0.85,-0.1,0.45),(0.7,-0.15,0.7))
    turn("head",(0,0,1),45); turn("neck02",(0,0,1),10); turn("head",(1,0,0),-15)
    up(); FZ=2.15
    fz=min(bone_tail("lowerleg02.L").z,bone_tail("lowerleg02.R").z); rig.location.z+=FZ-fz; up()
    a=bone_tail("lowerleg02.R"); b=bone_tail("lowerleg02.L"); mid=(a+b)/2; d=(b-a); d.y=0; d.normalize()
    rotY=-math.atan2(d.z,d.x)
    deckm=mat("deck",(0.08,0.08,0.09),0.8)
    deck=prim("cube",(mid.x,mid.y-0.03,mid.z-0.045),(0.41,0.11,0.008),rot=(0,rotY,0),m=deckm)
    for dx in(-0.28,0.28):
        for dy in(-0.085,0.085):
            off=V((dx,dy,-0.06)); off.rotate(deck.rotation_euler)
            prim("cylinder",deck.location+off,(0.028,0.028,0.02),rot=(math.pi/2,0,0),m=mat("wheel",(0.9,0.85,0.6),0.4),vertices=24)
    # 쿼터파이프(곡면 경사대): 반지름 2m, +X 쪽으로 휘어 올라감, 끝(코핑) 근처 위 공중에 사람
    import bmesh
    R=2.0; X0=-1.55; W=3.2; bm=bmesh.new(); prof=[]
    N=24
    for i in range(N+1):
        tt=math.radians(82*i/N); prof.append((X0+R*math.sin(tt),R*(1-math.cos(tt))))
    prof=[(X0-3,0)]+prof+[(prof[-1][0]+0.02,prof[-1][1]),(prof[-1][0]+1.6,prof[-1][1])]
    vs=[[bm.verts.new((x,y,z)) for (x,z) in prof] for y in(-W/2,W/2)]
    for i in range(len(prof)-1): bm.faces.new((vs[0][i],vs[0][i+1],vs[1][i+1],vs[1][i]))
    me=bpy.data.meshes.new("ramp"); bm.to_mesh(me); ramp=bpy.data.objects.new("ramp",me); sc.collection.objects.link(ramp)
    me.materials.append(mat("ramp",(0.55,0.45,0.32),0.6))
    cx=prof[-2][0]; prim("cylinder",(cx,0,prof[-2][1]+0.03),(0.03,0.03,W/2),rot=(math.pi/2,0,0),m=mat("coping",(0.7,0.7,0.72),0.25),vertices=16)
    for y in(-W/2,W/2): pass
    CAMS=[(0,-6.5,1.6,0),(3.2,-5.2,1.8,0),(-3.0,-4.6,2.6,0)]
up()
floor=prim("plane",(0,0,0),(6,6,1),m=mat("floor",(0.85,0.85,0.85),0.9)); floor.is_shadow_catcher=(pose!="점프")
w=bpy.data.worlds.new("w"); sc.world=w; w.use_nodes=True; w.node_tree.nodes["Background"].inputs[0].default_value=(1,1,1,1); w.node_tree.nodes["Background"].inputs[1].default_value=0.6
sc.render.film_transparent=True
for nm,loc,en in(("key",(-2,-3,3.5),400),("fill",(3,-2,2),150),("back",(0,4,3),250)):
    L=bpy.data.objects.new(nm,bpy.data.lights.new(nm,"AREA")); L.data.energy=en; L.data.size=3; L.location=loc
    L.rotation_euler=(V((0,0,0.8))-L.location).to_track_quat('-Z','Y').to_euler(); sc.collection.objects.link(L)
cam=bpy.data.objects.new("cam",bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera=cam; cam.data.lens=50 if pose!="점프" else 32
sc.render.engine='CYCLES'; sc.cycles.device='CPU'; sc.cycles.samples=32; sc.cycles.use_denoising=True
sc.render.resolution_x=700; sc.render.resolution_y=1000
tgt=V((0,-0.1,{"스케이트보드":0.85,"점프":1.6}.get(pose,0.78)))
for i,(x,y,z,_) in enumerate(CAMS):
    cam.location=(x,y,z); cam.rotation_euler=(tgt-cam.location).to_track_quat('-Z','Y').to_euler()
    sc.render.filepath=f"{out}_{i}.png"; bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=out+".blend"); print("DONE",pose)
