"""몸 GLB 를 목까지만 남김: 머리 부품(머리카락·눈썹·속눈썹·눈·이·혀)을 지우고 몸은 --높이(세상 좌표 z)에서 평평하게 잘라 뚜껑을 덮음
   (사용자 2026-12-05 "0번은 목까지만 있는 게 낫겠어" — 다른 모델 얼굴을 끼우는 몸, 애니3D/얼굴바꾸기.py)
   사용: .bpy_venv/bin/python -I 애니3D/몸_목까지.py -- <몸.glb> <결과.glb> <높이 1.40>"""
import bpy, bmesh, sys
a = sys.argv[sys.argv.index("--") + 1:]
src, dst, cz = a[0], a[1], float(a[2])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
for o in list(bpy.data.objects):
    if o.type == "MESH" and (o.name.startswith("Icosphere") or not o.name.endswith(".body")): bpy.data.objects.remove(o)
o = next(o for o in bpy.data.objects if o.type == "MESH"); mw = o.matrix_world
bm = bmesh.new(); bm.from_mesh(o.data)
from mathutils import Vector
mi = mw.inverted(); co = mi @ Vector((0, 0, cz)); no = (mw.to_3x3().transposed() @ Vector((0, 0, 1))).normalized()
r = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no, clear_outer=True)
cut = [e for e in r["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
bnd = [e for e in bm.edges if e.is_boundary and abs((mw @ e.verts[0].co).z - cz) < 1e-4 and abs((mw @ e.verts[1].co).z - cz) < 1e-4]
fl = bmesh.ops.triangle_fill(bm, edges=bnd, use_beauty=True, use_dissolve=False)
gone = bnd
bm.to_mesh(o.data); bm.free()
print("지운 면", len(gone), "남은 점", len(o.data.vertices), "꼭대기", round(max((mw @ v.co).z for v in o.data.vertices), 3))
bpy.ops.export_scene.gltf(filepath=dst, export_format="GLB", export_morph=True, export_skins=True, export_animations=False)
