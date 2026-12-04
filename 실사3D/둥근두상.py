"""MPFB 인물 .blend 의 두상을 둥글게 (사용자 2026-12-04 여자모델7 '머리 골격 상단부가 솟은 듯해서 서양인처럼 보임, 부드러운 둥근 모양' → 샘플 3개 중 2번 확정)
   달걀형(head-oval) 값을 낮추고 둥근 머리(head-round, MPFB target)를 더하고, 이마 위(꼭대기-10cm)부터 위로 갈수록 더 낮춤(제곱, 정수리낮춤 비율)
   → 새 모양키 head-flat. 머리카락·눈썹 등 덧붙인 메시는 가까운 몸 점 6개의 움직임을 따라감(두피 뚫림 없음). 눈 아래 얼굴은 그대로
   사용(저장소 맨 위에서): BLENDER_USER_RESOURCES=$PWD/models/blender_user .bpy_venv/bin/python -I 실사3D/둥근두상.py -- <원본.blend> <결과.blend> <달걀형> <둥근> <정수리낮춤>
   여자모델7 확정값(2번): 0.35 0.3 0.12 (원래 달걀형 0.7, 꼭대기 1.8cm 낮아짐). 3번 많이 둥글게 = 0.0 0.6 0.25"""
import bpy, sys, gzip, numpy as np, mathutils
a = sys.argv[sys.argv.index("--") + 1:]
src, dst, oval, rnd, s = a[0], a[1], float(a[2]), float(a[3]), float(a[4])
TG = "models/blender_user/extensions/user_default/mpfb/data/targets/head/"
bpy.ops.wm.open_mainfile(filepath=src)
b = bpy.data.objects["버스킹.body"]; kb = b.data.shape_keys.key_blocks
def co(k): return np.array([x.co for x in k.data])
def mix():
    P = co(kb["Basis"])
    for k in kb[1:]:
        if k.value: P = P + k.value * (co(k) - co(k.relative_key))
    return P
def read_target(name):
    d = np.zeros((len(b.data.vertices), 3))
    for l in gzip.open(TG + name + ".target.gz", "rt"):
        if not l.strip() or l.startswith("#"): continue
        i, x, y, z = l.split(); d[int(i)] = (float(x), -float(z), float(y))
    return d * 0.1
# 축 확인: head-oval 키와 target 파일이 같은지
chk = co(kb["head-oval"]) - co(kb["Basis"]); t = read_target("head-oval")
assert np.abs(chk - t).max() < 1e-4, ("축 다름", np.abs(chk - t).max())
P0 = mix()
kb["head-oval"].value = oval
if rnd > 0:
    k = b.shape_key_add(name="head-round", from_mix=False); B = co(kb["Basis"]); D = read_target("head-round")
    for i, v in enumerate(k.data): v.co = B[i] + D[i]
    k.value = rnd
P1 = mix()
# 정수리 낮춤: 이마 위(zc)부터 꼭대기까지, 위로 갈수록 더 (제곱) — 뒤통수·옆도 같은 높이면 같이
top = P1[:, 2].max(); zc = top - 0.10
if s > 0:
    P2 = P1.copy(); m = P1[:, 2] > zc; h = P1[m, 2] - zc
    P2[m, 2] -= s * h * h / (top - zc)
    k = b.shape_key_add(name="head-flat", from_mix=False); B = co(kb["Basis"])
    for i, v in enumerate(k.data): v.co = B[i] + (P2[i] - P1[i])
    k.value = 1.0
else: P2 = P1
D = P2 - P0
print("꼭대기", round(P0[:, 2].max(), 4), "→", round(P2[:, 2].max(), 4), "최대 움직임", round(np.linalg.norm(D, axis=1).max(), 4))
# 머리카락·눈썹·속눈썹·눈·이·혀: 가까운 몸 점의 움직임을 그대로 따라감
kd = mathutils.kdtree.KDTree(len(P0))
for i, p in enumerate(P0): kd.insert(p, i)
kd.balance()
for o in bpy.data.objects:
    if o.type != "MESH" or o is b: continue
    V = np.array([v.co for v in o.data.vertices])
    if V[:, 2].max() < zc - 0.2: continue
    mv = 0
    for j, v in enumerate(o.data.vertices):
        nb = kd.find_n(v.co, 6); w = np.array([1 / (d + 1e-4) for _, _, d in nb]); dd = np.array([D[i] for _, i, _ in nb])
        dv = (w[:, None] * dd).sum(0) / w.sum(); v.co += mathutils.Vector(dv); mv = max(mv, np.linalg.norm(dv))
    print("따라감", o.name, round(mv, 4))
bpy.ops.wm.save_as_mainfile(filepath=dst)
print("저장", dst)
