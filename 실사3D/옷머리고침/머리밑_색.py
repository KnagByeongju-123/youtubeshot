import bpy, sys
a = sys.argv[sys.argv.index("--")+1:]; bpy.ops.wm.open_mainfile(filepath=a[0]); col = [float(x) for x in a[2].split(",")]
for n in ("머리밑", "머리밑_보충"):
    for s in bpy.data.objects[n].material_slots:
        m = s.material
        for nd in m.node_tree.nodes:
            for k in ("Base Color", "Color"):
                if k in nd.inputs and not nd.inputs[k].is_linked and len(nd.inputs[k].default_value) >= 3:
                    print(n, nd.name, k, tuple(round(x,4) for x in nd.inputs[k].default_value)); nd.inputs[k].default_value = (*col, 1)
bpy.ops.wm.save_as_mainfile(filepath=a[1])
