# -*- coding: utf-8 -*-
"""창덕궁 영화당 실측 3D 무대 샘플 (사용자 2026-12-09 '한국의 3D 배경' → '창덕궁 영화당 샘플 만들어줘')
자료: 국가유산청_창덕궁 영화당 실측모델링 (공공데이터포털 15114633, OBJ 저용량 28만 면·텍스처 2장, 공공누리 제1유형 = 출처 표시하면 수익 영상도 됨)
출처(설명란): "무대: 창덕궁 영화당 실측모델 (국가유산청, 공공누리 제1유형)"
받기(블렌더 밖, 한 번):  bash: 아래 '받기' 참고 → models/영화당/src/창덕궁 영화당 실측모델링/
  curl -X POST https://www.data.go.kr/cmm/cmm/check-limit.json -d "atchFileId=FILE_000000002741020&fileDetailSn=1"
  curl -L -o models/영화당/yhd.zip "https://www.data.go.kr/cmm/cmm/fileDownload.do?atchFileId=FILE_000000002741020&fileDetailSn=1&dataNm=yhd"
  압축 안 파일 이름이 cp949 → 파이썬 zipfile 로 이름을 cp437→cp949 로 바꿔 풂, MTL·JPG 이름의 대소문자가 OBJ 와 달라 소문자 링크(YHD_L.mtl, YHDTex1_L.jpg, YHDTex2_L.jpg)
  (data.go.kr 은 프록시에서 가끔 끊김 → 몇 번 다시 시도)
알아 둔 것: 스캔 모델 아래에 두께 약 2m 땅 덩어리(갈색 옆면)가 붙어 있음 → 마당 판을 덩어리 윗면(앞쪽 가장자리를 위에서 쏴 잰 높이 GZ)에 맞춰 옆면을 가림.
  카메라 높이는 GZ 기준. 빛: 하늘 0.25 + 해 2.2, 노출 -0.4 (처음 값은 하얗게 날아감)
쓰는 법: .bpy_venv/bin/python -I 실사3D/영화당무대.py -- <결과 앞이름>   → _정면·_비스듬·_처마.png (자료가 없으면 먼저 저절로 받음)
       .bpy_venv/bin/python -I 실사3D/영화당무대.py -- 저장   → models/영화당/영화당_무대.blend (마당 높이 = 0, 건물 가운데 = 원점, 정면 = -Y, 텍스처 묶어 넣음 — 다른 도구가 불러 씀)
"""
import bpy, sys, math, glob, os
from mathutils import Vector as V
out = sys.argv[sys.argv.index("--")+1]
D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "models", "영화당", "src", "창덕궁 영화당 실측모델링")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); M = os.path.join(ROOT, "models", "영화당")
def fetch():
    import subprocess, zipfile, time
    os.makedirs(M, exist_ok=True); z = os.path.join(M, "yhd.zip"); F = "atchFileId=FILE_000000002741020&fileDetailSn=1"
    for k in range(6):
        if os.path.exists(z) and zipfile.is_zipfile(z): break
        subprocess.run(["curl", "-s", "--max-time", "60", "-X", "POST", "https://www.data.go.kr/cmm/cmm/check-limit.json", "-d", F])
        subprocess.run(["curl", "-sL", "--max-time", "1200", "-A", "Mozilla/5.0", "-o", z, "https://www.data.go.kr/cmm/cmm/fileDownload.do?" + F + "&dataNm=yhd"])
        time.sleep(5 * (k + 1))
    src = os.path.join(M, "src")
    for i in zipfile.ZipFile(z).infolist():
        n = i.filename
        try: n = n.encode("cp437").decode("cp949")
        except Exception: pass
        if i.is_dir(): continue
        t = os.path.join(src, n); os.makedirs(os.path.dirname(t), exist_ok=True); open(t, "wb").write(zipfile.ZipFile(z).read(i))
    for a_, b_ in (("YHD_L.MTL", "YHD_L.mtl"), ("YHDTex1_L.JPG", "YHDTex1_L.jpg"), ("YHDTex2_L.JPG", "YHDTex2_L.jpg")):
        if not os.path.exists(os.path.join(D, b_)): os.symlink(a_, os.path.join(D, b_))
if not os.path.exists(os.path.join(D, "창덕궁_영화당_실측모델링_저용량.OBJ")): fetch()
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
bpy.ops.wm.obj_import(filepath=os.path.join(D, "창덕궁_영화당_실측모델링_저용량.OBJ"), forward_axis="NEGATIVE_Z", up_axis="Y")
ob = [o for o in sc.objects if o.type == "MESH"]
import numpy as np
P = np.array([o.matrix_world @ V(c) for o in ob for c in o.bound_box]); lo, hi = P.min(0), P.max(0); print("BOX", lo.round(2), hi.round(2))
C = V(((lo[0]+hi[0])/2, (lo[1]+hi[1])/2, lo[2]))
for o in ob: o.location -= C
bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
Y0 = lo[1] - C.y; zs = []
for x in (-8, -4, 4, 8):
    h = sc.ray_cast(dg, V((x, Y0 + 0.4, 30)), V((0, 0, -1)))
    if h[0]: zs.append(h[1].z)
GZ = sorted(zs)[len(zs)//2] if zs else 0; print("마당 높이", round(GZ, 2), [round(z,2) for z in zs])
for o in ob: o.location.z -= GZ                                         # 마당 높이를 0 으로 (인물은 원점 근처 z=0 에 섬)
ROOF = hi[2] - lo[2] - GZ; GZ = 0.0
for m in bpy.data.materials:
    bs = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if m.use_nodes else None
    if bs: bs.inputs["Roughness"].default_value = 0.85; bs.inputs["Specular IOR Level"].default_value = 0.2
# 마당: 넓은 땅(마사토 빛) + 잔결
bpy.ops.mesh.primitive_plane_add(size=300, location=(0, 0, GZ - 0.03)); g = bpy.context.object
gm = bpy.data.materials.new("마당"); gm.use_nodes = True; nt = gm.node_tree; bs = nt.nodes["Principled BSDF"]
nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 40; nz.inputs["Detail"].default_value = 8
cr = nt.nodes.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].color = (0.30, 0.26, 0.20, 1); cr.color_ramp.elements[1].color = (0.46, 0.41, 0.33, 1)
nt.links.new(nz.outputs["Fac"], cr.inputs[0]); nt.links.new(cr.outputs[0], bs.inputs["Base Color"]); bs.inputs["Roughness"].default_value = 0.95
bm = nt.nodes.new("ShaderNodeBump"); bm.inputs["Strength"].default_value = 0.3; nt.links.new(nz.outputs["Fac"], bm.inputs["Height"]); nt.links.new(bm.outputs[0], bs.inputs["Normal"])
g.data.materials.append(gm)
# 하늘·해
w = bpy.data.worlds.new("하늘"); sc.world = w; w.use_nodes = True; wn = w.node_tree; bg = wn.nodes["Background"]; st = wn.nodes.new("ShaderNodeTexSky")
try: st.sky_type = "MULTIPLE_SCATTERING"
except Exception: st.sky_type = "NISHITA"
st.sun_elevation = math.radians(35); st.sun_rotation = math.radians(215); wn.links.new(st.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 0.25
sun = bpy.data.objects.new("해", bpy.data.lights.new("해", "SUN")); sc.collection.objects.link(sun); sun.data.energy = 2.2; sun.data.angle = math.radians(1.5); sun.data.color = (1, 0.95, 0.86)
sun.rotation_euler = (math.radians(55), 0, math.radians(215 - 90))
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = 48; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 6
sc.render.resolution_x, sc.render.resolution_y = 1280, 720
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = -0.4
if out == "저장":
    for o in ob: o.name = "영화당_" + o.name
    sc["무대"] = "창덕궁 영화당 실측모델 (국가유산청, 공공누리 제1유형) — 마당 높이 0, 정면 -Y"
    bpy.ops.file.pack_all(); f = os.path.join(M, "영화당_무대.blend"); bpy.ops.wm.save_as_mainfile(filepath=f, compress=True); print("저장", f); sys.exit(0)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
H = hi[2] - lo[2]
for name, loc, tgt, lens in (("정면", (0, -32, GZ + 1.7), (0, 0, GZ + 3.5), 28), ("비스듬", (-18, -24, GZ + 2.5), (0, 0, GZ + 3.0), 28), ("처마", (5, -11, GZ + 1.6), (0, -2, ROOF*0.8), 20)):
    cam.location = loc; cam.data.lens = lens; cam.rotation_euler = (V(tgt) - V(loc)).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = f"{out}_{name}.png"; bpy.ops.render.render(write_still=True); print("완성", name, flush=True)
