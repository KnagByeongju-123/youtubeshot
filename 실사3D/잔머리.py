"""가닥 머리의 이마·옆 머리선에 잔머리(짧고 가는 털)와 얼굴 옆으로 흘러내리는 긴 가닥을 심음
   (사용자 2026-12-13 '잔머리추가' · '중간쯤 긴머리카락추가' — 12번 쪽머리 머리선이 칼로 자른 듯 매끈했음)
   · 머리선 찾기: 머리 뼈(head) 기준으로 뿌리마다 방위각(0 = 얼굴 정면)·높이각을 재고, 방위각 칸마다 가장 낮은 뿌리 = 머리선
   · 잔머리: 머리선에서 나와 5~7cm(사용자 결정), 이마·관자놀이를 따라 흘러내림, 아주 가늘게, 관자놀이 쪽에 많이
   · 긴 가닥: 옆 머리선 중간쯤(관자놀이, 방위각 ±55~85°)에서 나와 9~16cm, 귀 앞·볼 옆으로 땅 쪽(-Z)으로 흘러내리며 살짝 물결
   · 모든 점은 살(몸) 밖 1.2mm 이상으로 밀어냄(얼굴을 뚫지 않게). 원래 가닥과 같은 점 수(NP)로 LongHair 에 덧붙임
   사용: .bpy_venv/bin/python -I 실사3D/잔머리.py -- <원본.blend> <결과.blend> [--잔 220] [--잔길이 0.05,0.07] [--잔방위 60] [--얼굴앞 55] [--긴 8 (다발 수, 다발마다 4~6올)] [--긴길이 0.09,0.16] [--긴방위 55,85] [--씨 7] [--npz <원본.npz> <결과.npz>]"""
import bpy, sys, math, numpy as np
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index("--") + 1:]; src, dst = a[:2]
def opt(k, d): return a[a.index(k) + 1] if k in a else d
NB, NL = int(opt("--잔", 220)), int(opt("--긴", 8))
LB0, LB1 = [float(v) for v in opt("--잔길이", "0.05,0.07").split(",")]
BA0, BF = float(opt("--잔방위", 60)), float(opt("--얼굴앞", 55))   # 잔머리 뿌리 방위 하한(°), 가닥이 이 방위 안(얼굴 앞)으로 들어오면 뺌
L0, L1 = [float(v) for v in opt("--긴길이", "0.09,0.16").split(",")]; A0, A1 = [float(v) for v in opt("--긴방위", "55,85").split(",")]
rng = np.random.default_rng(int(opt("--씨", 7)))
bpy.ops.wm.open_mainfile(filepath=src)
hair = bpy.data.objects["LongHair"]; d = hair.data; n = len(d.curves); NP = len(d.points) // n
MW = np.array(hair.matrix_world); MWi = np.linalg.inv(MW)
P = np.zeros(len(d.points) * 3); d.attributes["position"].data.foreach_get("vector", P); P = P.reshape(n, NP, 3)
Pw = P @ MW[:3, :3].T + MW[:3, 3]
Rad = np.zeros(len(d.points)); d.attributes["radius"].data.foreach_get("value", Rad)
# 몸(살) 표면 — 접힘·가림 장치는 끄고 잼
body = next(o for o in bpy.data.objects if o.type == "MESH" and o.name.endswith(".body"))
st = {}
for m in body.modifiers:
    if m.type in ("MASK", "SUBSURF"): st[m.name] = m.show_viewport; m.show_viewport = False
dg = bpy.context.evaluated_depsgraph_get(); bm = body.evaluated_get(dg).to_mesh()
bv = BVHTree.FromPolygons([body.matrix_world @ v.co for v in bm.vertices], [p.vertices[:] for p in bm.polygons])
for k_, s_ in st.items(): body.modifiers[k_].show_viewport = s_
# 머리 틀: 위 = head 뼈 방향, 앞 = 머리 가운데 → 눈
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE"); hb = arm.pose.bones["head"]
M = arm.matrix_world @ hb.matrix; up = np.array((M.to_3x3() @ V((0, 1, 0))).normalized())
eye = next((o for o in bpy.data.objects if o.type == "MESH" and "high-poly" in o.name), None)
R0 = Pw[:, 0]; c = R0.mean(0) - up * 0.04
if eye is not None:
    ev = eye.evaluated_get(dg).to_mesh(); ec = np.array([tuple(eye.matrix_world @ v.co) for v in ev.vertices]).mean(0)
else:
    ec = c + np.array((M.to_3x3() @ V((0, 0, 1))).normalized()) * 0.09
fw = ec - c; fw -= up * fw.dot(up); fw /= np.linalg.norm(fw); rt = np.cross(up, fw)
def frame(p): q = p - c; return math.degrees(math.atan2(q @ rt, q @ fw)), math.degrees(math.atan2(q @ up, math.hypot(q @ rt, q @ fw)))
az = np.degrees(np.arctan2((R0 - c) @ rt, (R0 - c) @ fw)); el = np.degrees(np.arctan2((R0 - c) @ up, np.hypot((R0 - c) @ rt, (R0 - c) @ fw)))
# 머리선: 방위각 2° 칸마다 가장 낮은 뿌리(앞쪽 ±100°)
bins = np.arange(-100, 101, 2); line = {}
for b in bins:
    s = np.where(np.abs(az - b) < 1.5)[0]
    if len(s) < 3: continue
    i = s[np.argmin(el[s])]; line[b] = i
B = np.array(sorted(line)); print("머리선 칸", len(B), "방위", B.min(), "~", B.max())
def on_line(t):
    j = np.searchsorted(B, t); j = min(max(j, 1), len(B) - 1); t0, t1 = B[j - 1], B[j]; w = (t - t0) / max(t1 - t0, 1e-6)
    i0, i1 = line[t0], line[t1]; return i0 if w < 0.5 else i1, R0[i0] * (1 - w) + R0[i1] * w
def surf(p, off):
    loc, nrm, _, _ = bv.find_nearest(V(p)); return np.array(loc) + np.array(nrm) * off, np.array(nrm)
def push_out(pts, gap):
    for k in range(len(pts)):
        loc, nrm, _, dd = bv.find_nearest(V(pts[k])); L = np.array(loc); N = np.array(nrm); s = (pts[k] - L) @ N
        if s < gap: pts[k] = pts[k] + N * (gap - s)
    return pts
def rot(v, axis, ang):
    axis = axis / np.linalg.norm(axis); return v * math.cos(ang) + np.cross(axis, v) * math.sin(ang) + axis * (axis @ v) * (1 - math.cos(ang))
new_P, new_R = [], []
r_root = float(np.median(Rad.reshape(n, NP)[:, 0]))
# ① 잔머리(사용자 2026-12-13 '잔머리는 5~7cm 사이 머리카락'): 머리선에서 나와 이마·관자놀이를 따라 흘러내리는 가는 머리카락
#    처음엔 살을 따라 아래·바깥으로 나가다 땅 쪽(-Z)으로 늘어지고 살짝 물결. 이마·눈 앞은 비우고 관자놀이(귀 앞)에서만, 살을 따라 귀 앞으로
def smooth(pts, n=3):
    for _ in range(n): pts[1:-1] = (pts[:-2] + 2 * pts[1:-1] + pts[2:]) / 4
    return pts
for _ in range(NB):
    t = rng.choice((-1, 1)) * rng.uniform(BA0, 95)   # 관자놀이(귀 앞)만 — 이마·눈 위로 늘어지면 빗줄기처럼 보였음(사용자 2026-12-13 '여기부분 잔머리 없애줘')
    t = min(max(t, B.min() + 1), B.max() - 1); i, h = on_line(t)
    h = h - up * rng.uniform(-0.002, 0.003)
    p0, nrm = surf(h, 0.0004)
    side = rt * math.copysign(1, t) * min(1, abs(t) / 60)
    down = -up - nrm * (-up @ nrm); down /= np.linalg.norm(down) + 1e-9
    v = 0.7 * down + 0.3 * side + nrm * 0.25 + rng.normal(0, 0.12, 3); v /= np.linalg.norm(v)
    L = rng.uniform(LB0, LB1); step = L / (NP - 1); wav, ph = rng.uniform(0.1, 0.3), rng.uniform(0, 6.28); pts = [p0]
    for k in range(1, NP):   # 머리 기준 아래(살을 따라)로, 땅 쪽은 조금만 — 고개를 숙여도 얼굴을 가로지르지 않게
        g = min(1.0, k / (NP * 0.6))
        loc_, n_, _, _ = bv.find_nearest(V(pts[-1])); n_ = np.array(n_); dn = -up - n_ * (-up @ n_); dn /= np.linalg.norm(dn) + 1e-9
        tgt = v * (1 - g) + (0.75 * dn + 0.25 * np.array((0, 0, -1.0))) * g + side * (0.15 + wav * math.sin(ph + k * 0.5) * 0.5)
        tgt /= np.linalg.norm(tgt); pts.append(pts[-1] + tgt * step)
    pts = smooth(np.array(pts)); pts[1:] = push_out(pts[1:], 0.0009); pts = smooth(pts, 1)
    azp = np.degrees(np.arctan2((pts - c) @ rt, (pts - c) @ fw))
    if np.abs(azp).min() < BF: continue                                  # 얼굴 앞(눈·볼)으로 들어오는 가닥은 뺌
    new_P.append(pts); new_R.append(np.linspace(r_root * 0.6, r_root * 0.2, NP))
# ② 긴 가닥: 옆 머리선 중간쯤(관자놀이) — 한 올씩이면 가는 선처럼 보여 4~6올 다발로
for j in range(NL):
    sd = 1 if j % 2 == 0 else -1; t = sd * rng.uniform(A0, A1)
    t = min(max(t, B.min() + 1), B.max() - 1); i, h = on_line(t)
    side = rt * sd; L = rng.uniform(L0, L1); wav, ph = rng.uniform(0.15, 0.35), rng.uniform(0, 6.28)
    for q in range(int(rng.integers(4, 7))):
        p0, nrm = surf(h - up * rng.uniform(0.0, 0.004) + fw * rng.normal(0, 0.0015), 0.0004)
        Lq = L * rng.uniform(0.85, 1.0); step = Lq / (NP - 1)
        v = 0.35 * side + 0.25 * fw - 0.6 * up + nrm * 0.3 + rng.normal(0, 0.05, 3); v /= np.linalg.norm(v); pts = [p0]
        for k in range(1, NP):
            g = min(1.0, k / (NP * 0.35))
            tgt = np.array((0, 0, -1.0)) * g + v * (1 - g); tgt += side * wav * math.sin(ph + k * 0.45) * 0.6 + rng.normal(0, 0.03, 3)
            tgt /= np.linalg.norm(tgt); pts.append(pts[-1] + tgt * step)
        new_P.append(push_out(np.array(pts), 0.0012)); new_R.append(np.linspace(r_root * 0.9, r_root * 0.3, NP))
new_P = np.array(new_P); k = len(new_P)
loc = new_P @ MWi[:3, :3].T + MWi[:3, 3]
d.add_curves([NP] * k)
P2 = np.concatenate([P.reshape(-1, 3), loc.reshape(-1, 3)]); R2 = np.concatenate([Rad, np.concatenate(new_R)])
d.attributes["position"].data.foreach_set("vector", P2.reshape(-1).astype(np.float32)); d.attributes["radius"].data.foreach_set("value", R2.astype(np.float32))
try:   # 덧붙인 가닥 표시(편집기 자료 뽑기 실사3D/편집기_잔머리.py 가 이것만 씀)
    ta = d.attributes.get("잔머리") or d.attributes.new("잔머리", "INT8", "CURVE"); fl = np.zeros(len(d.curves), np.int8); fl[n:] = 1; ta.data.foreach_set("value", fl)
except Exception as e_: print("표시 못 함", e_)
if "--npz" in a:   # 가닥 자료(.가닥머리.npz: LongHair 자기 좌표)도 같이
    zi, zo = a[a.index("--npz") + 1], a[a.index("--npz") + 2]; z = np.load(zi)
    if len(z["pts"]) != n: print("npz 가닥 수가 다름", len(z["pts"]), n)
    off = (z["pts"][:, 0].astype(np.float64) - P[:len(z["pts"]), 0]).mean(0)   # npz 는 머리 기준점에서 잰 좌표(블렌더 좌표와 일정한 차이)
    np.savez_compressed(zo, pts=np.concatenate([z["pts"].astype(np.float32), (loc + off).astype(np.float32)]).astype(np.float16), height=z["height"], span=z["span"], cfg=z["cfg"]); print("가닥 저장", zo)
d.update_tag(); print(f"잔머리 {NB}올 중 심은 것 {k - sum(1 for r in new_R if r[0] > r_root * 0.8)}올, + 긴 가닥 {NL}다발 → 가닥 {n} → {len(d.curves)}")
bpy.ops.wm.save_as_mainfile(filepath=dst); print("저장", dst)
