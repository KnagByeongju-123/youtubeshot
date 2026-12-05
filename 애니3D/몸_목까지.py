"""몸 GLB 를 목까지만 남김: 머리 부품(머리카락·눈썹·속눈썹·눈·이·혀)을 지우고 몸은 --높이(세상 좌표 z)에서 평평하게 잘라 뚜껑을 덮음
   (사용자 2026-12-05 "0번은 목까지만 있는 게 낫겠어" — 다른 모델 얼굴을 끼우는 몸, 애니3D/얼굴바꾸기.py)
   사용: .bpy_venv/bin/python -I 애니3D/몸_목까지.py -- <몸.glb> <결과.glb> <높이 1.40> [--늘림 0.03] [--좁힘 0.95] [--옷남김]"""
import bpy, bmesh, sys
a = sys.argv[sys.argv.index("--") + 1:]
src, dst, cz = a[0], a[1], float(a[2])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
for o in list(bpy.data.objects):
    HEADP = ("eyebrow", "eyelash", "high-poly", "teeth", "tongue", "bob", "hair", "bun", "ponytail", "braid")      # --옷남김: 옷·신발은 두고 머리 부품만 지움 (사용자 2026-12-05 '고급진 의상을 입혀서' — 옷 입은 몸에 다른 얼굴 끼우기)
    if o.type == "MESH" and (o.name.startswith("Icosphere") or (any(k in o.name.lower() for k in HEADP) if "--옷남김" in a else not o.name.endswith(".body"))): bpy.data.objects.remove(o)
o = next(o for o in bpy.data.objects if o.type == "MESH" and o.name.endswith(".body")); mw = o.matrix_world
bm = bmesh.new(); bm.from_mesh(o.data)
from mathutils import Vector
mi = mw.inverted(); co = mi @ Vector((0, 0, cz)); no = (mw.to_3x3().transposed() @ Vector((0, 0, 1))).normalized()
r = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no, clear_outer=True)
cut = [e for e in r["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
bnd = [e for e in bm.edges if e.is_boundary and abs((mw @ e.verts[0].co).z - cz) < 1e-4 and abs((mw @ e.verts[1].co).z - cz) < 1e-4]
# 목 늘리기 (사용자 2026-12-05 '0번의 목을 위로 좀 더 늘려 놓아야'): 자른 둘레를 --늘림 만큼 위로 여러 단 올리며 조금씩 좁게(맨 위 --좁힘)
EXT = float(a[a.index("--늘림") + 1]) if "--늘림" in a else 0.0
TOP = float(a[a.index("--좁힘") + 1]) if "--좁힘" in a else 0.95
if EXT > 0:
    shp = list(bm.verts.layers.shape.values())
    ring = list({v for e in bnd for v in e.verts})
    cen = sum((mw @ v.co for v in ring), Vector()) / len(ring)
    steps = max(1, int(round(EXT / 0.01)))
    for k in range(1, steps + 1):
        r_ = bmesh.ops.extrude_edge_only(bm, edges=bnd)
        newv = [g for g in r_["geom"] if isinstance(g, bmesh.types.BMVert)]
        bnd = [g for g in r_["geom"] if isinstance(g, bmesh.types.BMEdge) and all(v in newv for v in g.verts)]
        f = 1 - (1 - TOP) * k / steps
        for v in newv:
            src = next(e.other_vert(v) for e in v.link_edges if e.other_vert(v) not in newv)
            pw = mw @ src.co
            q = Vector((cen.x + (pw.x - cen.x) * f / (1 - (1 - TOP) * (k - 1) / steps), cen.y + (pw.y - cen.y) * f / (1 - (1 - TOP) * (k - 1) / steps), cz + EXT * k / steps))
            v.co = mi @ q
            for L in shp: v[L] = v.co + (src[L] - src.co)      # 모양 키도 같은 자리 기준으로(안 하면 키를 켜면 아래로 되돌아감)
    print("목 늘림", EXT, "단", steps, "맨 위 좁힘", TOP)
    cz = cz + EXT
fl = bmesh.ops.triangle_fill(bm, edges=bnd, use_beauty=True, use_dissolve=False)
gone = bnd
bm.to_mesh(o.data); bm.free()
print("지운 면", len(gone), "남은 점", len(o.data.vertices), "꼭대기", round(max((mw @ v.co).z for v in o.data.vertices), 3))
bpy.ops.export_scene.gltf(filepath=dst, export_format="GLB", export_morph=True, export_skins=True, export_animations=False)
