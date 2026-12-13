import bpy, sys
a = sys.argv[sys.argv.index("--")+1:]; bpy.ops.wm.open_mainfile(filepath=a[0])
o = bpy.data.objects["머리밑"]; body = bpy.data.objects["버스킹.body"]
sw = o.modifiers.new("두피에붙임", "SHRINKWRAP"); sw.target = body; sw.wrap_method = "NEAREST_SURFACEPOINT"; sw.wrap_mode = "OUTSIDE_SURFACE"; sw.offset = float(a[2]) if len(a) > 2 else 0.003
i = o.modifiers.find("Armature"); o.modifiers.move(o.modifiers.find("두피에붙임"), i + 1)
print([m.name for m in o.modifiers])
bpy.ops.wm.save_as_mainfile(filepath=a[1])
