"""손을 작고 가늘게 (사용자 2026-12-05 '손 크기를 좀 줄여야겠어. 가늘고 예쁘게' — MPFB 몸의 손이 4번 얼굴에 견줘 크고 두툼했음)
   손목 뼈(Hand.L/R) 머리를 중심으로 손·손가락 살과 뼈를 함께 줄임: 길이(손목→가운데 손가락 방향) --길이 0.90, 너비·두께 --너비 0.84
   손목 쪽은 뼈 무게만큼만 따라와 팔뚝과 매끈하게 이어짐. 모양키가 있으면 같이 옮김
   사용: .bpy_venv/bin/python -I 애니3D/손_가늘게.py -- <인물.glb> <결과.glb> [--길이 0.90] [--너비 0.84]"""
import bpy, sys, numpy as np
from mathutils import Vector
a = sys.argv[sys.argv.index("--") + 1:]
opt = lambda k, d: float(a[a.index(k) + 1]) if k in a else d
SL, SW = opt("--길이", 0.90), opt("--너비", 0.84)
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[0])
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE"); MA = arm.matrix_world
info = {}
for sd in "LR":
    hb = arm.data.bones[f"Hand.{sd}"]; sub = [hb] + list(hb.children_recursive)
    piv = MA @ hb.head_local
    mid = next((b for b in sub if b.name.startswith("Middle1")), None)
    ax = ((MA @ (mid.head_local if mid else hb.tail_local)) - piv).normalized()
    info[sd] = (piv, ax, {b.name for b in sub})
def xf(p, piv, ax):
    d = p - piv; al = d.dot(ax); return piv + ax * (al * SL) + (d - ax * al) * SW
for o in [o for o in bpy.data.objects if o.type == "MESH"]:
    gi = {g.index: g.name for g in o.vertex_groups}; MW = o.matrix_world; MI = MW.inverted(); me = o.data; n = 0
    D = [Vector((0, 0, 0))] * len(me.vertices)
    for v in me.vertices:
        tot = sum(g.weight for g in v.groups)
        if tot <= 0: continue
        dv = Vector((0, 0, 0)); pw = MW @ v.co
        for sd, (piv, ax, names) in info.items():
            w = sum(g.weight for g in v.groups if gi.get(g.group) in names) / tot
            if w > 1e-4: dv += (xf(pw, piv, ax) - pw) * w
        if dv.length > 0: D[v.index] = MI.to_3x3() @ dv; n += 1
    if not n: continue
    if me.shape_keys:
        for kb in me.shape_keys.key_blocks:
            for v in me.vertices: kb.data[v.index].co = kb.data[v.index].co + D[v.index]
    for v in me.vertices: v.co = v.co + D[v.index]
    me.update(); print("손 줄임", o.name, "점", n)
bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode="EDIT"); MAi = MA.inverted()
for sd, (piv, ax, names) in info.items():
    for nm in names:
        eb = arm.data.edit_bones[nm]
        if nm != f"Hand.{sd}": eb.head = MAi @ xf(MA @ eb.head, piv, ax)
        eb.tail = MAi @ xf(MA @ eb.tail, piv, ax)
bpy.ops.object.mode_set(mode="OBJECT")
bpy.ops.export_scene.gltf(filepath=a[1], export_format="GLB", export_morph=True, export_skins=True, export_animations=False)
print("저장", a[1])
