"""MakeHuman(MPFB) 머리 모양을 그대로 따라 '한 올씩' 가닥 머리로 바꿈 (사용자 2026-12-11
   'humanmaker 의 헤어스타일을 세분화해서 머리카락처럼 한올씩 바람에 날리는 정도로' → 'toigo_curled_under_bob_with_bangs 로 시험')
   MPFB 머리는 머리카락 그림을 입힌 껍데기(그물)이고, 머리카락 결은 그림 좌표(UV)의 세로(v) 방향 →
     ① 껍데기(조각마다)의 UV 를 격자에 그려 두고 ② 가로 자리(u)마다 세로로 쭉 따라가며 3D 자리를 구해 = 가닥 한 올(뿌리 = 정수리 쪽 끝)
     ③ 가닥마다 껍데기 안쪽으로 0~--두께 m 띄워 숱(두께)을 주고 ④ 원래 껍데기는 안으로 2mm 넣어 짙은 '머리밑'(받침)으로 남김
   결과 blend 에 LongHair(블렌더 머리카락 곡선) + 머리밑, --가닥저장 이면 촬영 도구용 .가닥머리.npz (머리바람.py 와 같은 형식 → 긴머리.py load_strands·blow 로 바람에 날림)
   사용(저장소 맨 위에서): BLENDER_USER_RESOURCES=$PWD/models/blender_user .bpy_venv/bin/python -I 실사3D/판머리_가닥.py -- <MPFB 머리를 입힌.blend> <결과.blend>
        [--판 bob02 (머리 이름)] [--가닥 24000] [--점 36] [--두께 0.007] [--받침거리 0.015] [--받침높이 0.06] [--설정 '{"멜라닌":0.66,"붉은기":0.45}'] [--가닥저장 <npz>] [--바람 0,0,0] [--사진 <폴더>]"""
import bpy, sys, os, json, math, numpy as np, mathutils

a = sys.argv[sys.argv.index("--") + 1:]
src, dst = a[0], a[1]
def opt(k, d=None): return a[a.index(k) + 1] if k in a else d
bpy.ops.wm.open_mainfile(filepath=src)
sc = bpy.context.scene
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
HAIRS = ("bob", "long0", "ponytail", "braid", "short0", "afro", "hair", "toigo", "cortu", "culturalibre", "elvs", "faydaen", "littleright", "o4saken", "rehman", "sonntag")
NOTHAIR = ("eyebrow", "eyelash", "flats", "shoe", "boot", "dress", "skirt", "shirt", "pants", "suit", "body", "teeth", "tongue", "eye")   # 'toigo_ballet_flats'(신발)를 머리로 잘못 잡았음
want = opt("--판")                                                     # 판 머리 이름(예 bob02) — 주면 그 이름이 든 것만
hair = next(o for o in bpy.data.objects if o.type == "MESH" and (want.lower() in o.name.lower() if want else any(h in o.name.lower() for h in HAIRS)) and not any(x in o.name.lower() for x in NOTHAIR))
print("판 머리:", hair.name)
rng = np.random.default_rng(int(opt("--씨앗", "3")))

# ── 껍데기(변형·잘게 나눔 적용된 모습, 세상 좌표) ──
dg = bpy.context.evaluated_depsgraph_get(); ev = hair.evaluated_get(dg); me = ev.to_mesh(); me.calc_loop_triangles()
CO = np.array([hair.matrix_world @ v.co for v in me.vertices]); NR = np.array([(hair.matrix_world.to_3x3() @ v.normal).normalized() for v in me.vertices])
uvl = me.uv_layers.active.data
TRI = np.array([t.vertices[:] for t in me.loop_triangles]); TUV = np.array([[uvl[l].uv[:] for l in t.loops] for t in me.loop_triangles])
ev.to_mesh_clear()
# 조각(이어진 덩어리)마다 따로: 앞머리와 뒷머리 UV 가 겹칠 수 있음
par = np.arange(len(CO))
def find(x):
    while par[x] != x: par[x] = par[par[x]]; x = par[x]
    return x
for t in TRI:
    r0 = find(t[0])
    for v in t[1:]:
        r = find(v)
        if r != r0: par[r] = r0
comp = np.array([find(t[0]) for t in TRI]); comps = np.unique(comp)
print("조각", len(comps), "삼각형", len(TRI))

R = 768                                                                # UV 격자 해상도
NS, NP, TH = int(opt("--가닥", "24000")), int(opt("--점", "36")), float(opt("--두께", "0.007"))
strands = []; areas = []
G = []
# 좌우가 같은 UV 를 같이 쓰는 머리(toigo_blunt_bob 등)는 격자에 한쪽만 남아 가닥이 반쪽만 생겼음(2026-12-11 2번) → 겹치면 좌우로 나눔
CX = np.median(CO[:, 0]); TCX = CO[TRI].mean(1)[:, 0]
def uvcells(ti):
    m = np.zeros((128, 128), bool); c = (TUV[ti].mean(1) * 127).astype(int).clip(0, 127); m[c[:, 1], c[:, 0]] = True; return m
GROUPS = []
# UV 가 0~1 밖(타일)으로 퍼진 머리(faydaen_hair_1: -2~3)는 격자 밖이라 가닥이 거의 안 생겼음(2026-12-11 2번) → 삼각형마다 타일을 찾아 0~1 로 옮기고 타일별로 따로
TILE = np.floor(TUV.mean(1)).astype(int); TUV = TUV - TILE[:, None, :]
SUB = []
for c in comps:
    ti = np.where(comp == c)[0]; keys = {tuple(k) for k in TILE[ti]}
    if len(keys) == 1: SUB.append((c, ti)); continue
    for k in sorted(keys):
        s = ti[(TILE[ti] == k).all(1)]
        if len(s): SUB.append((str(c) + "t" + str(k[0]) + "," + str(k[1]), s))
for c, ti in SUB:
    L_, R_ = ti[TCX[ti] < CX], ti[TCX[ti] >= CX]
    if len(L_) > 50 and len(R_) > 50:
        mL, mR = uvcells(L_), uvcells(R_); ov = (mL & mR).sum() / max(1, min(mL.sum(), mR.sum()))
        if ov > 0.3: print("  조각", c, "좌우가 UV 를 같이 씀(겹침", round(ov, 2), ") → 좌우로 나눔"); GROUPS += [(c, L_), (str(c) + "R", R_)]; continue
    GROUPS.append((c, ti))
for c, ti in GROUPS:
    grid = -np.ones((R, R), np.int32)
    for k in ti:                                                       # 삼각형마다 UV 칸 칠하기
        uv = TUV[k] * (R - 1); x0, y0 = np.floor(uv.min(0)).astype(int); x1, y1 = np.ceil(uv.max(0)).astype(int)
        x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, R - 1), min(y1, R - 1)
        if x1 < x0 or y1 < y0: continue
        xs, ys = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1)); P = np.stack([xs.ravel(), ys.ravel()], 1).astype(float)
        A, B, C = uv; v0, v1 = B - A, C - A; d = v0[0] * v1[1] - v1[0] * v0[1]
        if abs(d) < 1e-12: continue
        w1 = ((P[:, 0] - A[0]) * v1[1] - v1[0] * (P[:, 1] - A[1])) / d; w2 = (v0[0] * (P[:, 1] - A[1]) - (P[:, 0] - A[0]) * v0[1]) / d
        ok = (w1 >= -0.02) & (w2 >= -0.02) & (w1 + w2 <= 1.02)
        grid[P[ok, 1].astype(int), P[ok, 0].astype(int)] = k
    cols = [x for x in range(R) if (grid[:, x] >= 0).sum() > 4]
    if not cols: continue
    # 뿌리 쪽: v 가 큰 쪽과 작은 쪽 중 3D 로 더 높은(정수리 쪽) 끝
    def pos(k, u, v):
        A, B, C = TUV[k]; P = np.array([u, v]); v0, v1, v2 = B - A, C - A, P - A; d = v0[0] * v1[1] - v1[0] * v0[1]
        w1 = (v2[0] * v1[1] - v1[0] * v2[1]) / d; w2 = (v0[0] * v2[1] - v2[0] * v0[1]) / d; w0 = 1 - w1 - w2
        i = TRI[k]; return w0 * CO[i[0]] + w1 * CO[i[1]] + w2 * CO[i[2]], w0 * NR[i[0]] + w1 * NR[i[1]] + w2 * NR[i[2]]
    zt, zb = [], []
    for x in cols[::max(1, len(cols) // 40)]:
        ys = np.where(grid[:, x] >= 0)[0]; zt.append(pos(grid[ys[-1], x], x / (R - 1), ys[-1] / (R - 1))[0][2]); zb.append(pos(grid[ys[0], x], x / (R - 1), ys[0] / (R - 1))[0][2])
    top_is_high = np.mean(zt) > np.mean(zb)
    G.append((grid, cols, top_is_high, pos)); areas.append(sum((grid[:, x] >= 0).sum() for x in cols))
    print("  조각", c, "세로줄", len(cols), "뿌리 =", "v 큰 쪽" if top_is_high else "v 작은 쪽")
areas = np.array(areas, float); share = np.round(NS * areas / areas.sum()).astype(int)
for (grid, cols, top_is_high, pos), n in zip(G, share):
    for _ in range(n):
        x = cols[rng.integers(len(cols))] + rng.uniform(-0.5, 0.5); xi = int(round(min(max(x, 0), R - 1)))
        ys = np.where(grid[:, xi] >= 0)[0]
        if len(ys) < 5: continue
        # 줄이 끊겨 있으면 가장 긴 이어진 구간만
        brk = np.where(np.diff(ys) > 2)[0]; segs = np.split(ys, brk + 1); ys = max(segs, key=len)
        vv = np.linspace(ys[-1], ys[0], NP) if top_is_high else np.linspace(ys[0], ys[-1], NP)
        vv = vv + np.concatenate([[0], rng.uniform(-0.3, 0.3, NP - 1)])
        dep = TH * rng.uniform(0.0, 1.0) ** 0.7                        # 껍데기 안쪽으로 얼마나(층)
        pts = []
        for v in vv:
            yi = int(round(min(max(v, ys.min()), ys.max()))); k = grid[yi, xi]
            if k < 0: continue
            p, nrm = pos(k, x / (R - 1), v / (R - 1)); nrm = nrm / (np.linalg.norm(nrm) + 1e-9)
            pts.append(p - nrm * dep)
        if len(pts) < 5: continue
        q = np.array(pts); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
        if L[-1] < 0.01: continue
        s = np.linspace(0, L[-1] * rng.uniform(0.93, 1.0), NP)             # 끝 길이 살짝 들쭉날쭉
        strands.append(np.stack([np.interp(s, L, q[:, j]) for j in range(3)], 1))
out = np.array(strands); N = len(out)
for _ in range(2): out[:, 1:-1] = out[:, 1:-1] * 0.5 + (out[:, :-2] + out[:, 2:]) * 0.25
tt = np.linspace(0, 1, NP)[None, :, None] ** 1.5; out += rng.normal(0, float(opt("--잔털", "0.0015")), (N, 1, 3)) * tt
print("가닥", N, "점", NP)

# ── 원래 껍데기 → 머리밑(안으로 2mm, 짙은 뿌리 색) — 두피 가까운 곳만 남김 ──
#    (껍데기를 머리끝까지 남기면 바람에 가닥이 날아간 자리에 회색 반투명 껍데기가 드러났음, 2026-12-11 bob02 바람 시험)
from mathutils.bvhtree import BVHTree
body = next(o for o in bpy.data.objects if o.type == "MESH" and o.name.endswith(".body"))
bev = body.evaluated_get(dg); bme = bev.to_mesh()
bvh = BVHTree.FromPolygons([body.matrix_world @ v.co for v in bme.vertices], [p_.vertices[:] for p_ in bme.polygons]); bev.to_mesh_clear()
GAP = float(opt("--받침거리", "0.015"))                                  # 몸(두피)에서 이만큼 넘게 떨어진 껍데기는 지움
import bmesh
bm = bmesh.new(); bm.from_mesh(hair.data); bm.verts.ensure_lookup_table()
hw = hair.matrix_world; ev2 = hair.evaluated_get(dg); me2 = ev2.to_mesh()
far = set()
if len(me2.vertices) == len(bm.verts):                                # 변형 적용 모습으로 거리 재기(나눔(subsurf) 전 점 수와 같을 때)
    for i, v in enumerate(me2.vertices):
        loc = bvh.find_nearest(hw @ v.co)[0]
        if loc is None or (loc - hw @ v.co).length > GAP: far.add(i)
else:
    for m_ in [m_ for m_ in hair.modifiers if m_.type == "SUBSURF"]: m_.show_viewport = False
    ev2.to_mesh_clear(); dg.update(); ev2 = hair.evaluated_get(dg); me2 = ev2.to_mesh()
    for i, v in enumerate(me2.vertices):
        loc = bvh.find_nearest(hw @ v.co)[0]
        if loc is None or (loc - hw @ v.co).length > GAP: far.add(i)
ev2.to_mesh_clear()
_hbz = (arm.matrix_world @ arm.pose.bones[next(b for b in ("head", "Head") if b in arm.pose.bones)].head).z + float(opt("--받침높이", "0.06"))   # 귀 위(머리뼈 뿌리 + 6cm)보다 아래 껍데기도 지움 — 목 옆에 회색 껍데기가 남았음
low = {i for i, v in enumerate(bm.verts) if (hw @ v.co).z < _hbz}
bmesh.ops.delete(bm, geom=[f for f in bm.faces if any(v.index in far or v.index in low for v in f.verts)], context="FACES")
bm.to_mesh(hair.data); bm.free(); print("머리밑: 두피에서", GAP, "m 넘게 떨어진 점", len(far), "개를 지움 → 면", len(hair.data.polygons))
hair.name = "머리밑"; hair.data.name = "머리밑"
sol = hair.modifiers.new("안으로", "DISPLACE"); sol.strength = -0.002; sol.mid_level = 0.0
m = bpy.data.materials.new("머리밑"); m.use_nodes = True; bs = m.node_tree.nodes["Principled BSDF"]
bs.inputs["Base Color"].default_value = tuple(json.loads(opt("--설정") or "{}").get("받침색", (0.035, 0.022, 0.016))) + (1,); bs.inputs["Roughness"].default_value = 1.0; bs.inputs["Specular IOR Level"].default_value = 0.0
hair.data.materials.clear(); hair.data.materials.append(m)

# ── 두피 덮개 보충: 가닥이 지나가는 머리 살(몸 면)을 짙은 뿌리 색 판으로 덮음 ──
#    (껍데기가 두피에서 떠 있는 머리(elvs_hazel_hair 등)는 위 머리밑이 정수리에서 크게 지워져 가닥 사이로 살색이 비쳤음, 2026-12-11 여자모델1번)
from mathutils.kdtree import KDTree
_sp = out.reshape(-1, 3); _kd = KDTree(len(_sp))
for i_, p_ in enumerate(_sp): _kd.insert(p_, i_)
_kd.balance()
bev = body.evaluated_get(dg); bme = bev.to_mesh(); bw = body.matrix_world
_BV = [bw @ v.co for v in bme.vertices]; _BN = [(bw.to_3x3() @ v.normal).normalized() for v in bme.vertices]
_near = float(opt("--덮개거리", "0.012"))
_ztop = max(v.z for v in _BV)
def _covered(p_):                                                     # 가닥이 가까이 지나는 머리 살 — 단 앞이마(얼굴 쪽, 정수리 꼭대기에서 5.5cm 아래)는 빼기: 이마 속을 지나는 가닥 때문에 이마가 짙게 덮였음
    c = bw @ p_.center; nn = (bw.to_3x3() @ p_.normal).normalized()
    if nn.y < -0.45 and c.z < _ztop - float(opt("--이마선", "0.055")): return False
    return _kd.find(c)[2] < _near
_cf = [p_.vertices[:] for p_ in bme.polygons if (bw @ p_.center).z > _hbz - 0.03 and _covered(p_)]
bev.to_mesh_clear()
if _cf:
    _used = sorted({i for f in _cf for i in f}); _ix = {v: k for k, v in enumerate(_used)}
    _cm = bpy.data.meshes.new("머리밑_보충"); _cm.from_pydata([tuple(_BV[i] + _BN[i] * 0.0006) for i in _used], [], [tuple(_ix[i] for i in f) for f in _cf]); _cm.update()
    for pg in _cm.polygons: pg.use_smooth = True
    _cm.materials.append(m); _co = bpy.data.objects.new("머리밑_보충", _cm); sc.collection.objects.link(_co)
    _hb0 = next(b for b in ("head", "Head") if b in arm.pose.bones)
    _co.parent = arm; _co.parent_type = "BONE"; _co.parent_bone = _hb0; bpy.context.view_layer.update(); _co.matrix_world = mathutils.Matrix.Identity(4)
    print("두피 덮개 보충: 면", len(_cf))

# ── 가닥 머리 곡선 ──
cfg = {"멜라닌": 0.88, "붉은기": 0.5, "윤기": 0.2, "색편차": 0.18}
if opt("--설정"): cfg.update(json.loads(opt("--설정")))
_hp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "긴머리.py"); _hs = {"__file__": _hp}; exec(open(_hp, encoding="utf-8").read(), _hs)
hc = bpy.data.hair_curves.new("LongHair"); hc.add_curves([NP] * N); hc.position_data.foreach_set("vector", out.reshape(-1).astype(np.float32))
rad = hc.attributes.get("radius") or hc.attributes.new("radius", "FLOAT", "POINT")
rad.data.foreach_set("value", (np.linspace(1.0, 0.3, NP)[None, :] * 0.00034 * rng.uniform(0.8, 1.2, (N, 1))).reshape(-1).astype(np.float32))
if "머리밑_보충" in bpy.data.objects: _hs["fade_cap"]([bpy.data.objects["머리밑_보충"]])   # 덮개 가장자리를 흐리게(계단 모양 테두리가 안 보이게)
HAIR = bpy.data.objects.new("LongHair", hc); sc.collection.objects.link(HAIR); hc.materials.append(_hs["_hair_mat"](cfg))
hb = next(b for b in ("head", "Head") if b in arm.pose.bones)
HAIR.parent = arm; HAIR.parent_type = "BONE"; HAIR.parent_bone = hb; bpy.context.view_layer.update(); HAIR.matrix_world = mathutils.Matrix.Identity(4); bpy.context.view_layer.update()
_hs["HAIR_BASE"][HAIR.name] = (out.copy(), rng.uniform(0, 6.28, N), HAIR.matrix_world.inverted().copy())
if opt("--가닥저장"):
    hbw = arm.matrix_world @ arm.pose.bones[hb].head
    VA = np.array([v for o in bpy.data.objects if o.type == "MESH" and o.name.endswith(".body") for v in [o.matrix_world @ vv.co for vv in o.data.vertices]])
    Hb = float(VA[:, 2].max() - VA[:, 2].min())
    np.savez_compressed(opt("--가닥저장"), pts=(out - np.array(hbw)).astype(np.float16), height=np.float32(Hb),
                        span=np.float32(hbw.z - min((arm.matrix_world @ b_.head).z for b_ in arm.pose.bones)), cfg=json.dumps(cfg, ensure_ascii=False))
    print("가닥 저장", opt("--가닥저장"))
for o in [o for o in bpy.data.objects if o.type in ("CAMERA", "LIGHT")]: bpy.data.objects.remove(o)
bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=dst); print("저장", dst)
