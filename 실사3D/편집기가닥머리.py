"""MPFB '헤어 에디터' 자료(haireditor 묶음: hair.blend·fur.blend — 곡선 가닥으로 만든 머리·수염·눈썹·속눈썹·털)를 우리 모델에 씌움
(사용자 2026-12-12 'haireditor.zip 이건 기능이 좋으면 모델만들기에 추가')
   자료는 MakeHuman 기본 몸(꼭짓점 19158개) 위에서 만든 가닥 → 우리 모델도 같은 몸 구조(같은 꼭짓점 번호)라
   가닥 뿌리가 붙은 삼각형·자리(무게중심 좌표)를 기본 몸에서 찾아 우리 몸의 같은 삼각형 같은 자리로 옮기고,
   가닥 모양은 뿌리 삼각형의 방향(법선·옆) 기준으로 그대로 옮김(머리 크기 비율만큼 늘이고 줄임).
   결과는 판머리_가닥.py 와 같은 꼴: LongHair(곡선) + 머리밑_보충(두피 덮개) + .가닥머리.npz(긴머리.py 로 바람·무중력에 날림)

   준비(한 번): .bpy_venv/bin/python -I 실사3D/편집기가닥머리.py 준비   → models/haireditor/<이름>.npz · ref_human.npz
   쓰기:  .bpy_venv/bin/python -I 실사3D/편집기가닥머리.py -- <모델.blend> <결과.blend> --머리 hair_to_shoulder[+wild_eyebrow]
          [--설정 '{"멜라닌":0.9}'] [--가닥저장 <npz>] [--가닥 30000] [--점 36] [--덮개 on|off]
   이름(hair.blend): basic_short_hair · short_cap · short_crown · short_hedgehog · hedgehog · hair_to_shoulder · straight_hair_to_shoulder ·
          short_ponnytail(+tail_base 묶은 자리) · back_pigtail · 수염 wild_beard·wild_thick_beard·wild_moustache·wild_thick_moustache ·
          눈썹 wild_eyebrow·wild_thick_eyebrow · 속눈썹 basic_lashes_upper·basic_lashes_lower ; fur.blend 의 fur_* (털)"""
import bpy, sys, os, json, numpy as np, mathutils

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); HE = os.path.join(ROOT, "models", "haireditor")


def resample(P, n):
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    if d[-1] < 1e-7: return np.repeat(P[:1], n, 0)
    t = np.linspace(0, d[-1], n); return np.stack([np.interp(t, d, P[:, k]) for k in range(3)], 1)


if sys.argv[-1] == "준비":
    NPP = 36
    for fn in ("hair.blend", "fur.blend"):
        bpy.ops.wm.open_mainfile(filepath=os.path.join(HE, fn), load_ui=False); dg = bpy.context.evaluated_depsgraph_get()
        if fn == "fur.blend":                                              # 기본 몸(모양 키 섞인 그대로, 가림·털 수정자 끔)
            h = bpy.data.objects["Human"]
            for m in h.modifiers: m.show_viewport = False
            dg.update(); e = h.evaluated_get(dg); me = e.to_mesh(); me.calc_loop_triangles()
            V = np.array([h.matrix_world @ v.co for v in me.vertices], np.float32); T = np.array([t.vertices[:] for t in me.loop_triangles], np.int32)
            e.to_mesh_clear(); np.savez_compressed(os.path.join(HE, "ref_human.npz"), V=V, T=T); print("기본 몸", V.shape, T.shape)
        for o in bpy.data.objects:
            if o.type != "CURVES" or not len(o.data.curves): continue
            if o.data.surface: o.data.surface = None
            c = o.evaluated_get(dg).data; P = np.empty((len(c.points), 3), np.float32); c.points.foreach_get("position", P.reshape(-1))
            P = (np.array(o.matrix_world) @ np.c_[P, np.ones(len(P))].T).T[:, :3]
            off = np.array([cv.first_point_index for cv in c.curves]); ln = np.array([cv.points_length for cv in c.curves])
            S = np.stack([resample(P[o_:o_ + l_], NPP) for o_, l_ in zip(off, ln) if l_ >= 2]).astype(np.float32)
            nm = o.name if fn == "hair.blend" else o.name   # fur_* 는 이름 그대로
            np.savez_compressed(os.path.join(HE, nm + ".npz"), pts=S); print(fn, nm, S.shape)
    sys.exit(0)

a = sys.argv[sys.argv.index("--") + 1:]
src, dst = a[0], a[1]
def opt(k, d=None): return a[a.index(k) + 1] if k in a else d
bpy.ops.wm.open_mainfile(filepath=src); sc = bpy.context.scene
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
body = next(o for o in bpy.data.objects if o.type == "MESH" and o.name.endswith(".body"))
rng = np.random.default_rng(int(opt("--씨앗", "3")))

# ── 예전 머리 지우기(MPFB 판 머리·가닥·두피 덮개·장식) ──
HAIRS = ("bob", "long0", "ponytail", "braid", "short0", "afro", "hair", "toigo", "cortu", "culturalibre", "elvs", "faydaen", "littleright", "o4saken", "rehman", "sonntag", "learning")
NOTHAIR = ("eyebrow", "eyelash", "flats", "shoe", "boot", "dress", "skirt", "shirt", "pants", "suit", "body", "teeth", "tongue", "eye", "top")
for o in list(bpy.data.objects):
    n = o.name.lower()
    if o.name.startswith(("LongHair", "머리밑", "머리장식")) or (o.type == "MESH" and any(h in n for h in HAIRS) and not any(x in n for x in NOTHAIR)):
        print("예전 머리 지움:", o.name); bpy.data.objects.remove(o)

# ── 우리 몸(가림 수정자 끄고 같은 꼭짓점 번호로) · 기본 몸 ──
masks = [m for m in body.modifiers if m.type == "MASK" and m.show_viewport]
for m in masks: m.show_viewport = False
dg = bpy.context.evaluated_depsgraph_get(); dg.update(); e = body.evaluated_get(dg); me = e.to_mesh()
VO = np.array([body.matrix_world @ v.co for v in me.vertices], np.float64); e.to_mesh_clear()
for m in masks: m.show_viewport = True
R = np.load(os.path.join(HE, "ref_human.npz")); VR, T = R["V"].astype(np.float64), R["T"]
assert len(VO) == len(VR), f"몸 꼭짓점 수가 달라 옮길 수 없음 {len(VO)} {len(VR)}"
head = np.where(VR[:, 2] > VR[:, 2].max() - 0.25)[0]                 # 머리(정수리에서 25cm) 크기 비율 = 가닥 길이 비율
scale = float(np.linalg.norm(np.ptp(VO[head], 0)) / np.linalg.norm(np.ptp(VR[head], 0)))
from mathutils.bvhtree import BVHTree
bvh = BVHTree.FromPolygons([tuple(v) for v in VR], [tuple(t) for t in T])

def frames(V, tri):
    A, B, C = V[tri[:, 0]], V[tri[:, 1]], V[tri[:, 2]]
    n = np.cross(B - A, C - A); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
    t = B - A; t -= n * (t * n).sum(1, keepdims=True); t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-12
    return A, B, C, t, np.cross(n, t), n

out = []
for nm in opt("--머리", "hair_to_shoulder").split("+"):
    S = np.load(os.path.join(HE, nm + ".npz"))["pts"].astype(np.float64)
    if "fur_" not in nm and "beard" not in nm and "moustache" not in nm and "eyebrow" not in nm and "lashes" not in nm:   # 머리: 얼굴(턱·뺨)에 뿌리 둔 가닥은 버림 — 자료에 턱 밑 가닥 92개가 섞여 있었음(hair_to_shoulder)
        r_ = S[:, 0]; S = S[~((r_[:, 1] < -0.04) & (r_[:, 2] < VR[:, 2].max() - 0.10))]
    mx = int(opt("--가닥", "30000"))
    if len(S) > mx: S = S[rng.choice(len(S), mx, replace=False)]
    ti, bc = np.empty(len(S), int), np.empty((len(S), 3))
    for k, r in enumerate(S[:, 0]):
        loc, nn, fi, d = bvh.find_nearest(mathutils.Vector(r)); ti[k] = fi
        A, B, C = (mathutils.Vector(VR[i]) for i in T[fi]); bc[k] = mathutils.geometry.barycentric_transform(loc, A, B, C, mathutils.Vector((1, 0, 0)), mathutils.Vector((0, 1, 0)), mathutils.Vector((0, 0, 1)))
    tri = T[ti]; print("  뿌리~기본 몸 거리 중간값(mm)", round(float(np.median([bvh.find_nearest(mathutils.Vector(r))[3] for r in S[:200, 0]])) * 1000, 2))
    A, B, C, t0, b0, n0 = frames(VR, tri); root0 = bc[:, :1] * A + bc[:, 1:2] * B + bc[:, 2:3] * C
    D = S - root0[:, None]; L = np.stack([(D * t0[:, None]).sum(2), (D * b0[:, None]).sum(2), (D * n0[:, None]).sum(2)], 2)   # 뿌리 삼각형 기준 좌표
    A, B, C, t1, b1, n1 = frames(VO, tri); root1 = bc[:, :1] * A + bc[:, 1:2] * B + bc[:, 2:3] * C
    out.append(root1[:, None] + scale * (L[..., :1] * t1[:, None] + L[..., 1:2] * b1[:, None] + L[..., 2:3] * n1[:, None]))
    print("가닥", nm, S.shape, "머리 크기 비율", round(scale, 3))
NP = int(opt("--점", "36")); out = np.concatenate([o if o.shape[1] == NP else np.stack([resample(s, NP) for s in o]) for o in out]).astype(np.float64); N = len(out)

# ── 몸 속으로 들어간 점은 살 밖으로(옮기며 얼굴형이 달라 이마·볼을 뚫을 수 있음) ──
be = body.evaluated_get(dg); bme = be.to_mesh()
bvh2 = BVHTree.FromPolygons([body.matrix_world @ v.co for v in bme.vertices], [p.vertices[:] for p in bme.polygons]); be.to_mesh_clear()
pushed = 0
for k in range(N):
    for j in range(1, NP):
        p = mathutils.Vector(out[k, j]); loc, nn, fi, d = bvh2.find_nearest(p)
        if loc is not None and (p - loc).dot(nn) < 0.0008: out[k, j] = loc + nn * 0.0008; pushed += 1
print("살 속 점을 밖으로", pushed)

# ── 두피 덮개(가닥이 지나는 머리 살을 짙은 뿌리 색 판으로) ──
cfg = {"멜라닌": 0.88, "붉은기": 0.5, "윤기": 0.2, "색편차": 0.18}
if opt("--설정"): cfg.update(json.loads(opt("--설정")))
_hp = os.path.join(HERE, "긴머리.py"); _hs = {"__file__": _hp}; exec(open(_hp, encoding="utf-8").read(), _hs)
hb = next(b for b in ("head", "Head") if b in arm.pose.bones)
if opt("--덮개", "on") != "off":
    from mathutils.kdtree import KDTree
    roots = out[:, :4].reshape(-1, 3); kd = KDTree(len(roots))
    for i, p in enumerate(roots): kd.insert(p, i)
    kd.balance()
    be = body.evaluated_get(dg); bme = be.to_mesh(); bw = body.matrix_world
    BV = [bw @ v.co for v in bme.vertices]; BN = [(bw.to_3x3() @ v.normal).normalized() for v in bme.vertices]
    cf = [p.vertices[:] for p in bme.polygons if kd.find(bw @ p.center)[2] < float(opt("--덮개거리", "0.008"))]
    be.to_mesh_clear()
    if cf:
        m = bpy.data.materials.new("머리밑"); m.use_nodes = True; bs = m.node_tree.nodes["Principled BSDF"]
        bs.inputs["Base Color"].default_value = tuple(cfg.get("받침색", (0.035, 0.022, 0.016))) + (1,); bs.inputs["Roughness"].default_value = 1.0
        used = sorted({i for f in cf for i in f}); ix = {v: k for k, v in enumerate(used)}
        cm = bpy.data.meshes.new("머리밑_보충"); cm.from_pydata([tuple(BV[i] + BN[i] * 0.0006) for i in used], [], [tuple(ix[i] for i in f) for f in cf]); cm.update()
        for pg in cm.polygons: pg.use_smooth = True
        cm.materials.append(m); co = bpy.data.objects.new("머리밑_보충", cm); sc.collection.objects.link(co)
        co.parent = arm; co.parent_type = "BONE"; co.parent_bone = hb; bpy.context.view_layer.update(); co.matrix_world = mathutils.Matrix.Identity(4)
        _hs["fade_cap"]([co]); print("두피 덮개: 면", len(cf))

# ── 가닥 곡선 ──
hc = bpy.data.hair_curves.new("LongHair"); hc.add_curves([NP] * N); hc.position_data.foreach_set("vector", out.reshape(-1).astype(np.float32))
rad = hc.attributes.get("radius") or hc.attributes.new("radius", "FLOAT", "POINT")
rad.data.foreach_set("value", (np.linspace(1.0, 0.3, NP)[None, :] * 0.00034 * rng.uniform(0.8, 1.2, (N, 1))).reshape(-1).astype(np.float32))
HAIR = bpy.data.objects.new("LongHair", hc); sc.collection.objects.link(HAIR); hc.materials.append(_hs["_hair_mat"](cfg))
HAIR.parent = arm; HAIR.parent_type = "BONE"; HAIR.parent_bone = hb; bpy.context.view_layer.update(); HAIR.matrix_world = mathutils.Matrix.Identity(4); bpy.context.view_layer.update()
HAIR["편집기가닥머리"] = opt("--머리", "hair_to_shoulder")
if opt("--가닥저장"):
    hbw = arm.matrix_world @ arm.pose.bones[hb].head
    VA = np.array([body.matrix_world @ vv.co for vv in body.data.vertices]); Hb = float(VA[:, 2].max() - VA[:, 2].min())
    np.savez_compressed(opt("--가닥저장"), pts=(out - np.array(hbw)).astype(np.float16), height=np.float32(Hb),
                        span=np.float32(hbw.z - min((arm.matrix_world @ b_.head).z for b_ in arm.pose.bones)), cfg=json.dumps(cfg, ensure_ascii=False))
    print("가닥 저장", opt("--가닥저장"))
for o in [o for o in bpy.data.objects if o.type in ("CAMERA", "LIGHT")]: bpy.data.objects.remove(o)
bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=dst); print("저장", dst, "가닥", N)
