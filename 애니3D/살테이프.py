"""표시한 자국에만 아주 얇은 살색 테이프 (사용자 2026-12-05 '아주 얇은 테잎으로 표시부만 붙여줘' — 여자모델2 볼 자국·턱 밑 이음 줄)
   촬영 사진(카메라 설정이 정해진 사진)의 화면 점으로 자리를 찍으면 → 그 점들을 3D 겉면에 맞추고, 그 줄을 따라 폭 --폭 의 띠를 만들어
   가장자리는 살에 붙이고 가운데는 매끈하게 다듬어 오목한 홈(그늘 자국)을 덮음. 두께 --두께(기본 0.15mm), 양 끝은 둥글게.
   색: --색 얼굴 = 밑에 깔린 얼굴 그림 그대로(같은 재질 + 그 자리 UV), 몸 = 몸 재질 그대로. 뼈 무게는 가장 가까운 밑 점 것을 그대로 → 같이 움직임
   사용: .bpy_venv/bin/python -I 애니3D/살테이프.py -- <인물.glb> <결과.glb> --카메라 밑옆 --줄 "얼굴:338,347 350,360 351,388" --줄 "몸/0.008:425,440 450,425 480,410 492,404" [--폭 0.005] [--두께 0.00015] [--거울 몸]
     카메라 밑옆 = 가까이 아래에서 오른쪽 60° (800×800, 렌즈 60, 위치 (sin60·0.45, −cos60·0.45, 1.33) → (0, −0.03, 1.43) 을 봄)"""
import bpy, bmesh, sys, math
import numpy as np
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
from mathutils.geometry import barycentric_transform
a = sys.argv[sys.argv.index("--") + 1:]
src, dst = a[0], a[1]
def opt(k, d): return a[a.index(k) + 1] if k in a else d
W0 = float(opt("--폭", "0.005")); TH = float(opt("--두께", "0.00015")); MIR = opt("--거울", "몸").split(",")
lines = [a[i + 1] for i, x in enumerate(a) if x == "--줄"]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=src); sc = bpy.context.scene
arm = next(o for o in sc.objects if o.type == "ARMATURE")
meshes = [o for o in sc.objects if o.type == "MESH" and not o.name.startswith("Icosphere") and len(o.data.vertices) > 5000]
face = max((o for o in meshes if "body" not in o.name), key=lambda o: len(o.data.vertices)); body = next(o for o in meshes if "body" in o.name)
data = {}
for o in (face, body):
    mw = o.matrix_world; vs = [mw @ v.co for v in o.data.vertices]; fs = [list(p.vertices) for p in o.data.polygons]
    kd = KDTree(len(vs))
    for i, p in enumerate(vs): kd.insert(p, i)
    kd.balance(); data[o.name] = (BVHTree.FromPolygons(vs, fs), vs, kd)
allv = data[face.name][1] + data[body.name][1]; nfv = len(data[face.name][1])
allf = [list(p.vertices) for p in face.data.polygons] + [[i + nfv for i in p.vertices] for p in body.data.polygons]
bvh_all = BVHTree.FromPolygons(allv, allf)
# 카메라
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 60
sc.render.resolution_x = sc.render.resolution_y = 800
CAMS = {"밑옆": (60, 0.45, 1.33), "밑앞": (0, 0.45, 1.33)}
ang, dist, cz = CAMS[opt("--카메라", "밑옆")]; r_ = math.radians(ang)
cam.location = (math.sin(r_) * dist, -math.cos(r_) * dist, cz); cam.rotation_euler = (V((0, -0.03, 1.43)) - cam.location).to_track_quat("-Z", "Y").to_euler()
bpy.context.view_layer.update()
fr = [cam.matrix_world @ c for c in cam.data.view_frame(scene=sc)]      # 오른쪽 위, 오른쪽 아래, 왼쪽 아래, 왼쪽 위
def pix_hit(px, py):
    x, y = (px + 0.5) / 800, (py + 0.5) / 800
    p = fr[3] + (fr[0] - fr[3]) * x + (fr[2] - fr[3]) * y; d = (p - cam.location).normalized()
    loc, nor, i, _ = bvh_all.ray_cast(cam.location, d, 3.0); return loc
def near(p):
    loc, nor, i, _ = bvh_all.find_nearest(p); return loc, nor
def make_tape(pts, kind, tag, W_, SM):
    # 줄을 고르게 0.8mm 간격으로 다시 나누고 양 끝 2mm 늘림
    P = [V(p) for p in pts]
    if len(P) < 2: return None
    P = [P[0] + (P[0] - P[1]).normalized() * 0.002] + P + [P[-1] + (P[-1] - P[-2]).normalized() * 0.002]
    L = np.cumsum([0] + [(P[i + 1] - P[i]).length for i in range(len(P) - 1)]); n = max(int(L[-1] / 0.0008), 4)
    C = []
    for s in np.linspace(0, L[-1], n):
        k = min(np.searchsorted(L, s, side="right") - 1, len(P) - 2); t = (s - L[k]) / max(L[k + 1] - L[k], 1e-9)
        C.append(near(P[k].lerp(P[k + 1], t))[0])
    prof = np.linspace(-0.5, 0.5, 7 if W_ < 0.006 else 11); rows = []
    for i, c in enumerate(C):
        _, nor = near(c); tg = (C[min(i + 1, n - 1)] - C[max(i - 1, 0)]).normalized(); bn = nor.cross(tg).normalized()
        e = min(1.0, (i + 0.5) / 3.0, (n - i - 0.5) / 3.0); fk = max(math.sqrt(max(1 - (1 - e) ** 2, 0)), 0.1)   # 끝은 반원처럼
        rows.append([near(c + bn * (pp * W_ * fk))[0] for pp in prof])
    G = np.array([[tuple(v) for v in r] for r in rows])          # n × 7 × 3, 살 위 점
    # 가운데를 매끈하게(홈 위를 덮음): 가장자리 두 줄·양 끝은 그대로, 안쪽은 이웃 평균으로 여러 번
    def _lift(G, k=1.0):
        for i in range(G.shape[0]):
            for j in range(G.shape[1]):
                p = V(G[i, j]); loc, nor = near(p); h = (p - loc).dot(nor)
                if h < TH * k: G[i, j] = tuple(p + nor * (TH * k - h))
        return G
    if kind == "몸":
        # 목 이음 테이프 (사용자 2026-12-05 '목쪽은 조금 두껍게 해서 표시가 나지 않도록, 주름지지 않게'): 가운데 --목두께(기본 0.8mm), 가장자리·끝은 둥글게 얇아짐.
        #   다듬기 ↔ 살 위로 올리기를 번갈아 → 튀어나온 얼굴 가장자리를 바깥에서 감싸는 매끈한 덮개 (살을 따라가면 그늘 줄, 필요한 곳만 밀면 꺾임·들뜬 끝)
        THB = float(opt("--목두께", "0.0008")); nR, nW = G.shape[:2]; tt = np.linspace(0, 1, nW)
        RMP = float(opt("--끝비탈", "10"))     # 끝이 얇아지는 칸 수(0.8mm 간격) — 길수록 끝 턱이 안 보임
        e_ = np.clip(np.minimum((np.arange(nR) + 0.5) / RMP, (nR - np.arange(nR) - 0.5) / RMP), 0, 1); fr = e_ * e_ * (3 - 2 * e_)
        Tm = THB * np.sin(np.pi * tt)[None, :] ** 1.5 * fr[:, None]; Tm = np.maximum(Tm, 0.00003)
        for _ in range(40):
            Gn = G.copy(); Gn[1:-1, 1:-1] = (G[:-2, 1:-1] + G[2:, 1:-1] + G[1:-1, :-2] + G[1:-1, 2:]) / 4; G = Gn
            for i in range(nR):
                for j in range(nW):
                    p = V(G[i, j]); loc, nor = near(p); h = (p - loc).dot(nor)
                    if h < Tm[i, j]: G[i, j] = tuple(p + nor * (Tm[i, j] - h))
        G_done = True
    else:
        for _ in range(SM):
            Gn = G.copy(); Gn[1:-1, 1:-1] = (G[:-2, 1:-1] + G[2:, 1:-1] + G[1:-1, :-2] + G[1:-1, 2:]) / 4; G = Gn
    bm = bmesh.new(); vv = []
    for i in range(n):
        row = []
        for j in range(len(prof)):
            p = V(G[i, j]); loc, nor = near(p); h = (p - loc).dot(nor)
            edge = j in (0, len(prof) - 1) or i in (0, n - 1)
            lift = TH * (0.35 if edge else 1.0)
            if kind != "몸" and h < lift: p = p + nor * (lift - h)           # 살 속으로 들어간 곳은 살 위로 (몸 테이프는 위에서 이미)
            row.append(bm.verts.new(p))
        vv.append(row)
    for i in range(n - 1):
        for j in range(len(prof) - 1): bm.faces.new((vv[i][j], vv[i][j + 1], vv[i + 1][j + 1], vv[i + 1][j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    for f in bm.faces:
        c_ = f.calc_center_median(); _, nor = near(c_)
        if f.normal.dot(nor) < 0: f.normal_flip()
    me = bpy.data.meshes.new("살테이프_" + tag); bm.to_mesh(me); bm.free()
    for pl in me.polygons: pl.use_smooth = True
    ob = bpy.data.objects.new("살테이프_" + tag, me); sc.collection.objects.link(ob)
    src_o = face if kind == "얼굴" else body; bv, vs_, kd_ = data[src_o.name]
    me.materials.append(src_o.data.materials[src_o.data.polygons[0].material_index] if kind == "몸" else None)
    if kind == "얼굴":      # 밑 얼굴 그림을 그대로: 가장 가까운 얼굴 면의 UV 를 무게 중심으로 옮김
        uvs = me.uv_layers.new(name="UVMap"); suv = src_o.data.uv_layers.active.data; mats = {}
        for pl in me.polygons:
            _, _, fi, _ = bv.find_nearest(pl.center)      # 면 하나는 밑 얼굴 면 하나의 그림에서만 (그림 조각 경계를 넘어 검은 꼬불선이 생겼음)
            fp = src_o.data.polygons[fi]; ids = list(fp.vertices); lps = list(fp.loop_indices)
            for li in pl.loop_indices:
                p = me.vertices[me.loops[li].vertex_index].co; loc = bv.find_nearest(p)[0]
                n3 = (vs_[ids[1]] - vs_[ids[0]]).cross(vs_[ids[2]] - vs_[ids[0]]).normalized(); loc = p - n3 * (p - vs_[ids[0]]).dot(n3)   # 그 면 평면에 내린 점
                a3, b3, c3 = vs_[ids[0]], vs_[ids[1]], vs_[ids[2]]
                ua, ub, uc = (V((*suv[lps[k]].uv, 0)) for k in range(3))
                uv = barycentric_transform(loc, a3, b3, c3, ua, ub, uc); uvs.data[li].uv = (uv.x, uv.y); mats[fp.material_index] = mats.get(fp.material_index, 0) + 1
        me.materials[0] = src_o.data.materials[max(mats, key=mats.get)]
    # 뼈 무게: 가장 가까운 밑 점(얼굴·몸 중 더 가까운 쪽) 것을 그대로
    for v in me.vertices:
        best = None
        for o in (face, body):
            co, idx, d = data[o.name][2].find(v.co)
            if best is None or d < best[2]: best = (o, idx, d)
        o, idx, _ = best
        for g in o.data.vertices[idx].groups:
            nm = o.vertex_groups[g.group].name; vg = ob.vertex_groups.get(nm) or ob.vertex_groups.new(name=nm); vg.add([v.index], g.weight, "REPLACE")
    ob.parent = arm; ob.matrix_parent_inverse = arm.matrix_world.inverted(); md = ob.modifiers.new("Armature", "ARMATURE"); md.object = arm
    print(f"  테이프 {tag}: {kind}, 길이 {L[-1]*1000:.0f}mm, 폭 {W_*1000:.1f}mm, 두께 {TH*1000:.2f}mm")
    return C
for k, ln in enumerate(lines):
    head, ps = ln.split(":"); kind, *wv = head.split("/"); Wk = float(wv[0]) if wv else W0; SMk = 30 if Wk < 0.006 else 120   # "몸/0.008:..." = 그 줄만 폭 8mm (넓으면 더 많이 다듬음)
    pts = [pix_hit(*map(float, q.split(","))) for q in ps.split()]
    pts = [p for p in pts if p is not None]
    C = make_tape(pts, kind, f"{k}", Wk, SMk)
    if C and kind in MIR:       # 반대쪽(거울) 같은 자리
        make_tape([near(V((-p.x, p.y, p.z)))[0] for p in pts], kind, f"{k}_거울", Wk, SMk)
for o in list(bpy.data.objects):
    if o.name.startswith("Icosphere") or o.type == "CAMERA": bpy.data.objects.remove(o)
bpy.ops.export_scene.gltf(filepath=dst, export_format="GLB", export_morph=True, export_skins=True, export_animations=False)
print("저장", dst)
