import bpy, sys
a = sys.argv[sys.argv.index("--")+1:]; bpy.ops.wm.open_mainfile(filepath=a[0]); DY = float(a[2])
arm = next(o for o in bpy.data.objects if o.type=="ARMATURE"); hy = (arm.matrix_world @ arm.pose.bones["head"].head).y
for n in ("머리밑", "머리밑_보충"):
    o = bpy.data.objects[n]; mw = o.matrix_world
    ids = [v.index for v in o.data.vertices if (mw @ v.co).y < hy - DY]
    vg = o.vertex_groups.get("앞숨김") or o.vertex_groups.new(name="앞숨김"); vg.add(ids, 1.0, "REPLACE")
    mk = o.modifiers.get("앞숨김") or o.modifiers.new("앞숨김", "MASK"); mk.vertex_group = vg.name; mk.invert_vertex_group = True
    ai = o.modifiers.find("Armature"); o.modifiers.move(o.modifiers.find("앞숨김"), ai + 1 if ai >= 0 else 0)
    print(n, "숨김", len(ids), "/", len(o.data.vertices))
bpy.ops.wm.save_as_mainfile(filepath=a[1])
