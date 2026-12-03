"""[시험 중단 2026-12-03: 사용자 '맞추기 힘들듯' — 옷이 살에 비치고(살이 옷을 뚫음) 부츠가 발에 안 맞았음. 다시 할 때 이어서 고칠 것]
MakeHuman 옷(CC0)을 Rocketbox 인물(여자모델6번 = 여자아나운서6.glb, 수영복 차림)에 입혀 새 GLB 로 (사용자 2026-12-03 '여자모델6번은 옷을 자유롭게 입을 수 있게')
사용: BLENDER_USER_RESOURCES=$PWD/models/blender_user .bpy_venv/bin/python -I 실사3D/옷입히기.py <인물.glb> <결과.glb> --옷 이름1,이름2,... [--옷색 이름=r,g,b;...]
  옷 이름 = MPFB data/clothes 폴더 이름 (기본 자료 + models/mh_옷/<묶음>/clothes/* 를 그 폴더에 링크해 둠 — MakeHuman 자료 묶음 shirts01·pants01·dress01·skirts01·shoes01·suits01·02, 모두 CC0)
  예: --옷 toigo_fisherman_sweater,toigo_wool_pants,toigo_ankle_boots_male
하는 일:
  1) MPFB 로 MakeHuman 기본 여자 몸을 만들고 옷을 입힘 (옷은 그 몸에 맞게 만들어져 있음)
  2) 관절 자리(어깨·팔꿈치·손목·엉덩이·무릎·발목·목·머리)를 맞추는 부드러운 공간 휘기(TPS)로 MakeHuman 몸·옷을 Rocketbox 몸 쪽으로 옮김
  3) 옷 점마다 가장 가까운 MakeHuman 몸 면에 붙여 두고(면 안 자리 + 면에서 떨어진 거리), MakeHuman 몸을 Rocketbox 몸 겉면으로 옮기면 옷도 따라감
  4) 몸 안으로 들어간 옷 점은 몸 밖 4mm 로 밀어냄, 옷에 덮인 Rocketbox 몸 살은 지움(앉거나 팔을 굽힐 때 살이 옷을 뚫지 않게)
  5) 옷 점마다 Rocketbox 몸의 뼈 무게를 옮겨 붙이고 같은 뼈대에 연결 → GLB 로 저장 (촬영 도구들이 그대로 씀)
"""
import bpy, sys, os, math
import numpy as np
import mathutils
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
import bmesh
import addon_utils; addon_utils.enable('bl_ext.user_default.mpfb', default_set=True)
from bl_ext.user_default.mpfb.services.humanservice import HumanService

a = sys.argv[1:]
src, dst = a[0], a[1]
def opt(k, d):
    return a[a.index(k) + 1] if k in a else d
ITEMS = [s for s in opt("--옷", "toigo_fisherman_sweater,toigo_wool_pants,toigo_ankle_boots_male").split(",") if s]
COLS = {}
for kv in [s for s in opt("--옷색", "").split(";") if s]:
    k, v = kv.split("="); COLS[k] = tuple(float(x) for x in v.split(","))

for o in list(bpy.data.objects): bpy.data.objects.remove(o)
# ── 1) MakeHuman 몸 + 옷 ─────────────────────────────
info = HumanService._create_default_human_info_dict()
info["phenotype"].update({"gender": 0.0, "age": 0.5, "muscle": 0.5, "weight": 0.45, "height": 0.6, "proportions": 0.6})
info.update({"clothes": [f"{n}/{n}.mhclo" for n in ITEMS], "rig": "default"})
st = HumanService.get_default_deserialization_settings(); st["subdiv_levels"] = 0
HumanService.deserialize_from_dict(info, st)
MH = set(bpy.data.objects)
rig = next(o for o in MH if o.type == "ARMATURE")
mhb = next(o for o in MH if o.type == "MESH" and o.name == "Human")
cl = [o for o in MH if o.type == "MESH" and o is not mhb]
print("옷 조각:", [o.name for o in cl])
dg = bpy.context.evaluated_depsgraph_get()
def rest_mesh(o, keep_mask):
    """armature 없이 쉼 자세 그대로(마스크는 원하면 적용) 점·면"""
    for m in o.modifiers:
        if m.type == "ARMATURE": m.show_viewport = False
        if m.type == "MASK": m.show_viewport = keep_mask
    bpy.context.view_layer.update(); dg_ = bpy.context.evaluated_depsgraph_get(); ev = o.evaluated_get(dg_)
    me = bpy.data.meshes.new_from_object(ev); me.transform(o.matrix_world); return me
def mh_head(n): return np.array(rig.matrix_world @ rig.data.bones[n].head_local)
# ── Rocketbox 인물 ─────────────────────────────
before = set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=os.path.abspath(src))
RB = [o for o in bpy.data.objects if o not in before]
arm = next(o for o in RB if o.type == "ARMATURE")
rbb = max((o for o in RB if o.type == "MESH"), key=lambda o: len(o.data.vertices))
def rb_head(n): return np.array(arm.matrix_world @ arm.data.bones[n].head_local)
# 쉼 자세 몸 (모양 키 끔, 뼈대 변형 없음)
for m in rbb.modifiers: m.show_viewport = False
bpy.context.view_layer.update()
rbme = bpy.data.meshes.new_from_object(rbb.evaluated_get(bpy.context.evaluated_depsgraph_get())); rbme.transform(rbb.matrix_world)
for m in rbb.modifiers: m.show_viewport = True
RV = np.array([v.co for v in rbme.vertices]); rb_bm = bmesh.new(); rb_bm.from_mesh(rbme); bmesh.ops.triangulate(rb_bm, faces=rb_bm.faces[:])
rb_bvh = BVHTree.FromBMesh(rb_bm); rb_bm.normal_update()
# ── 2) 관절 맞추기 (TPS) ─────────────────────────────
PAIRS = [("spine05", "Hips"), ("neck01", "Neck"), ("head", "Head")]
for s in "LR":
    PAIRS += [(f"upperarm01.{s}", f"UpperArm.{s}"), (f"lowerarm01.{s}", f"ForeArm.{s}"), (f"wrist.{s}", f"Hand.{s}"),
              (f"upperleg01.{s}", f"UpperLeg.{s}"), (f"lowerleg01.{s}", f"LowerLeg.{s}"), (f"foot.{s}", f"Foot.{s}"), (f"clavicle.{s}", f"Shoulder.{s}")]
P, Q = [], []
for m_, r_ in PAIRS:
    if m_ not in rig.data.bones or r_ not in arm.data.bones: print("  관절 없음", m_, r_); continue
    P.append(mh_head(m_)); Q.append(rb_head(r_))
mhme = rest_mesh(mhb, True); MV0 = np.array([v.co for v in mhme.vertices])
P.append(np.array([0, MV0[:, 1].mean(), MV0[:, 2].max()])); Q.append(np.array([0, RV[:, 1].mean(), RV[:, 2].max()]))   # 정수리
for s, sg in (("L", 1), ("R", -1)):                                   # 발끝(땅)
    P.append(np.array([sg * 0.12, MV0[:, 1].min(), MV0[:, 2].min()])); Q.append(np.array([sg * 0.13, RV[:, 1].min(), RV[:, 2].min()]))
P, Q = np.array(P), np.array(Q)
n = len(P); K = np.linalg.norm(P[:, None] - P[None], axis=2); Pm = np.hstack([np.ones((n, 1)), P])
L_ = np.zeros((n + 4, n + 4)); L_[:n, :n] = K + np.eye(n) * 1e-3; L_[:n, n:] = Pm; L_[n:, :n] = Pm.T
Wt = np.linalg.solve(L_, np.vstack([Q, np.zeros((4, 3))]))
def tps(X):
    X = np.asarray(X); return np.linalg.norm(X[:, None] - P[None], axis=2) @ Wt[:n] + np.hstack([np.ones((len(X), 1)), X]) @ Wt[n:]
print(f"  관절 {n}쌍, 맞춘 뒤 오차 {np.abs(tps(P) - Q).max() * 100:.1f}cm")
# MakeHuman 몸 (마스크 적용 = 옷 밑 도우미 빼고) 삼각형
mb = bmesh.new(); mb.from_mesh(mhme); bmesh.ops.triangulate(mb, faces=mb.faces[:]); mb.verts.ensure_lookup_table()
MW = tps(np.array([v.co for v in mb.verts]))
for v, c in zip(mb.verts, MW): v.co = V(c)
mb.normal_update(); mb.faces.ensure_lookup_table()
TRI = np.array([[v.index for v in f.verts] for f in mb.faces])
mbvh = BVHTree.FromBMesh(mb)
# ── 3) 옷 점을 MakeHuman 몸 면에 붙임 ─────────────────────────────
def frame(A, B, C):
    e1 = B - A; nn = np.cross(e1, C - A); nn /= np.linalg.norm(nn, axis=-1, keepdims=True) + 1e-12; e1 /= np.linalg.norm(e1, axis=-1, keepdims=True) + 1e-12
    return e1, np.cross(nn, e1), nn
CLM = []
for o in cl:
    me = rest_mesh(o, False); X = tps(np.array([v.co for v in me.vertices]))
    fi, bw, loc_d = [], [], []
    for x in X:
        loc, nrm, idx, d = mbvh.find_nearest(V(x)); fi.append(idx)
        A, B, C = (MW[i] for i in TRI[idx]); w = mathutils.geometry.barycentric_transform(loc, V(A), V(B), V(C), V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1))); bw.append(tuple(w))
    fi = np.array(fi); bw = np.array(bw)
    A, B, C = (MW[TRI[fi, k]] for k in range(3)); e1, e2, nn = frame(A, B, C)
    base = (bw[:, :1] * A + bw[:, 1:2] * B + bw[:, 2:] * C); d_ = X - base
    loc3 = np.stack([(d_ * e1).sum(1), (d_ * e2).sum(1), (d_ * nn).sum(1)], 1)
    CLM.append((o, me, fi, bw, loc3))
# MakeHuman 몸을 Rocketbox 몸 겉면으로 (가장 가까운 겉면 점, 옮김 양을 이웃끼리 고르게 → 팔·다리 사이로 잘못 끌려가지 않게)
D = np.zeros_like(MW)
for i, x in enumerate(MW):
    loc, nrm, idx, d = rb_bvh.find_nearest(V(x)); D[i] = np.array(loc) - x
nb = [[] for _ in range(len(MW))]
for e in mb.edges: i, j = e.verts[0].index, e.verts[1].index; nb[i].append(j); nb[j].append(i)
for it in range(int(opt("--고르게", "4"))):
    D = 0.5 * D + 0.5 * np.array([D[l].mean(0) if l else D[i] for i, l in enumerate(nb)])
MW2 = MW + D
# 옷 점 다시 놓기
OUT = []
for o, me, fi, bw, loc3 in CLM:
    A, B, C = (MW2[TRI[fi, k]] for k in range(3)); e1, e2, nn = frame(A, B, C)
    X = bw[:, :1] * A + bw[:, 1:2] * B + bw[:, 2:] * C + loc3[:, :1] * e1 + loc3[:, 1:2] * e2 + loc3[:, 2:] * nn
    # ── 4) 몸 안으로 들어간 점은 밖으로 ──
    GAP = float(opt("--틈", "0.004")); npush = 0
    for i, x in enumerate(X):
        loc, nrm, idx, d = rb_bvh.find_nearest(V(x))
        s_ = (V(x) - loc).dot(nrm)
        if s_ < GAP: X[i] = np.array(loc + nrm * GAP); npush += 1
    for v, c in zip(me.vertices, X): v.co = V(c)
    me.update(); print(f"  {o.name}: 점 {len(X)}, 몸 밖으로 민 점 {npush}")
    OUT.append((o, me))
# ── 새 옷 물체 (Rocketbox 뼈대에 연결) ──
newo = []
for o, me in OUT:
    me.materials.clear()
    for m in o.data.materials: me.materials.append(m)
    nm = o.name.split(".")[-1] if "." in o.name else o.name
    no = bpy.data.objects.new("옷_" + nm, me); bpy.context.scene.collection.objects.link(no); newo.append(no)
    for m in me.materials:                                              # 옷 그림의 투명도(가장자리용)를 끔 — 투명으로 저장돼 살·수영복이 옷에 줄무늬처럼 비쳤음
        if not m or not m.use_nodes: continue
        for bs in [nd for nd in m.node_tree.nodes if nd.type == "BSDF_PRINCIPLED"]:
            for l in list(bs.inputs["Alpha"].links): m.node_tree.links.remove(l)
            bs.inputs["Alpha"].default_value = 1.0
        if hasattr(m, "blend_method"): m.blend_method = "OPAQUE"
        if hasattr(m, "surface_render_method"): m.surface_render_method = "DITHERED"
    key = next((k for k in COLS if k in o.name.lower()), None)
    if key:
        for m in me.materials:
            if not m or not m.use_nodes: continue
            bs = next((nd for nd in m.node_tree.nodes if nd.type == "BSDF_PRINCIPLED"), None)
            if bs is None: continue
            inp = bs.inputs["Base Color"]; c = COLS[key]
            if inp.links:
                src_ = inp.links[0].from_socket; mx = m.node_tree.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs["Factor"].default_value = 1
                m.node_tree.links.new(src_, mx.inputs[6]); mx.inputs[7].default_value = (*c, 1); m.node_tree.links.new(mx.outputs[2], inp)
            else: inp.default_value = (*c, 1)
# 뼈 무게 옮기기 (Rocketbox 몸 → 옷): 가장 가까운 몸 면의 세 점 무게를 면 안 자리로 섞음
gname = {g.index: g.name for g in rbb.vertex_groups}
VW = [{gname[g.group]: g.weight for g in v.groups if g.group in gname} for v in rbb.data.vertices]
rb_bm.faces.ensure_lookup_table()
for no in newo:
    for nm_ in set(gname.values()): no.vertex_groups.new(name=nm_)
    acc = {}
    for v in no.data.vertices:
        loc, nrm, idx, d = rb_bvh.find_nearest(v.co); f = rb_bm.faces[idx]; vs = [x.index for x in f.verts]
        w = mathutils.geometry.barycentric_transform(loc, *(V(RV[i]) for i in vs), V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1)))
        tot = {}
        for wi, vi in zip(w, vs):
            for g, ww in VW[vi].items(): tot[g] = tot.get(g, 0) + max(wi, 0) * ww
        s_ = sum(tot.values()) or 1
        for g, ww in tot.items():
            if ww / s_ > 0.01: no.vertex_groups[g].add([v.index], ww / s_, "REPLACE")
    no.parent = arm; no.matrix_parent_inverse = arm.matrix_world.inverted(); md = no.modifiers.new("Armature", "ARMATURE"); md.object = arm   # 뼈대 물체의 회전·크기를 한 번 더 받지 않게 (처음엔 옷이 엉뚱한 곳에 가 안 보였음)
# ── 옷에 덮인 몸 살 지우기 (몸 점에서 바깥쪽으로 쏴서 4cm 안에 옷이 있으면 덮인 것) ──
cb = bmesh.new()
for no in newo: cb.from_mesh(no.data)
cbvh = BVHTree.FromBMesh(cb)
rbme.calc_normals_split() if hasattr(rbme, "calc_normals_split") else None
cov = np.zeros(len(rbb.data.vertices), bool)
for i, v in enumerate(rbme.vertices):
    h = cbvh.ray_cast(v.co + v.normal * 0.001, v.normal, float(opt("--덮임", "0.04")))
    cov[i] = h[0] is not None
bm = bmesh.new(); bm.from_mesh(rbb.data); bm.faces.ensure_lookup_table()
kill = [f for f in bm.faces if all(cov[x.index] for x in f.verts)]
bmesh.ops.delete(bm, geom=kill, context="FACES"); bm.to_mesh(rbb.data); bm.free(); rbb.data.update()
print(f"  옷에 덮인 몸 면 {len(kill)}개 지움")
# MakeHuman 것 지우고 저장
for o in MH: bpy.data.objects.remove(o, do_unlink=True)
bpy.ops.export_scene.gltf(filepath=os.path.abspath(dst), export_format="GLB", export_morph=True, export_skins=True, export_animations=False, export_image_format="AUTO")
print("→", dst, f"{os.path.getsize(dst) / 1e6:.1f}MB")
