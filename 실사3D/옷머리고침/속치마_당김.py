import bpy, sys, bmesh, numpy as np
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index("--")+1:]; bpy.ops.wm.open_mainfile(filepath=a[0])
pur = np.load(a[2]); MV = float(a[3]); Z0, Z1 = float(a[4]), float(a[5])
dg = bpy.context.evaluated_depsgraph_get(); body = bpy.data.objects["버스킹.body"]
for m in body.modifiers: 
    if m.type == "MASK": m.show_viewport = False
dg.update(); bm0 = bmesh.new(); bm0.from_object(body, dg); bm0.transform(body.matrix_world); tree = BVHTree.FromBMesh(bm0)
o = bpy.data.objects["버스킹.elvs_double_handkerchief_halter_dress"]; me = o.data; mw = o.matrix_world; inv = mw.inverted()
n = 0
for v in me.vertices:
    if not pur[v.index]: continue
    w = min(1, max(0, (v.co.z - Z0) / (Z1 - Z0)))
    if w <= 0: continue
    p = mw @ v.co; loc, nr, i, d = tree.find_nearest(p)
    step = min(w * MV, max(0, d - 0.003))
    if step > 0: v.co = inv @ (p + (loc - p).normalized() * step); n += 1
print("옮긴 점", n)
for m in body.modifiers:
    if m.type == "MASK": m.show_viewport = True
bpy.ops.wm.save_as_mainfile(filepath=a[1])
