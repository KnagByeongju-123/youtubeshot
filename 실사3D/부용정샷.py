# -*- coding: utf-8 -*-
"""창덕궁 부용정 난간 마루에 바이올린 연주자를 세운 샘플샷 (사용자 2026-12-10 '부용정 마루로' · '바람 부는 날 바이올린 연주샷')
자료: 국가유산청 부용정 실측모델(공공데이터포털 15114611, 공공누리 제1유형 — 설명란 "무대: 창덕궁 부용정 실측모델 (국가유산청, 공공누리 제1유형)")
      받기: python3 실사3D/국가유산_받기.py 15114611   (겉모습만 있는 모델 — 실내는 비어 있고 어두움 → 연못 쪽(남쪽) 난간 툇마루에 세움)
자리: 실측 좌표로 남쪽 툇마루 가운데 (6.4, -11.5), 마루 높이 3.34m, 난간 y≈-11.8(높이 약 0.35m), 문짝 벽 y≈-11.1. 인물은 원점에 두고 건물을 옮김. 연못 물은 판 한 장
인물: 바이올린자세.py --저장 으로 만든 자세.blend (가닥 머리 LongHair 포함). 머리색 --머리흡수 r,g,b(보라 0.85,2.4,0.45), 바람 --바람 x,y(m, 머리끝이 밀리는 양)
사용: .bpy_venv/bin/python -I 실사3D/부용정샷.py -- <자세.blend> <결과 앞이름> [--모델 여자아나운서1] [--바람 0.06,0.015 (산들바람, 사용자 2026-12-10 — 센 바람은 0.17,0.04)] [--카메라 "x,y,z,tx,ty,tz,lens;..."] [--크기 960x540] [--샘플 32] [--얼굴빛 220]"""
import bpy, sys, os, math, glob, numpy as np
from mathutils import Vector as V
a = sys.argv[sys.argv.index("--") + 1:]; pose, outp = os.path.abspath(a[0]), os.path.abspath(a[1])
def opt(k, d): return a[a.index(k) + 1] if k in a else d
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
bpy.ops.wm.open_mainfile(filepath=pose); sc = bpy.context.scene
for o in list(bpy.data.objects):
    if o.type in ("LIGHT", "CAMERA"): bpy.data.objects.remove(o)
chars = set(bpy.data.objects)
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = int(opt("--샘플", "32")); sc.cycles.use_denoising = True
W_, H_ = (int(x) for x in opt("--크기", "960x540").split("x")); sc.render.resolution_x, sc.render.resolution_y = W_, H_; sc.render.resolution_percentage = 100
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = float(opt("--노출", "0"))
# 하늘
wd = bpy.data.worlds.new("하늘"); sc.world = wd; wd.use_nodes = True; nt = wd.node_tree; bg = nt.nodes["Background"]
env = nt.nodes.new("ShaderNodeTexEnvironment"); env.image = bpy.data.images.load(os.path.join(ROOT, "models", "polyhaven", "_hdri", "kloofendal_48d_partly_cloudy_puresky_1k.hdr"))
mp = nt.nodes.new("ShaderNodeMapping"); tc = nt.nodes.new("ShaderNodeTexCoord"); mp.inputs["Rotation"].default_value = (0, 0, math.radians(float(opt("--하늘돌림", "200"))))
nt.links.new(tc.outputs["Generated"], mp.inputs[0]); nt.links.new(mp.outputs[0], env.inputs[0]); nt.links.new(env.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = float(opt("--하늘밝기", "0.9"))
sun = bpy.data.objects.new("해", bpy.data.lights.new("해", "SUN")); sc.collection.objects.link(sun); sun.data.energy = float(opt("--해세기", "3.0")); sun.data.angle = math.radians(3)
sun.rotation_euler = (math.radians(58), 0, math.radians(float(opt("--해방위", "35"))))      # 남쪽 조금 옆에서 얼굴 쪽으로
fl = bpy.data.objects.new("얼굴빛", bpy.data.lights.new("얼굴빛", "AREA")); sc.collection.objects.link(fl); fl.data.size = 1.6; fl.data.energy = float(opt("--얼굴빛", "220")); fl.data.color = (1.0, 0.95, 0.88)   # 처마 그늘이라 얼굴이 어두움 → 앞 비스듬히 부드러운 빛
fl.location = (1.6, -3.2, 2.3); fl.rotation_euler = (V((0, 0, 1.45)) - V(fl.location)).to_track_quat("-Z", "Y").to_euler()
# 건물
STG = opt("--무대blend", "")                                              # 다른 블렌더 무대 파일에 세움(사용자 2026-12-10 인정전 월대 '표시부에 배치샷'): --무대자리 x,y(무대 좌표, 높이는 위에서 광선으로 잼) --무대방향 도(인물이 보는 쪽을 무대 좌표 각도로, 180 = -X)
if STG:
    with bpy.data.libraries.load(os.path.abspath(STG), link=False) as (_s, _d): _d.objects = list(_s.objects)
    par = bpy.data.objects.new("무대", None); sc.collection.objects.link(par)
    for o in _d.objects:
        if o is None: continue
        if o.type in ("LIGHT", "CAMERA"): bpy.data.objects.remove(o); continue
        sc.collection.objects.link(o)
        if o.parent is None: o.parent = par
    bpy.context.view_layer.update(); px, py = [float(v) for v in opt("--무대자리", "52,-2").split(",")]
    hit = sc.ray_cast(bpy.context.evaluated_depsgraph_get(), V((px, py, float(opt("--무대천장", "3.0")))), V((0, 0, -1))); pz = hit[1].z if hit[0] else 0.0
    th = math.radians(-90 - float(opt("--무대방향", "180"))); c_, s_ = math.cos(th), math.sin(th)       # 인물은 -Y 를 봄 → 무대의 '보는 쪽'이 -Y 로 오게 돌림
    par.rotation_euler = (0, 0, th); par.location = (-(c_ * px - s_ * py), -(s_ * px + c_ * py), -pz); print(f"무대 {os.path.basename(STG)}: 자리 ({px}, {py}) 높이 {pz:.2f}")
else:
    fs = [p for p in glob.glob(os.path.join(ROOT, "models", "국가유산", "15114611_*", "**", "*"), recursive=True) if p.lower().endswith(".obj")]
    if not fs: raise SystemExit("자료 없음 → python3 실사3D/국가유산_받기.py 15114611")
    d = os.path.dirname(fs[0])
    for f in os.listdir(d):                                                   # MTL·JPG 대소문자 링크
        st, ex = os.path.splitext(f)
        for nm in (st + ex.lower(),):
            if nm != f and not os.path.exists(os.path.join(d, nm)): os.symlink(f, os.path.join(d, nm))
    bpy.ops.wm.obj_import(filepath=fs[0]); bld = [o for o in bpy.data.objects if o not in chars and o.type == "MESH"][0]
    SPOT = [float(v) for v in opt("--자리", "6.4,-11.5,3.34").split(",")]; bld.location = (-SPOT[0], -SPOT[1], -SPOT[2])
    for m in bld.data.materials:                                              # 반들거림 없이
        b_ = m.node_tree.nodes.get("Principled BSDF")
        if b_: b_.inputs["Roughness"].default_value = 0.75; b_.inputs["Specular IOR Level"].default_value = 0.2
    # 연못 물
    bpy.ops.mesh.primitive_plane_add(size=600, location=(0, 0, float(opt("--물높이", "1.15")) - SPOT[2])); wt = bpy.context.object
    wm = bpy.data.materials.new("물"); wm.use_nodes = True; pb = wm.node_tree.nodes["Principled BSDF"]; pb.inputs["Base Color"].default_value = (0.02, 0.05, 0.035, 1); pb.inputs["Roughness"].default_value = 0.06
    nz = wm.node_tree.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 900; bm = wm.node_tree.nodes.new("ShaderNodeBump"); bm.inputs["Strength"].default_value = 0.08
    wm.node_tree.links.new(nz.outputs[0], bm.inputs["Height"]); wm.node_tree.links.new(bm.outputs[0], pb.inputs["Normal"]); wt.data.materials.append(wm)
# 머리: 색 + 바람
hair = bpy.data.objects.get("LongHair")
if hair:
    hm = bpy.data.materials.new("보라머리"); hm.use_nodes = True; hn = hm.node_tree; hn.nodes.clear(); ho = hn.nodes.new("ShaderNodeOutputMaterial"); h = hn.nodes.new("ShaderNodeBsdfHairPrincipled")
    h.parametrization = "ABSORPTION"; h.inputs["Absorption Coefficient"].default_value = [float(v) for v in opt("--머리흡수", "0.85,2.4,0.45").split(",")]
    h.inputs["Roughness"].default_value = 0.25; h.inputs["Radial Roughness"].default_value = 0.35
    if "Random Color" in h.inputs: h.inputs["Random Color"].default_value = 0.18
    hn.links.new(h.outputs[0], ho.inputs["Surface"]); hair.data.materials.clear(); hair.data.materials.append(hm)
    wx, wy = [float(v) for v in opt("--바람", "0.06,0.015").split(",")]
    if abs(wx) + abs(wy) > 0:
        bpy.context.view_layer.update(); hc = hair.data; n = len(hc.curves); NP = len(hc.points) // n
        P = np.zeros(n * NP * 3, np.float32); hc.attributes["position"].data.foreach_get("vector", P); P = P.reshape(n, NP, 3).astype(np.float64)
        R = hair.matrix_world.to_3x3().normalized().inverted(); wl = np.array(R @ V((wx, wy, 0))); up = np.array(R @ V((0, 0, 1))); sdv = np.array(R @ V((-wy, wx, 0)))
        rng = np.random.default_rng(11); seg = np.linalg.norm(np.diff(P, axis=1), axis=2); L = np.concatenate([np.zeros((n, 1)), np.cumsum(seg, 1)], 1); Lt = L[:, -1:]
        free = np.clip((L - 0.07) / 0.22, 0, 1) ** 1.5 * np.clip(Lt / 0.25, 0.25, 1.2)      # 뿌리 7cm 는 두피에 붙어 그대로, 길수록 많이 날림
        g = rng.uniform(0.55, 1.35, (n, 1)); ph = rng.uniform(0, 6.28, (n, 1)); big = (rng.random((n, 1)) < 0.06) * rng.uniform(0.6, 1.4, (n, 1))   # 몇 올은 크게 날림
        P += wl * (free * (g + big))[:, :, None] + up * (free ** 2 * 0.35 * np.hypot(wx, wy) * (g + 2 * big))[:, :, None] + sdv * (free * 0.25 * np.sin(ph + L * 22))[:, :, None]
        hc.attributes["position"].data.foreach_set("vector", P.reshape(-1).astype(np.float32)); hc.update_tag(); print(f"바람 머리: {n}올, 끝 밀림 약 {np.hypot(wx, wy) * 100:.0f}cm")
# 피부 실감·혈색
if opt("--모델", "여자아나운서1") != "없음":
    _ns = {}; exec(open(os.path.join(ROOT, "실사3D", "피부실감.py"), encoding="utf-8").read().split("# ---- " + "시험 촬영")[0], _ns)
    _ns["apply_all"](os.path.join(ROOT, "models", "glb", opt("--모델", "여자아나운서1") + ".glb"), mats={m for o in chars if o.type == "MESH" and o.name.startswith("버스킹.") for m in o.data.materials if m})
cam = bpy.data.objects.new("카메라", bpy.data.cameras.new("카메라")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = 4.0
for i, c in enumerate(opt("--카메라", "0.6,-4.4,1.35,0,0,1.22,50;5.5,-13,1.6,0,2.5,2.2,28").split(";")):
    x, y, z, tx, ty, tz, ln = [float(v) for v in c.split(",")]; cam.location = (x, y, z); cam.rotation_euler = (V((tx, ty, tz)) - V((x, y, z))).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = ln; cam.data.dof.focus_distance = (V((x, y, z)) - V((0, 0, 1.4))).length
    sc.render.filepath = f"{outp}_{i}.png"; bpy.ops.render.render(write_still=True); print("찍음", sc.render.filepath)
