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
# ── 머리 장식(꽃·조개 등): 그림이 색이 진한(채도 높은) 조각은 가닥으로 바꾸지 않고 그림 그대로 따로 남김 ──
#    (elvs_island_princess_hair 의 분홍 꽃·주황 조개가 갈색 털 뭉치로 바뀌었음, 2026-12-11 여자모델2번 — 사용자 '네')
_img = next((n.image for s in hair.material_slots if s.material and s.material.use_nodes for n in s.material.node_tree.nodes if n.type == "TEX_IMAGE" and n.image), None)
if _img is not None and opt("--장식", "on") != "off" and len(TRI):
    _w, _h = _img.size; _px = np.array(_img.pixels[:], np.float32).reshape(_h, _w, -1)
    _uvm = np.mod(TUV.mean(1), 1.0); _c = _px[(_uvm[:, 1] * (_h - 1)).astype(int), (_uvm[:, 0] * (_w - 1)).astype(int)]
    _mx, _mn = _c[:, :3].max(1), _c[:, :3].min(1); _sat = (_mx - _mn) / np.maximum(_mx, 1e-4)
    _alpha = _c[:, 3] if _c.shape[1] > 3 else np.ones(len(_c))
    _r, _g, _b = _c[:, 0], _c[:, 1], _c[:, 2]; _d = np.maximum(_mx - _mn, 1e-6)
    _hue = np.where(_mx == _r, ((_g - _b) / _d) % 6, np.where(_mx == _g, (_b - _r) / _d + 2, (_r - _g) / _d + 4)) * 60
    _op = _alpha > 0.5; _hm = np.degrees(np.angle(np.mean(np.exp(1j * np.radians(_hue[_op & (_sat > 0.15)]))))) % 360 if (_op & (_sat > 0.15)).any() else 0
    _dh = np.abs((_hue - _hm + 180) % 360 - 180)                        # 머리 주된 색(갈색 등)과 색 차이 — 갈색 머리 전체를 장식으로 잡지 않게
    _deco_t = (_sat > 0.45) & (_mx > 0.25) & _op & ((_dh > 35) | ((_sat[_op] > 0.45).mean() < 0.3))
    _p0 = np.arange(len(CO))
    def _f(x):
        while _p0[x] != x: _p0[x] = _p0[_p0[x]]; x = _p0[x]
        return x
    for t in TRI:
        r0 = _f(t[0])
        for v in t[1:]:
            r = _f(v)
            if r != r0: _p0[r] = r0
    _cp = np.array([_f(t[0]) for t in TRI]); DECO = np.zeros(len(TRI), bool)
    for c in np.unique(_cp):
        ti = np.where(_cp == c)[0]
        if _deco_t[ti].mean() > 0.5: DECO[ti] = True                     # 조각 대부분이 진한 색 → 장식 조각 통째로
    if DECO.any():
        dt = np.where(DECO)[0]; used = np.unique(TRI[dt]); ix = {v: k for k, v in enumerate(used)}
        dm = bpy.data.meshes.new("머리장식"); dm.from_pydata([tuple(CO[i]) for i in used], [], [tuple(ix[i] for i in TRI[k]) for k in dt]); dm.update()
        ul = dm.uv_layers.new(name="UVMap")
        for k, pg in enumerate(dm.polygons):
            for j, li in enumerate(pg.loop_indices): ul.data[li].uv = tuple(TUV[dt[k]][j])
        for pg in dm.polygons: pg.use_smooth = True
        mat = bpy.data.materials.new("머리장식"); mat.use_nodes = True; nt = mat.node_tree; bs_ = nt.nodes["Principled BSDF"]
        tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = _img; nt.links.new(tx.outputs["Color"], bs_.inputs["Base Color"]); nt.links.new(tx.outputs["Alpha"], bs_.inputs["Alpha"])
        bs_.inputs["Roughness"].default_value = 0.6
        try: mat.surface_render_method = "DITHERED"
        except Exception: pass
        dm.materials.append(mat); do = bpy.data.objects.new("머리장식", dm); sc.collection.objects.link(do)
        for k in hair.keys():                                            # MPFB 종류 표시(hair)를 옮겨 둠 → 머리를 바꾸면 같이 지워짐
            if isinstance(hair[k], str): do[k] = hair[k]
        _hbn = next(b for b in ("head", "Head") if b in arm.pose.bones)
        do.parent = arm; do.parent_type = "BONE"; do.parent_bone = _hbn; bpy.context.view_layer.update(); do.matrix_world = mathutils.Matrix.Identity(4)
        TRI, TUV = TRI[~DECO], TUV[~DECO]
        print("머리 장식 조각을 따로 남김: 삼각형", len(dt))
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
if opt("--모양조절"):                                                   # 편집기 '머리 모양 다듬기'(길이·부피·정수리·앞머리·웨이브, 사용자 2026-12-16) — 편집기와 같은 식(머리모양조절.py)
    import importlib.util as _iu
    _sp = _iu.spec_from_file_location("머리모양조절", os.path.join(os.path.dirname(os.path.abspath(__file__)), "머리모양조절.py")); _mm = _iu.module_from_spec(_sp); _sp.loader.exec_module(_mm)
    _bo = next(o for o in bpy.data.objects if o.type == "MESH" and o.name.endswith(".body")); _be = _bo.evaluated_get(dg); _bm_ = _be.to_mesh()
    _VB = np.array([tuple(_bo.matrix_world @ v.co) for v in _bm_.vertices]); _be.to_mesh_clear()
    _H = json.loads(opt("--모양조절")); out = _mm.deform(out, _VB, _H); _sk = None
    out, _nc = _mm.comb(out, _VB, _H)
    if _nc: print("얼굴 앞 꼬불꼬불한 가닥 빗질", _nc)
    if True:                                                            # 살까지 거리(귀 앞 그물 같은 잔머리·볼에 붙은 가닥 찾기, 2026-12-18 부터 늘)
        from mathutils.kdtree import KDTree as _KD
        _kd = _KD(len(_VB))
        for _i, _v in enumerate(_VB): _kd.insert(_v, _i)
        _kd.balance(); _sk = np.array([_kd.find(tuple(q))[2] for q in out.reshape(-1, 3)]).reshape(out.shape[:2])
    _st = _mm.stray(out, _VB, _H, _sk)
    if _st.any(): out = out[~_st]; N = len(out); print("볼 앞 잔머리 가닥 지움", int(_st.sum()))
    print("머리 모양 다듬기", opt("--모양조절"))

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

# ── 이마에 홀로 떨어진 가닥 덩이 지우기: 뿌리부터 끝까지 모두 이마 쪽(얼굴 앞, 정수리에서 5.5cm 아래)에만 있는 가닥 —
#    앞머리 판 조각이 이마에 붙어 있으면 이마 한가운데 작은 머리 덩이가 생겼음(2026-12-12 여자모델3번 culturalibre_hair_13). 진짜 앞머리는 위에서 내려와 남음
_bev = body.evaluated_get(dg); _bme = _bev.to_mesh(); _zt = max((body.matrix_world @ v.co).z for v in _bme.vertices); _bev.to_mesh_clear()
def _brow_zone(p_):
    loc, nn, _i, _d = bvh.find_nearest(mathutils.Vector(p_)); return loc is not None and nn.y < -0.45 and _zt - 0.12 < loc.z < _zt - float(opt("--이마선", "0.055"))   # 정수리에서 12cm 안(이마~눈썹)만 — 가슴 앞 긴 머리는 건드리지 않게
_keep = np.array([not all(_brow_zone(out[k, j]) for j in (0, NP // 2, NP - 1)) for k in range(N)])
if (~_keep).any(): print("이마에 홀로 붙은 가닥", int((~_keep).sum()), "개를 지움"); out = out[_keep]; N = len(out)

# ── 모자 속으로: 모자(머리 꼭대기를 덮는 옷 — 정수리보다 높이 솟고 머리 둘레에만 있는 것)를 쓰면 모자 밖으로 나온 가닥 점을 모자 아래로 눌러 넣음 ──
#    (가닥 머리는 MakeHuman 의 '모자 쓰면 머리 숨김'이 안 먹어 앞머리 뭉치가 탐험모 띠 위로 올라왔음, 2026-12-12 여자모델3번 drednicolson_pith_helmet — 사용자 '네')
#    가닥 점에서 위로 쏜 광선이 모자에 닿으면 모자 아래(그대로), 위로는 안 닿고 아래로 닿으면 모자 위로 삐져나온 것 → 맞은 곳보다 1.5cm 아래로(--모자여유)
_hats = []
for o_ in bpy.data.objects:
    if o_.type != "MESH" or o_ is hair or o_ is body or any(x in o_.name.lower() for x in ("eye", "teeth", "tongue", "brow", "lash")) or o_.name in ("머리밑",): continue
    _ws = [o_.matrix_world @ mathutils.Vector(c_) for c_ in o_.bound_box]
    if max(w.z for w in _ws) > _zt + 0.005 and min(w.z for w in _ws) > _zt - 0.35: _hats.append(o_)
if _hats and opt("--모자", "on") != "off":
    _hv, _hf = [], []
    for o_ in _hats:
        _e = o_.evaluated_get(dg); _m = _e.to_mesh(); _b = len(_hv)
        _hv += [o_.matrix_world @ v.co for v in _m.vertices]; _hf += [tuple(_b + i for i in p_.vertices) for p_ in _m.polygons]; _e.to_mesh_clear()
    _hbvh = BVHTree.FromPolygons(_hv, _hf); _up, _dn = mathutils.Vector((0, 0, 1)), mathutils.Vector((0, 0, -1)); _moved = 0
    _hz0 = min(v.z for v in _hv)
    for k in range(N):
        for j in range(NP):
            p_ = mathutils.Vector(out[k, j])
            if p_.z < _hz0 - 0.002 or _hbvh.ray_cast(p_, _up)[0] is not None: continue
            hit = _hbvh.ray_cast(p_, _dn)[0]
            if hit is not None: out[k, j, 2] = hit.z - float(opt("--모자여유", "0.015")); _moved += 1   # 5mm 는 앉은 자세(모자가 뼈 따라 살짝 움직임)에서 1~2mm 위로 다시 나왔음
    print("모자", [o_.name for o_ in _hats], "— 모자 밖으로 나온 가닥 점", _moved, "개를 모자 아래로")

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
    if nn.y < -0.45 and c.z < _ztop - float(opt("--이마선", "0.055")):   # 이마·관자놀이 쪽: 살 밖(0.5mm 넘게)에 가닥 점이 3개 넘게 가까이 덮고 있을 때만 (관자놀이 위 틈에 살색이 비쳤음, 2026-12-11 2번)
        return sum(1 for (q_, i_, d_) in _kd.find_range(c, _near) if (q_ - c).dot(nn) > 0.0005) >= 3
    return _kd.find(c)[2] < _near
_cf = [p_.vertices[:] for p_ in bme.polygons if (bw @ p_.center).z > _hbz - 0.03 and _covered(p_)]
# 이마 쪽 머리밑(받침) 판 중 가닥이 덮지 않은 곳은 지움 — 앞머리 판이 이마에 붙어 있는 머리(culturalibre_hair_13)는 가닥 사이로 짙은 세모 판이 이마에 보였음(2026-12-12 여자모델3번)
_bm2 = bmesh.new(); _bm2.from_mesh(hair.data); _del = []
for f_ in _bm2.faces:
    c = hw @ f_.calc_center_median(); loc, nn, _i, _d = bvh.find_nearest(c)
    if loc is None or nn.y >= -0.45 or loc.z >= _ztop - float(opt("--이마선", "0.055")): continue
    if sum(1 for (q_, i_, d_) in _kd.find_range(loc, _near) if (q_ - loc).dot(nn) > 0.0005) < 3: _del.append(f_)
if _del:
    bmesh.ops.delete(_bm2, geom=_del, context="FACES"); _bm2.to_mesh(hair.data); print("머리밑: 이마 쪽 가닥 없는 면", len(_del), "개를 지움")
_bm2.free()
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
