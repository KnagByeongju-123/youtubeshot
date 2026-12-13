import bpy, sys, bmesh
from mathutils.kdtree import KDTree
a = sys.argv[sys.argv.index("--")+1:]; bpy.ops.wm.open_mainfile(filepath=a[0]); R = float(a[2])
d = bpy.data.objects["버스킹.elvs_double_handkerchief_halter_dress"]; bm = bmesh.new(); bm.from_mesh(d.data)
bd = [d.matrix_world @ v.co for v in bm.verts if v.is_boundary and v.co.z > 1.1]
kd = KDTree(len(bd)); [kd.insert(p, i) for i, p in enumerate(bd)]; kd.balance()
b = bpy.data.objects["버스킹.body"]; vg = b.vertex_groups["옷아래"]; gi = vg.index; mw = b.matrix_world
rm = []
for v in b.data.vertices:
    if any(g.group == gi for g in v.groups):
        p = mw @ v.co
        if p.y < -0.05 and p.z > 1.1 and kd.find(p)[2] < R: rm.append(v.index)
vg.remove(rm); print("살린 살 점", len(rm))
bpy.ops.wm.save_as_mainfile(filepath=a[1])
