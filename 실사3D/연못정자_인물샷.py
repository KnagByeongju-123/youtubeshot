# -*- coding: utf-8 -*-
"""연못 정자 무대(실사3D/연못정자/연못정자_가벼움.blend — 부용정·애련정·숲 언덕·새벽 물안개·바닥조명)에 자세 잡은 인물을 세워 찍는 샘플샷
   (사용자 2026-12-10 '연못 정자 무대로 옮겨서 찍어줘' — 부용정 연못 쪽 난간 마루, 바이올린, 산들바람 → '두번째 위치'(연못 건너 전경) · '첫번째 조명' = 조절 전 원래 새벽 조명(마루조명만 0.3배)이 기본값, 밝은 조명 A 는 배경목록.md 에)
   무대 파일을 열고(하늘·안개·조명 그대로) 자세.blend 의 인물·악기를 불러와 자리에 세움. 머리색·바람·피부 실감은 부용정샷.py 와 같음
   자리: 기본 = 부용정 연못 쪽 툇마루 가운데(실측 좌표 6.4,-11.5,3.34 를 무대 좌표로 옮김, 연못(+Y)을 봄). 카메라 좌표는 인물 기준(인물 앞 = -y, 발밑 = 0)
   사용: .bpy_venv/bin/python -I 실사3D/연못정자_인물샷.py -- <자세.blend> <결과 앞이름> [--모델 여자아나운서1] [--바람 0.06,0.015] [--머리흡수 0.85,2.4,0.45]
         [--카메라 "x,y,z,tx,ty,tz,lens;..."] [--얼굴빛 260 --얼굴빛자리 1.6,-3.2,2.3 --얼굴빛크기 1.6] [--빛배 "마루조명_부용정=0.3,물조명=0.35"] [--하늘배 1.0] [--노출 0] [--크기 960x540] [--샘플 32]"""
import bpy, sys, os, math, numpy as np
from mathutils import Vector as V, Matrix
a = sys.argv[sys.argv.index("--") + 1:]; pose, outp = os.path.abspath(a[0]), os.path.abspath(a[1])
def opt(k, d): return a[a.index(k) + 1] if k in a else d
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, "실사3D", "연못정자", "연못정자_가벼움.blend")); sc = bpy.context.scene
sc.cycles.samples = int(opt("--샘플", "32")); sc.cycles.use_denoising = True; sc.cycles.device = "CPU"
W_, H_ = (int(x) for x in opt("--크기", "960x540").split("x")); sc.render.resolution_x, sc.render.resolution_y = W_, H_; sc.render.resolution_percentage = 100
sc.view_settings.exposure += float(opt("--노출", "0"))
bld = bpy.data.objects["부용정"]                                           # 정자 건물 그물 (마루조명_부용정_… 같은 등기구가 아님)
bb = [bld.matrix_world @ V(c) for c in bld.bound_box]; mn = V([min(b[i] for b in bb) for i in range(3)]); mx = V([max(b[i] for b in bb) for i in range(3)])
T = V((mx.x, mn.y, mn.z)); spot = V((T.x - 6.4, T.y + 11.5, T.z + 3.34))                      # 실측 모델을 180° 돌려 놓은 무대 → (x,y) 뒤집힘
bpy.context.view_layer.update(); hit = sc.ray_cast(bpy.context.evaluated_depsgraph_get(), spot + V((0, 0, 0.9)), V((0, 0, -1)))
if hit[0]: spot.z = hit[1].z
print("부용정", bld.name, "범위", [round(v, 1) for v in mn], [round(v, 1) for v in mx], "→ 마루 자리", [round(v, 2) for v in spot])
with bpy.data.libraries.load(pose, link=False) as (_s, _d): _d.objects = list(_s.objects)
par = bpy.data.objects.new("인물자리", None); sc.collection.objects.link(par); chars = []
for o in _d.objects:
    if o is None: continue
    if o.type in ("LIGHT", "CAMERA"): bpy.data.objects.remove(o); continue
    sc.collection.objects.link(o); chars.append(o)
    if o.parent is None: o.parent = par
par.rotation_euler = (0, 0, math.pi); par.location = spot; bpy.context.view_layer.update(); M = par.matrix_world.copy()
hair = bpy.data.objects.get("LongHair")
if hair:
    hm = bpy.data.materials.new("보라머리"); hm.use_nodes = True; hn = hm.node_tree; hn.nodes.clear(); ho = hn.nodes.new("ShaderNodeOutputMaterial"); h = hn.nodes.new("ShaderNodeBsdfHairPrincipled")
    h.parametrization = "ABSORPTION"; h.inputs["Absorption Coefficient"].default_value = [float(v) for v in opt("--머리흡수", "0.85,2.4,0.45").split(",")]
    h.inputs["Roughness"].default_value = 0.25; h.inputs["Radial Roughness"].default_value = 0.35
    if "Random Color" in h.inputs: h.inputs["Random Color"].default_value = 0.18
    hn.links.new(h.outputs[0], ho.inputs["Surface"]); hair.data.materials.clear(); hair.data.materials.append(hm)
    wx, wy = [float(v) for v in opt("--바람", "0.06,0.015").split(",")]
    if abs(wx) + abs(wy) > 0:
        hc = hair.data; n = len(hc.curves); NP = len(hc.points) // n
        P = np.zeros(n * NP * 3, np.float32); hc.attributes["position"].data.foreach_get("vector", P); P = P.reshape(n, NP, 3).astype(np.float64)
        R = hair.matrix_world.to_3x3().normalized().inverted() @ M.to_3x3(); wl = np.array(R @ V((wx, wy, 0))); up = np.array(R @ V((0, 0, 1))); sdv = np.array(R @ V((-wy, wx, 0)))
        rng = np.random.default_rng(11); seg = np.linalg.norm(np.diff(P, axis=1), axis=2); L = np.concatenate([np.zeros((n, 1)), np.cumsum(seg, 1)], 1); Lt = L[:, -1:]
        free = np.clip((L - 0.07) / 0.22, 0, 1) ** 1.5 * np.clip(Lt / 0.25, 0.25, 1.2)
        g = rng.uniform(0.55, 1.35, (n, 1)); ph = rng.uniform(0, 6.28, (n, 1)); big = (rng.random((n, 1)) < 0.03) * rng.uniform(0.4, 0.9, (n, 1))
        P += wl * (free * (g + big))[:, :, None] + up * (free ** 2 * 0.35 * np.hypot(wx, wy) * (g + 2 * big))[:, :, None] + sdv * (free * 0.25 * np.hypot(wx, wy) / 0.06 * 0.06 * np.sin(ph + L * 9))[:, :, None]
        hc.attributes["position"].data.foreach_set("vector", P.reshape(-1).astype(np.float32)); hc.update_tag(); print(f"바람 머리: {n}올")
if opt("--모델", "여자아나운서1") != "없음":
    _ns = {}; exec(open(os.path.join(ROOT, "실사3D", "피부실감.py"), encoding="utf-8").read().split("# ---- " + "시험 촬영")[0], _ns)
    _ns["apply_all"](os.path.join(ROOT, "models", "glb", opt("--모델", "여자아나운서1") + ".glb"), mats={m for o in chars if o.type == "MESH" and o.name.startswith("버스킹.") for m in o.data.materials if m})
LMUL = dict(kv.split("=") for kv in opt("--빛배", "마루조명_부용정=0.3").split(",") if kv)   # 무대 조명 세기 배율(이름 앞부분=배율): 마루조명(인물 옷이 분홍빛), 물조명(돌기둥 밑이 하얗게 탐), 바닥조명, 해
for o_ in bpy.data.objects:
    if o_.type == "LIGHT":
        for k_, v_ in LMUL.items():
            if o_.name.startswith(k_): o_.data.energy *= float(v_)
_bg = sc.world.node_tree.nodes.get("Background")
if _bg: _bg.inputs["Strength"].default_value *= float(opt("--하늘배", "1.0"))
fl = bpy.data.objects.new("얼굴빛", bpy.data.lights.new("얼굴빛", "AREA")); sc.collection.objects.link(fl); fl.data.size = 1.6; fl.data.energy = float(opt("--얼굴빛", "260")); fl.data.color = (1.0, 0.93, 0.85)
def place(o, loc, tgt): o.matrix_world = Matrix.Translation(M @ V(loc)) @ ((M @ V(tgt)) - (M @ V(loc))).to_track_quat("-Z", "Y").to_matrix().to_4x4()
place(fl, [float(v) for v in opt("--얼굴빛자리", "1.6,-3.2,2.3").split(",")], (0, 0, 1.3)); fl.data.size = float(opt("--얼굴빛크기", "1.6"))
cam = bpy.data.objects.new("인물카메라", bpy.data.cameras.new("인물카메라")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = 4.0; cam.data.clip_end = 2000
for i, c in enumerate(opt("--카메라", "4,-20,0.4,0,0,2.2,35").split(";")):
    x, y, z, tx, ty, tz, ln = [float(v) for v in c.split(",")]; place(cam, (x, y, z), (tx, ty, tz)); cam.data.lens = ln; cam.data.dof.focus_distance = (V((x, y, z)) - V((0, 0, 1.4))).length
    sc.render.filepath = f"{outp}_{i}.png"; bpy.ops.render.render(write_still=True); print("찍음", sc.render.filepath)
