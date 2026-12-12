import bpy, sys, numpy as np
a = sys.argv[sys.argv.index("--")+1:]; bpy.ops.wm.open_mainfile(filepath=a[0]); pur = np.load(a[2]); Z = float(a[3])
o = bpy.data.objects["버스킹.elvs_double_handkerchief_halter_dress"]; me = o.data
base = o.material_slots[0].material; m = base.copy(); m.name = "속치마허리_남색"
for nd in list(m.node_tree.nodes):
    if nd.type == "BSDF_PRINCIPLED":
        for l in list(nd.inputs["Base Color"].links): m.node_tree.links.remove(l)
        nd.inputs["Base Color"].default_value = tuple(float(x) for x in a[4].split(",")) + (1,)
o.data.materials.append(m); mi = len(o.data.materials) - 1; n = 0
for p in me.polygons:
    if any(pur[v] for v in p.vertices) and me.vertices[p.vertices[0]].co.z > Z: p.material_index = mi; n += 1
print("남색 면", n); bpy.ops.wm.save_as_mainfile(filepath=a[1])
