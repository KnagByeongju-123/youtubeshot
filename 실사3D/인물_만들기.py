"""MPFB2 로 오리지널 사람(3D) 만들고 캐릭터 시트(앞·왼옆·오른옆·뒤, 흰 바탕) 찍기
먼저: bash 실사3D/준비.sh
사용: BLENDER_USER_RESOURCES=$PWD/models/blender_user .bpy_venv/bin/python -I 실사3D/인물_만들기.py \
        <이름> <머리> <옷> <신발> <결과폴더> '<추가 JSON>'
  머리: bob01 bob02 long01 ponytail01 braid01 short01~04 afro01 (data/hair)
  옷:   여러 벌은 + 로 (예 toigo_fisherman_sweater+toigo_long_full_skirt), 옷마다 색은 추가 JSON "옷색". female_elegantsuit01(줄무늬 셔츠+치마, 사무실용) female_casualsuit01·02 female_sportsuit01 male_* (data/clothes)
  신발: shoes01(갈색 구두) shoes03(검은 부츠) shoes04(검은 구두) shoes02·05·06(운동화) — 흰 양말이 붙어 있어 shoes_color 로 함께 칠함
  추가 JSON 예: {"samples":40,"suit_color":[0.012,0.018,0.05],"hair_mul":[0.25,0.2,0.18],"ph":{"age":0.55},
                 "skin":"young_asian_female","gender":"female"}
  결과: <폴더>/<이름>_0~3.png(투명 바탕) + <이름>.blend (영상 장면에서 불러 씀)
  흰 바탕 시트: ffmpeg -f lavfi -i color=white:s=2240x1120 -i 이름_0.png -i 이름_1.png -i 이름_2.png -i 이름_3.png \
        -filter_complex "[1][2][3][4]hstack=4[h];[0][h]overlay" -frames:v 1 이름_시트.jpg
"""
import bpy,sys,json,math,mathutils,os
import addon_utils; addon_utils.enable('bl_ext.user_default.mpfb',default_set=True)
from bl_ext.user_default.mpfb.services.humanservice import HumanService
DATA=os.environ['BLENDER_USER_RESOURCES']+'/extensions/.user/user_default/mpfb/data'
name,hair,suit,shoes,outdir=sys.argv[1:6]
extra=json.loads(sys.argv[6]) if len(sys.argv)>6 else {}
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
info=HumanService._create_default_human_info_dict()
info["phenotype"].update({"gender":0.0 if extra.get("gender","female")=="female" else 1.0,"age":0.5,"muscle":0.45,"weight":0.42,"height":0.55,"proportions":0.7,"cupsize":0.45,"race":{"asian":1.0,"caucasian":0.0,"african":0.0}})
info["phenotype"].update(extra.get("ph",{}))
# 얼굴·몸 세부 모양 (MakeHuman targets, CC0): "targets":{"l-eye-scale-incr":0.3,...}. 'l-' 로 시작하면 'r-' 도 같은 값(양쪽 대칭)
# 미녀 얼굴 묶음: "얼굴":"미녀" (사용자 2026-12-03 '동양미녀로') — 눈 조금 크게, 갸름한 턱·V라인, 작고 오똑한 코, 도톰한 입술, 가는 목
BEAUTY={"l-eye-scale-incr":0.4,"l-eye-height2-incr":0.4,"l-eye-height1-incr":0.2,"l-eye-corner1-up":0.15,"l-eye-corner2-up":0.1,"mouth-angles-up":0.3,"eyebrows-trans-up":0.15,"head-oval":0.5,"chin-width-decr":0.35,"chin-triangle":0.25,
        "l-cheek-volume-decr":0.25,"nose-scale-horiz-decr":0.3,"nose-point-width-decr":0.3,"nose-point-up":0.15,"nose-nostrils-width-decr":0.25,
        "mouth-lowerlip-volume-incr":0.2,"mouth-cupidsbow-incr":0.25,"mouth-scale-horiz-decr":0.1,"neck-scale-horiz-decr":0.2}
tg=dict(BEAUTY) if extra.get("얼굴")=="미녀" else {}
tg.update(extra.get("targets",{}))
for k,v in list(tg.items()):
    if k.startswith("l-"): tg.setdefault("r-"+k[2:],v)
info["targets"]=[{"target":k,"value":float(v)} for k,v in tg.items()]
# MakeHuman 설정 파일(.mhm)의 몸·얼굴 값을 그대로 씀: "mhm":"<파일>" (사용자 2026-12-03 동양 여성 5종 zip). 머리·옷·피부는 아래 값으로 새로 입힘
if extra.get("mhm"):
    info["targets"]=[]
    for ln in open(extra["mhm"],encoding="utf-8"):
        if ln.startswith("modifier "): HumanService._parse_mhm_modifier_line(info,ln.strip())
    info["phenotype"].update(extra.get("ph",{}))
    print("mhm 불러옴:",extra["mhm"],info["phenotype"],len(info["targets"]),"개 얼굴 모양")
info.update({"name":name,"eyes":"high-poly/high-poly.mhclo","eyebrows":f"{extra.get('눈썹','eyebrow001')}/{extra.get('눈썹','eyebrow001')}.mhclo","eyelashes":"eyelashes01/eyelashes01.mhclo",
 "teeth":"teeth_base/teeth_base.mhclo","tongue":"tongue01/tongue01.mhclo","hair":f"{hair}/{hair}.mhclo",
 "clothes":[f"{s}/{s}.mhclo" for s in suit.split("+")]+[f"{shoes}/{shoes}.mhclo"],"skin_mhmat":f"{extra.get('skin','young_asian_female')}/{extra.get('skin','young_asian_female')}.mhmat",
 "skin_material_type":"ENHANCED_SSS","rig":"default"})
st=HumanService.get_default_deserialization_settings(); st["subdiv_levels"]=1
body=HumanService.deserialize_from_dict(info,st)
sc=bpy.context.scene
# 옷 겹침 고치기(사용자 2026-12-04 버스킹 옷: 스웨터 가슴으로 살이, 티셔츠로 바지 허리가 비쳐 나옴):
#   '+' 로 이은 옷은 앞의 것이 바깥 — 각 옷 점이 몸·뒤에 오는 옷보다 안쪽이면 그 겉면 바깥으로 '겹침여유'(m) 만큼 밀어냄
def fix_layers():
    from mathutils.bvhtree import BVHTree
    items=suit.split("+")
    def mesh_of(nm): return next((o for o in sc.objects if o.type=='MESH' and o.name.lower().endswith(nm.lower())),None)
    bm=next((o for o in sc.objects if o.type=='MESH' and o.name.endswith('.body')),None)
    off=[]
    for o in [bm]+[mesh_of(s) for s in items]:
        if o is None: continue
        for m in o.modifiers:
            if m.type in ('MASK','SUBSURF') and m.show_viewport: m.show_viewport=False; off.append(m)
    dg=bpy.context.evaluated_depsgraph_get()
    def bvh(o):
        oe=o.evaluated_get(dg); me=oe.to_mesh(); M=o.matrix_world
        t=BVHTree.FromPolygons([M@v.co for v in me.vertices],[tuple(p.vertices) for p in me.polygons]); oe.to_mesh_clear(); return t
    MARGIN=float(extra.get("겹침여유",0.006))
    # 아래옷(뒤에 오는 옷) 중 윗옷 밑단보다 3cm 넘게 위(윗옷에 완전히 가려지는 허리)는 잘라 냄 → 윗옷 밖으로 비치지 않음
    #   (몸에 붙이거나 윗옷을 크게 밀어내는 방법은 점이 남거나 윗옷이 울퉁불퉁해졌음, 2026-12-04)
    top=mesh_of(items[0])
    # 윗옷 밑단 늘이기(기본 4cm): 아래옷 허리를 넉넉히 덮어 틈·점이 안 보이게 (바지는 다리를 벌리면 허리가 올라옴, 2026-12-04)
    DROP=float(extra.get("윗옷늘이기",0.04))
    if top is not None and len(items)>1 and DROP>0:
        M=top.matrix_world; Mi=M.inverted(); zs=[(M@v.co).z for v in top.data.vertices]; h0=min(zs); z0=h0+0.15
        for v in top.data.vertices:
            p=M@v.co
            if p.z<z0: p.z=z0-(z0-p.z)*(z0-h0+DROP)/(z0-h0); v.co=Mi@p
        top.data.update()
    if top is not None and len(items)>1 and not extra.get("넣어입기"):
        import bmesh
        HUG=set()
        hem=min((top.matrix_world@v.co).z for v in top.data.vertices)+float(extra.get("허리자름여유",0.07))
        for s in items[1:]:
            o=mesh_of(s)
            if o is None or o.data.shape_keys: continue
            M=o.matrix_world; b=bmesh.new(); b.from_mesh(o.data)
            dv=[v for v in b.verts if (M@v.co).z>hem]
            # 남는 허리(윗옷 밑단 1cm 위 ~ 자르는 높이)는 몸에 바짝(3mm) 붙여 윗옷을 뚫지 않게
            tb=bvh(bm); lo=hem-float(extra.get("허리자름여유",0.07))+0.01
            for v in b.verts:
                p=M@v.co
                if lo<p.z<=hem:
                    loc,nr,_,d=tb.find_nearest(p,0.08)
                    if loc is not None: v.co=M.inverted()@(loc+nr*0.003)
            globals()['_HUG_LO']=lo
            bmesh.ops.delete(b,geom=dv,context='VERTS'); b.to_mesh(o.data); b.free(); o.data.update(); print("가려진 허리 자름:",s,len(dv))
    for i,s in reversed(list(enumerate(items))):
        o=mesh_of(s)
        if o is None: continue
        under=[bvh(x) for x in [bm]+[mesh_of(u) for u in items[i+1:]] if x is not None]
        M=o.matrix_world; Mi=M.inverted(); n=0
        LO=globals().get("_HUG_LO") if i>0 else None
        for it in range(3):
            for v in o.data.vertices:
                p=M@v.co
                if LO is not None and p.z>LO: continue   # 몸에 붙인 허리는 그대로
                for tr in under:
                    loc,nr,_,d=tr.find_nearest(p,0.05)
                    if loc is None: continue
                    sd=(p-loc).dot(nr)
                    if sd<MARGIN: p=p+nr*(MARGIN-sd); n+=1
                v.co=Mi@p
        o.data.update(); print("겹침 고침:",s,n)
    for m in off: m.show_viewport=True
if extra.get("겹침고치기", "+" in suit): fix_layers()   # 그림옷(앵커 정장 등)은 이미 몸에 맞아 "겹침고치기": false — 켜면 어깨·허리가 부풀고 허리에 틈
# 표정(ARKit 얼굴 움직임 faceunits01, CC0): "표정":{"eyeSquintLeft":0.4,...} 또는 "표정":"미소눈" (사용자 2026-12-03 '눈은 미소띤 눈으로')
#   Left 로 끝나는 이름은 Right 도 같은 값. 속눈썹·눈썹·이도 같이 움직이게 interpolate
EXPR={"미소눈":{"eyeSquintLeft":0.45,"cheekSquintLeft":0.4,"eyeBlinkLeft":0.12}}
ex=extra.get("표정")
if ex:
    ex=dict(EXPR.get(ex,{})) if isinstance(ex,str) else dict(ex)
    for k,v in list(ex.items()):
        if k.endswith("Left"): ex.setdefault(k[:-4]+"Right",v)
    from bl_ext.user_default.mpfb.services.faceservice import FaceService
    bm=body if body is not None and getattr(body,"type","")=="MESH" else next(o for o in bpy.data.objects if o.name.endswith('.body'))
    FaceService.load_targets(bm,load_microsoft_visemes=False,load_arkit_faceunits=True); FaceService.interpolate_targets(bm)
    for o in bpy.data.objects:
        if o.type!='MESH' or not o.data.shape_keys: continue
        for kb in o.data.shape_keys.key_blocks:
            for k,v in ex.items():
                if kb.name.endswith(k): kb.value=v
    print("표정:",ex)
# 팔 내리기: 기본은 A자로 벌린 자세 → upperarm01 을 Z축으로 -32도 (+ 쪽은 T자로 올라감)
rig=next((o for o in sc.objects if o.type=='ARMATURE'),None)
if rig:
    for side,sgn in (("l",1),("r",-1)):
        for bn in (f"upperarm01.{side.upper()}",):
            b=rig.pose.bones.get(bn)
            if b: b.rotation_mode='XYZ'; b.rotation_euler=[math.radians(sgn*extra.get('arm',-32)) if k==extra.get('axis',2) else 0 for k in range(3)]
    bpy.context.view_layer.update()
def insert_mul(mat,col,replace=False):
    nt=mat.node_tree; bsdf=next((n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'),None)
    if bsdf is None:   # 머리 전용 재질(bob01·short 등, Principled 없음): 색 그림이 나가는 곳마다 곱하기를 끼움
        for tx in [n for n in nt.nodes if n.type=='TEX_IMAGE']:
            for l in [l for l in tx.outputs['Color'].links if l.to_node.type!='NORMAL_MAP']:
                m=nt.nodes.new('ShaderNodeMix'); m.data_type='RGBA'; m.blend_type='MULTIPLY'; m.inputs['Factor'].default_value=1
                to=l.to_socket; nt.links.remove(l); nt.links.new(tx.outputs['Color'],m.inputs[6]); m.inputs[7].default_value=(*col,1); nt.links.new(m.outputs[2],to)
        return
    inp=bsdf.inputs['Base Color']
    if replace or not inp.links:
        for l in list(inp.links): nt.links.remove(l)
        inp.default_value=(*col,1); return
    src=inp.links[0].from_socket; m=nt.nodes.new('ShaderNodeMix'); m.data_type='RGBA'; m.blend_type='MULTIPLY'; m.inputs['Factor'].default_value=1
    nt.links.new(src,m.inputs[6]); m.inputs[7].default_value=(*col,1); nt.links.new(m.outputs[2],inp)
for o in sc.objects:
    if o.type!='MESH' or not o.data.materials: continue
    mat=o.data.materials[0]; n=o.name.lower()
    if hair in n: insert_mul(mat,extra.get('hair_mul',(0.35,0.3,0.28)))
    if any(s.lower() in n for s in suit.split("+")) and 'suit_color' in extra: insert_mul(mat,extra['suit_color'],replace=True)
    for s,col in extra.get('옷색',{}).items():   # 옷마다 색: {"toigo_wool_pants":[0.05,0.08,0.18]} (단색으로 칠함)
        if s.lower() in n: insert_mul(mat,col,replace=True)
    if shoes in n: insert_mul(mat,extra.get('shoes_color',(0.025,0.025,0.03)),replace=True)
    if 'high-poly' in n:
        for nd in mat.node_tree.nodes:
            if nd.type=='TEX_IMAGE' and nd.image:
                nd.image=bpy.data.images.load(DATA+'/eyes/materials/brown_eye.png')
                if extra.get('눈색')=='흑갈색':   # 붉은 갈색 눈동자를 짙은 흑갈색으로 (흰자는 그대로) — 여자모델4번 눈 참조
                    import numpy as np
                    im=nd.image.copy(); px=np.array(im.pixels[:],dtype=np.float32).reshape(-1,4)
                    mx_=px[:,:3].max(1); mn_=px[:,:3].min(1); sat=(mx_-mn_)/np.maximum(mx_,1e-4)
                    k=np.clip((sat-0.12)/0.2,0,1)[:,None]
                    g_=px[:,:3].mean(1,keepdims=True); dark=(px[:,:3]*0.4+g_*0.6)*np.array([0.62,0.5,0.42])
                    px[:,:3]=px[:,:3]*(1-k)+dark*k; im.pixels[:]=px.ravel(); im.pack(); nd.image=im
meshes=[o for o in sc.objects if o.type=='MESH' and not o.hide_render]
pts=[o.matrix_world@mathutils.Vector(c) for o in meshes for c in o.bound_box]
mn=mathutils.Vector([min(p[i] for p in pts) for i in range(3)]);mx=mathutils.Vector([max(p[i] for p in pts) for i in range(3)])
H=mx.z-mn.z; c=mathutils.Vector((0,0,mn.z+H/2))
w=bpy.data.worlds.new("w"); sc.world=w; w.use_nodes=True; bg=w.node_tree.nodes["Background"]; bg.inputs[0].default_value=(1,1,1,1); bg.inputs[1].default_value=0.5; sc.render.film_transparent=True
cam=bpy.data.objects.new("cam",bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera=cam
cam.data.type='ORTHO'; cam.data.ortho_scale=H*1.08
for nm,loc,en in (("key",(-2,-3,3),350),("fill",(3,-2,2),120),("back",(0,4,3),250)):
    L=bpy.data.objects.new(nm,bpy.data.lights.new(nm,"AREA")); L.data.energy=en; L.data.size=3; L.location=loc
    L.rotation_euler=(c-L.location).to_track_quat('-Z','Y').to_euler(); sc.collection.objects.link(L)
sc.render.engine='CYCLES'; sc.cycles.device='CPU'; sc.cycles.samples=int(extra.get("samples",48)); sc.cycles.use_denoising=True
sc.render.resolution_x=560; sc.render.resolution_y=1120
os.makedirs(outdir,exist_ok=True)
for i,(vn,ang) in enumerate((("앞",0),("왼옆",90),("오른옆",-90),("뒤",180))[:int(extra.get("nviews",4))]):
    t=math.radians(ang); d=10
    cam.location=(c.x+d*math.sin(t),c.y-d*math.cos(t),c.z)
    cam.rotation_euler=(c-cam.location).to_track_quat('-Z','Y').to_euler()
    sc.render.filepath=f"{outdir}/{name}_{i}.png"; bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=f"{outdir}/{name}.blend")
print("DONE",name,H)
