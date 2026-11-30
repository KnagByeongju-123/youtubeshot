"""엉덩이 볼륨 — 엉덩이 뒷면(치마·살·겉옷 뒷자락 모두)을 둥근 언덕 모양으로 뒤로 부풀림 (사용자 2026-11-30 '엉덩이 살이 좀 없는 것 같아', 여자아나운서1: 옆에서 보면 납작)
   좌우 엉덩이 가운데(엉덩관절 옆 --옆 m, 높이 엉덩관절 + --높이 m)를 중심으로 위아래 --위아래 m, 좌우 --좌우 m 가우스 언덕, 최대 --양 m.
   몸 뒤쪽 점만(골반 앞뒤 가운데보다 뒤), 뒤로 갈수록 온전히. 모양 키도 같이.
   사용: .bpy_venv/bin/python -I 애니3D/엉덩이살.py <입력.glb> <출력.glb> [--양 0.015] [--높이 -0.03] [--위아래 0.09] [--좌우 0.08] [--옆 0.06]"""
import sys, bpy, numpy as np
a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
src, dst = a[0], a[1]
def opt(k, d): return float(a[a.index(k) + 1]) if k in a else d
AMT, DZ, SZ, SX, OX = opt("--양", 0.015), opt("--높이", -0.03), opt("--위아래", 0.09), opt("--좌우", 0.08), opt("--옆", 0.06)
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=src)
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE"); MA = np.array(arm.matrix_world)
def J(n): return (MA @ np.append(np.array(arm.data.bones[n].head_local), 1))[:3]
hL, hR = J("UpperLeg.L"), J("UpperLeg.R"); hc = (hL + hR) / 2
# 앞쪽: 발끝 방향 (발 뼈 → 발끝 뼈)
toe = next((n for n in ("Toes.L", "Toe.L", "ToeBase.L") if n in arm.data.bones), None)
fwd = (J(toe) - J("Foot.L")) if toe else np.array([0, -1, 0.0]); fwd[2] = 0; fwd /= np.linalg.norm(fwd)
side = (hL - hR); side[2] = 0; side /= np.linalg.norm(side)
print("앞쪽", np.round(fwd, 2))
tot = 0
for o in [max((o for o in bpy.data.objects if o.type == "MESH"), key=lambda o: len(o.data.vertices))]:   # 몸만 (눈 등 작은 부품은 그대로)
    me = o.data; M = np.array(o.matrix_world); Mi = np.linalg.inv(M[:3, :3])
    co = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3); W = co @ M[:3, :3].T + M[:3, 3]
    X = W - hc; f = X @ fwd; s = X @ side; z = X[:, 2] - DZ
    back = np.clip(-f / 0.06, 0, 1)                                    # 골반 가운데보다 뒤, 6cm 뒤부터 온전히
    bump = np.exp(-(z / SZ) ** 2) * np.maximum(np.exp(-((s - OX) / SX) ** 2), np.exp(-((s + OX) / SX) ** 2))
    d = np.outer(-fwd * AMT * bump * back, [1])[:, :, 0] if False else (-fwd)[None, :] * (AMT * bump * back)[:, None]
    if np.abs(d).max() < 1e-5: continue
    dl = d @ Mi.T
    me.vertices.foreach_set("co", (co + dl).ravel())
    for kb in (me.shape_keys.key_blocks if me.shape_keys else []):
        arr = np.zeros(len(co) * 3); kb.data.foreach_get("co", arr); kb.data.foreach_set("co", (arr.reshape(-1, 3) + dl).ravel())
    me.update(); n = int((np.linalg.norm(d, axis=1) > 0.001).sum()); tot += n
    print(f"  {o.name}: {n}점, 최대 {np.linalg.norm(d, axis=1).max()*1000:.1f}mm")
bpy.ops.export_scene.gltf(filepath=dst, export_format="GLB", export_skins=True, export_morph=True, export_animations=False, export_image_format="AUTO")
print("→", dst)
