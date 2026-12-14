"""옷 겹침 정리 — 살이나 안쪽 옷(치마·바지)이 겉옷(상의)을 뚫고 나온 곳을 감춤 (사용자 2026-12-12 11번 '살이나 하의가 상의를 뚫고나온부분 수정')
   모델값_적용.py 가 GLB 를 만들기 전에 늘 부름(옷이 없으면 아무것도 안 함). 블렌드를 그 자리에 저장
   · 덮였다 = 그 꼭짓점에서 바깥쪽(법선)으로 쏜 선이 1.2cm 안에서 겉옷에 닿음(2.5cm 면 V 선 목살까지 지워져 구멍), 2026-12-12, 또는 이미 겉옷 겉면 바로 위(1.2cm 안, 옆으로 4mm 안)로 뚫고 나옴
     → '옷아래' 묶음 + 마스크로 감춤. 가장자리 한 겹은 남김(옷 끝에 틈이 생기지 않게). 옷 그림이 투명한 곳(V 선)은 그 밑을 숨기지 않음
   · 겹 순서: 몸 < 하의·원피스(skirt·pants·dress·shorts) < 상의(top·shirt·blouse·jacket·coat·sweater·vest·camisole)
     몸은 모든 옷 밑에서, 하의는 상의 밑에서 감춤 (신발·모자·머리는 건드리지 않음)
   바이올린_오르빗샷.py 의 '옷 아래 살 숨김'(촬영 때)과 같은 셈을 모델 파일에 굳힌 것
   사용: .bpy_venv/bin/python -I 실사3D/옷겹침_정리.py -- <모델.blend> [--거리 0.012]"""
import bpy, sys, numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector
from mathutils.geometry import barycentric_transform
a = sys.argv[sys.argv.index("--") + 1:]
def opt(k, d=None): return a[a.index(k) + 1] if k in a else d
BL = a[0]; RAY = float(opt("--거리", "0.012"))
bpy.ops.wm.open_mainfile(filepath=BL)
TOP = ("top", "shirt", "blouse", "jacket", "coat", "sweater", "vest", "camisole", "hoodie", "cardigan", "tunic")
LOW = ("skirt", "pants", "dress", "shorts", "jeans", "trousers", "leggings")   # gown(이브닝 가운)은 넣지 않음: 넣으면 밀어내기로 윗단이 들뜸(2026-12-14 15번)
def kind(o):
    n = o.name.lower()
    if o.name.endswith(".body"): return 0
    if any(k in n for k in TOP): return 2
    if any(k in n for k in LOW): return 1
    return None
M = [o for o in bpy.data.objects if o.type == "MESH" and kind(o) is not None]
outer = [o for o in M if kind(o) > 0]
if not outer:                                           # 겉옷이 없어도 예전 옷 때 감춘 살(옷아래)은 지움 — 남으면 구멍(15번 어깨, 2026-12-14)
    for o in bpy.data.objects:
        if o.type == "MESH":
            if o.modifiers.get("옷아래"): o.modifiers.remove(o.modifiers["옷아래"])
            if o.vertex_groups.get("옷아래"): o.vertex_groups.remove(o.vertex_groups["옷아래"])
    bpy.ops.wm.save_mainfile(filepath=BL); print("옷 겹침 정리: 겉옷 없음(예전 감춤 지움)"); sys.exit(0)
dg = bpy.context.evaluated_depsgraph_get()

# ① 옷 밀어내기(사용자 2026-12-12 11번 — 가슴 9cm 가 상의를 뚫음: 체형을 키우면 옷이 따라오지 못함)
#    옷 꼭짓점에서 바깥쪽(법선)으로 쏜 선이 안쪽 겹(몸, 상의라면 하의까지)의 '안에서 밖으로 나가는 면'에 닿으면 = 옷이 살 속에 묻힘
#    → 그 면 밖 GAP 까지 밀어냄. 미는 양은 이웃으로 퍼뜨려(천이 늘어지듯) 둘레가 계단지지 않게. 낮은 겹(하의)부터
GAP = float(opt("--틈", "0.004")); REACH = float(opt("--밀기", "0.10")); TILT = float(opt("--비스듬", "0.7"))   # 가장자리 살림에서 비스듬히 쏘는 정도(0.7 ≈ 35°)
def inner_tree(objs):
    vs, ts = [], []
    for o in objs:
        oe = o.evaluated_get(dg); om = oe.to_mesh(); om.transform(o.matrix_world); om.calc_loop_triangles(); b = len(vs)
        vs += [v.co.copy() for v in om.vertices]; ts += [tuple(b + k for k in t.vertices) for t in om.loop_triangles]; oe.to_mesh_clear()
    return BVHTree.FromPolygons(vs, ts)
BODY = [o for o in M if kind(o) == 0]
BT = inner_tree(BODY) if BODY else None
def outdir(w, n):                                       # 옷 그물 법선이 안팎이 뒤집힌 곳이 있음(11번 상의 앞판) → 가장 가까운 살의 바깥쪽에 맞춤
    if BT is None: return n
    loc, hn, i, d = BT.find_nearest(w)
    return -n if (loc is not None and n.dot(hn) < 0) else n
def vnorm(o, mesh):                                     # (세상 좌표 점, 바깥쪽 법선) — 몸은 그대로, 옷은 살에 맞춰 뒤집음
    mw_ = o.matrix_world; nm_ = mw_.to_3x3().inverted().transposed(); out = []
    for v in mesh.vertices:
        w = mw_ @ v.co; n = (nm_ @ v.normal).normalized(); out.append((w, n if kind(o) == 0 else outdir(w, n)))
    return out
from mathutils.kdtree import KDTree
R = float(opt("--둘레", "0.04"))
for c in sorted(outer, key=kind):
    ins = [o for o in M if kind(o) < kind(c)]
    me = c.data; mw = c.matrix_world; iw = mw.inverted(); N = len(me.vertices)
    nb = [[] for _ in range(N)]
    for e in me.edges: x, y = e.vertices; nb[x].append(y); nb[y].append(x)
    def move(s):
        for _ in range(10): s = np.maximum(s, 0.6 * np.array([s[l].mean() if l else 0.0 for l in nb]))   # 둘레로 퍼뜨림(줄어들며)
        for (w, n), v in zip(vnorm(c, me), me.vertices):
            if s[v.index] > 1e-5: v.co = iw @ (w + n * s[v.index])
        me.update(); dg.update(); return s
    # ① 살 속에 묻힌 옷 꼭짓점(바깥쪽으로 쏜 선이 살의 '안에서 밖으로 나가는 면'에 닿음) → 그 면 밖 GAP 까지
    if BT is not None:
        s = np.zeros(N)
        for k, (w, n) in enumerate(vnorm(c, me)):
            loc, hn, i, d = BT.ray_cast(w - n * 0.001, n, REACH)
            if loc is not None and hn.dot(n) > 0.2: s[k] = d - 0.001 + GAP
        if s.any(): s = move(s); print(f"옷 밀어내기: {c.name} 꼭짓점 {int((s > 1e-5).sum())}개, 가장 많이 {s.max() * 100:.1f}cm")
    # ② 옷 그물이 듬성하면 꼭짓점 사이로 살 끝(가슴 끝)·안쪽 옷이 비집고 나옴 → 옷 꼭짓점마다 둘레 R 안의 안쪽 겹 점(같은 쪽을 보는 면)이
    #    옷 면보다 앞에 있으면 그만큼 더 밂(가까울수록 다, R 끝으로 갈수록 덜). 매끈하게(subsurf) 하면 줄어드니 몇 번 되풀이
    for it in range(5):
        P = []
        for o in ins:
            oe = o.evaluated_get(dg); om = oe.to_mesh(); P += vnorm(o, om); oe.to_mesh_clear()
        kd = KDTree(len(P))
        for k, (p, _) in enumerate(P): kd.insert(p, k)
        kd.balance(); s = np.zeros(N)
        for k, (w, n) in enumerate(vnorm(c, me)):
            best = 0.0
            for co, j, d in kd.find_range(w, R):
                if P[j][1].dot(n) < 0.3: continue                               # 다른 쪽을 보는 살(팔 안쪽 등)은 빼고
                h = (co - w).dot(n); perp = max(0.0, d * d - h * h) ** 0.5
                if h > -GAP:
                    wt = 1.0 if perp < R * 0.5 else max(0.0, 2.0 * (1.0 - perp / R))
                    best = max(best, (h + GAP) * wt)
            s[k] = min(best, 0.02)
        if s.max() < 0.0005: break
        s = move(s); print(f"  더 밂({it + 1}): {c.name} 꼭짓점 {int((s > 1e-5).sum())}개, 가장 많이 {s.max() * 100:.1f}cm")

def tree(c):                                            # 겉옷 겉면(세상 좌표) + 그림 알파
    ce = c.evaluated_get(dg); cm = ce.to_mesh(); cm.transform(c.matrix_world); cm.calc_loop_triangles()
    tris = [tuple(t.vertices) for t in cm.loop_triangles]; tl = [tuple(t.loops) for t in cm.loop_triangles]
    cv = [v.co.copy() for v in cm.vertices]; uv = [d.uv.copy() for d in cm.uv_layers.active.data] if cm.uv_layers.active else None
    tr = BVHTree.FromPolygons(cv, tris); ce.to_mesh_clear(); al = None
    for m in c.data.materials:
        for n in (m.node_tree.nodes if m and m.node_tree else []):
            if n.type == "TEX_IMAGE" and n.image and n.outputs["Alpha"].links and n.image.channels == 4:
                im = n.image; px = np.empty(im.size[0] * im.size[1] * 4, np.float32); im.pixels.foreach_get(px)
                al = (px.reshape(im.size[1], im.size[0], 4)[..., 3], tuple(im.size))
    def opaque(loc, ti):
        if al is None or uv is None: return True
        A, (W, H) = al; p = [cv[k] for k in tris[ti]]; q = [uv[k].to_3d() for k in tl[ti]]
        u = barycentric_transform(loc, *p, *q)
        return A[min(H - 1, max(0, int((u.y % 1.0) * H))), min(W - 1, max(0, int((u.x % 1.0) * W)))] > 0.9
    return tr, opaque
TR = {c.name: tree(c) for c in outer}

for s in M:
    covers = [c for c in outer if kind(c) > kind(s)]
    if not covers: continue
    off = [m for m in s.modifiers if m.type in ("SUBSURF", "MULTIRES", "MASK") and m.show_viewport]   # 꼭짓점 번호를 맞추려고 잠깐 끔(몸은 Hide helpers·Delete 가림도)
    for m in off: m.show_viewport = False
    old = s.modifiers.get("옷아래")
    if old: s.modifiers.remove(old)
    og = s.vertex_groups.get("옷아래")                  # 예전 옷 때 감춘 꼭짓점 목록도 지움 — 남겨 두면 긴소매 → 민소매로 바꿨을 때 팔·어깨가 구멍(11번, 2026-12-12)
    if og: s.vertex_groups.remove(og)
    dg.update(); se = s.evaluated_get(dg); sm = se.to_mesh(); mw = s.matrix_world; nm = mw.to_3x3().inverted().transposed()
    if len(sm.vertices) != len(s.data.vertices):
        print("건너뜀(꼭짓점 수 다름):", s.name); se.to_mesh_clear()
        for m in off: m.show_viewport = True
        continue
    hid = set()
    for v in sm.vertices:
        w = mw @ v.co; n = (nm @ v.normal).normalized()
        if kind(s) != 0: n = outdir(w, n)
        for c in covers:
            tr, opaque = TR[c.name]
            loc, nrm, i, d = tr.ray_cast(w - n * 0.002, n, RAY + 0.002)
            if loc is not None and opaque(loc, i): hid.add(v.index); break
            loc, nrm, i, d = tr.find_nearest(w, 0.012)
            if loc is not None:
                dv = w - loc
                if dv.dot(nrm) > -0.001 and (dv - nrm * dv.dot(nrm)).length < 0.004 and opaque(loc, i): hid.add(v.index); break
    edge = set()
    for e in sm.edges:
        x, y = e.vertices
        if (x in hid) != (y in hid): edge.add(x if x in hid else y)
    hid -= edge
    # 옷 가장자리 살림 (사용자 2026-12-14 2번 '검은점삭제'): 마스크는 감춘 꼭짓점에 닿은 면을 통째로 지우는데 밑 그물 면이 2cm 쯤으로 커서,
    #   옷 끝 근처 면이 옷 밖으로 나와 구멍(몸 속)이 검은 세모로 보였음 → 감춘 꼭짓점에 닿은 면마다 가운데·모서리 가운데·꼭짓점 쪽 점들에서 면 법선으로 쏴
    #   하나라도 겉옷에 안 닿으면 그 면의 꼭짓점은 감추지 않음 (바뀌지 않을 때까지). MPFB 기본 감춤(Delete.옷이름)도 같은 셈
    nmat = mw.to_3x3().inverted().transposed()
    def face_ok(f):
        vs = [mw @ sm.vertices[i].co for i in f.vertices]; c = sum(vs, Vector()) / len(vs)
        n = (nmat @ f.normal).normalized()
        if kind(s) != 0: n = outdir(c, n)
        pts = [c] + [c.lerp(v, 0.8) for v in vs] + [c.lerp((vs[k] + vs[(k + 1) % len(vs)]) / 2, 0.9) for k in range(len(vs))]
        t1 = n.orthogonal().normalized(); t2 = n.cross(t1)
        dirs = [n] + [(n + TILT * t).normalized() for t in (t1, -t1, t2, -t2)]   # 법선만 보면 가슴 안쪽 비탈처럼 옆을 보는 살이 옷깃에 닿아 '덮임'이 되지만 앞에선 보임 → 비스듬히 넷 더
        for p_ in pts:
            for dv in dirs:
                hit = False
                for cc in covers:
                    tr, opaque = TR[cc.name]
                    loc, nrm, i, d = tr.ray_cast(p_ - n * 0.002, dv, RAY * 2.5 + 0.002)
                    if loc is not None and opaque(loc, i): hit = True; break
                if not hit: return False
        return True
    dels = [g for g in s.vertex_groups if g.name.startswith("Delete.") and any(c.name.endswith("." + g.name[7:]) for c in covers)]
    dset = {}
    for g in dels:
        gi_ = g.index; dset[g.name] = {v.index for v in s.data.vertices if any(q.group == gi_ and q.weight > 0 for q in v.groups)}
    vf = {}
    for f in sm.polygons:
        for i in f.vertices: vf.setdefault(i, []).append(f.index)
    okc = {}
    def ok(fi):
        if fi not in okc: okc[fi] = face_ok(sm.polygons[fi])
        return okc[fi]
    for _ in range(6):
        allm = hid.union(*dset.values()) if dset else set(hid); bad = set()
        for i in allm:
            for fi in vf.get(i, ()):
                if not ok(fi): bad.update(sm.polygons[fi].vertices)
        bad &= allm
        if not bad: break
        hid -= bad
        for k in dset: dset[k] -= bad
    for g in dels:
        gi_ = g.index; keep = dset[g.name]
        rm = [v.index for v in s.data.vertices if any(q.group == gi_ for q in v.groups) and v.index not in keep]
        if rm: g.remove(rm); print(f"옷 가장자리 살림: {s.name} {g.name} 꼭짓점 {len(rm)}개")
    hid = sorted(hid - edge); se.to_mesh_clear()
    for m in off: m.show_viewport = True
    if not hid: continue
    vg = s.vertex_groups.get("옷아래") or s.vertex_groups.new(name="옷아래"); vg.add(hid, 1.0, "REPLACE")
    mk = s.modifiers.new("옷아래", "MASK"); mk.vertex_group = "옷아래"; mk.invert_vertex_group = True
    arm = [i for i, m in enumerate(s.modifiers) if m.type == "ARMATURE"]      # 뼈대 바로 뒤, 매끈하게(subsurf) 앞
    s.modifiers.move(len(s.modifiers) - 1, (arm[-1] + 1) if arm else 0)
    print(f"옷 겹침 정리: {s.name} 꼭짓점 {len(hid)}개 감춤 ({', '.join(c.name for c in covers)} 밑)")
bpy.ops.wm.save_mainfile(filepath=BL)
import os
if os.path.exists(BL + "1"): os.remove(BL + "1")
