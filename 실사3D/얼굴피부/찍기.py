"""얼굴피부_입히기 ① (블렌더): 모델 얼굴을 정면 평행 카메라로 찍고(model_front.png), 몸 그물(UV·3D 자리·법선, mesh.npz)과 지금 피부 그림(skin_now.png)을 꺼냄
   사용: .bpy_venv/bin/python -I 실사3D/얼굴피부/찍기.py -- <모델.blend> <폴더> [--속눈썹숨김]
   --속눈썹숨김: 속눈썹을 숨기고 model_front_nolash.png 만 찍음(얼굴대조표.py 가 눈 윤곽을 그림에서 바로 찾을 때 — 속눈썹이 눈 끝을 가려 점 찾기가 틀림)
   --눈마스크: 눈알만 흰색·나머지 검정으로 model_front_eyemask.png 만 찍음(같은 카메라) = 눈꺼풀 사이로 보이는 눈 뜬 모양 그대로
              (얼굴대조표.py 의 눈 기준, 사용자 2026-12-15 '눈 형태 기준을 만들어야겠어' — 흰자 색으로 오리면 눈 끝 그늘·분홍 살이 빠져 눈이 짧게 나옴)"""
import bpy, sys, numpy as np, mathutils, json
a=sys.argv[sys.argv.index("--")+1:]; blend,out=a[0],a[1]
bpy.ops.wm.open_mainfile(filepath=blend); sc=bpy.context.scene
arm=next(o for o in bpy.data.objects if o.type=="ARMATURE"); h=arm.matrix_world@arm.pose.bones["head"].head
c=h+mathutils.Vector((0,0,0.035)); SCALE=0.32; W=1024
for o in bpy.data.objects:
    n=o.name.lower()
    if o.type=="CURVES" or "머리밑" in o.name or any(k in n for k in ("hair","bob","dress","skirt","flats")): o.hide_render=True
NOLASH="--속눈썹숨김" in a or "--눈마스크" in a; MASK="--눈마스크" in a
if NOLASH:
    for o in bpy.data.objects:
        if "eyelash" in o.name.lower(): o.hide_render=True
body=next(o for o in bpy.data.objects if o.type=="MESH" and o.name.endswith(".body"))
sc.render.film_transparent=False; sc.render.engine="CYCLES"; sc.cycles.samples=16; sc.cycles.use_denoising=True; sc.render.resolution_x=sc.render.resolution_y=W
w=bpy.data.worlds.new("w"); w.use_nodes=True; w.node_tree.nodes["Background"].inputs[0].default_value=(0.85,0.85,0.86,1); sc.world=w
cam=bpy.data.objects.new("c",bpy.data.cameras.new("c")); sc.collection.objects.link(cam); cam.data.type="ORTHO"; cam.data.ortho_scale=SCALE
cam.location=c+mathutils.Vector((0,-2,0)); cam.rotation_euler=(1.5707963,0,0); sc.camera=cam
if MASK:
    sc.render.engine="BLENDER_WORKBENCH"; sh=sc.display.shading; sh.light="FLAT"; sh.color_type="OBJECT"; sh.show_shadows=False; sh.show_cavity=False; sh.show_object_outline=False
    sc.display.render_aa="8"; w.node_tree.nodes["Background"].inputs[0].default_value=(0,0,0,1); sc.view_settings.view_transform="Standard"
    for o in bpy.data.objects:
        if o.type=="MESH": o.color=(1,1,1,1) if (o.name.lower().endswith("high-poly") or any("eye" in (m.name.lower() if m else "") and "lash" not in m.name.lower() and "brow" not in m.name.lower() for m in o.data.materials)) else (0,0,0,1)
    print("눈알:",[o.name for o in bpy.data.objects if o.type=="MESH" and tuple(o.color)[:3]==(1,1,1) and not o.hide_render])
    sc.render.filepath=out+"/model_front_eyemask.png"; bpy.ops.render.render(write_still=True); sys.exit(0)
sc.render.filepath=out+("/model_front_nolash.png" if NOLASH else "/model_front.png"); bpy.ops.render.render(write_still=True)
if NOLASH: sys.exit(0)
dg=bpy.context.evaluated_depsgraph_get(); ev=body.evaluated_get(dg); me=ev.to_mesh(); me.calc_loop_triangles()
M=body.matrix_world; CO=np.array([M@v.co for v in me.vertices]); NR=np.array([(M.to_3x3()@v.normal).normalized() for v in me.vertices])
uvl=me.uv_layers.active.data
TRI=np.array([t.vertices[:] for t in me.loop_triangles]); TUV=np.array([[uvl[l].uv[:] for l in t.loops] for t in me.loop_triangles])
np.savez(out+"/mesh.npz",CO=CO,NR=NR,TRI=TRI,TUV=TUV,c=np.array(c),scale=SCALE,W=W)
img=None
for n in body.active_material.node_tree.nodes:
    if n.type=="GROUP":
        for m in n.node_tree.nodes:
            if m.type=="TEX_IMAGE" and m.name=="DiffuseTexture": img=m.image
    elif n.type=="TEX_IMAGE" and n.name=="DiffuseTexture": img=n.image
assert img is not None, "피부 그림(DiffuseTexture)을 못 찾음"
img.filepath_raw=out+"/skin_now.png"; img.file_format="PNG"; img.save()
print("끝",len(TRI),img.size[:])
