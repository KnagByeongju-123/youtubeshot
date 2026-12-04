"""마네킹 GLB 의 몸을 매장 마네킹처럼 매끈하게 (사용자 2026-12-04 '테스트로 의상없는 단색 마네킹처럼')
   가슴 끝(유두)·사타구니 굴곡을 다듬어 없앰 — 몸매(가슴 볼륨·허리·다리)는 그대로. 모든 모양 키(표정 등)도 같은 만큼 옮김
   사용: .bpy_venv/bin/python -I 실사3D/마네킹_다듬기.py <마네킹.glb> <결과.glb> [--가슴반지름 0.045] [--횟수 60]"""
import bpy, sys, os
import numpy as np
a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
src, dst = a[0], a[1]
def opt(k, d): return a[a.index(k) + 1] if k in a else d
RN, IT = float(opt("--가슴반지름", "0.045")), int(opt("--횟수", "60"))
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
bpy.ops.import_scene.gltf(filepath=os.path.abspath(src))
o = next(o for o in bpy.data.objects if o.type == "MESH" and o.name.endswith("body"))
me = o.data; n = len(me.vertices)
co = np.empty(n * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
M = np.array(o.matrix_world); W = co @ M[:3, :3].T + M[:3, 3]               # 세상 좌표 (z 위, -y 앞)
H = W[:, 2].max() - W[:, 2].min(); z0 = W[:, 2].min()
wt = np.zeros(n)
for sx in (1, -1):                                                         # 가슴 끝 = 가슴 높이에서 가장 앞으로 나온 점
    c_ = np.where((W[:, 2] > z0 + 0.68 * H) & (W[:, 2] < z0 + 0.78 * H) & (W[:, 0] * sx > 0.03) & (W[:, 0] * sx < 0.15))[0]
    tip = W[c_[np.argmin(W[c_, 1])]]; d = np.linalg.norm(W - tip, axis=1)
    wt = np.maximum(wt, np.clip(1 - d / RN, 0, 1)); print("  가슴 끝", np.round(tip, 3))
mid = np.where(np.abs(W[:, 0]) < 0.004)[0]; low = mid[(W[mid, 2] > z0 + 0.4 * H) & (W[mid, 2] < z0 + 0.6 * H)]
cz = W[low, 2].min(); cy = W[low[np.argmin(W[low, 2])], 1]               # 사타구니 = 몸 가운데 줄의 가장 낮은 점
dc = np.sqrt((W[:, 0] / 0.075) ** 2 + ((W[:, 2] - cz - 0.02) / 0.075) ** 2 + ((W[:, 1] - cy) / 0.09) ** 2)
wt = np.maximum(wt, np.clip((1 - dc) * 1.6, 0, 1)); print("  사타구니 높이", round(cz, 3))
# 이웃 (가장자리로 이어진 점)
ed = np.empty(len(me.edges) * 2, int); me.edges.foreach_get("vertices", ed); ed = ed.reshape(-1, 2)
nb = [[] for _ in range(n)]
for i, j in ed: nb[i].append(j); nb[j].append(i)
idx = np.where(wt > 0)[0]
P = co.copy()
def lap(P):
    L = np.zeros_like(P)
    for i in idx: L[i] = P[nb[i]].mean(0) - P[i]
    return L
for _ in range(IT):                                                        # Taubin (λ/μ) — 부피가 줄지 않게
    P = P + 0.5 * wt[:, None] * lap(P); P = P - 0.53 * wt[:, None] * lap(P)
D = P - co; print("  다듬은 점", len(idx), "최대 이동", round(float(np.abs(D).max()) * 1000, 1), "mm")
me.vertices.foreach_set("co", P.reshape(-1))
if me.shape_keys:
    for k in me.shape_keys.key_blocks:
        kc = np.empty(n * 3); k.data.foreach_get("co", kc); k.data.foreach_set("co", (kc.reshape(-1, 3) + D).reshape(-1))
bpy.ops.export_scene.gltf(filepath=os.path.abspath(dst), export_format="GLB", export_skins=True, export_morph=True, export_animations=False,
                          export_image_format="JPEG", export_morph_normal=False, export_morph_tangent=False)
print("저장:", dst)
