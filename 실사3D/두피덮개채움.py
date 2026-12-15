"""가닥 머리 밑 두피 덮개 빈 곳 메우기 (사용자 2026-12-15 '파인부분수정' — 1번 elvs_50s_updo·14번 단발에서 정수리·관자놀이 살색이 보였음)
   판머리_가닥.py 의 '머리밑_보충'은 가닥이 1.2cm 안에 지나가는 살만 덮음 → 머리를 틀어 올리거나 부풀린 머리는 가닥이 두피에서 떠서 정수리에 구멍
   여기선 머리 꼭대기에서 --꼭대기(기본 5.5cm) 안의 살 전부 + 귀 높이 위 옆·뒤(앞을 안 보는 면) 살을 짙은 뿌리 색 판으로 덮음 (이마·얼굴 쪽은 그대로)
   사용: .bpy_venv/bin/python -I 실사3D/두피덮개채움.py -- <인물.blend> <결과.blend> [--꼭대기 0.055] [--관자놀이 0.025 (옆쪽은 이만큼 더 깊게)] [--귀위 0.03]"""
import bpy, sys, mathutils
a = sys.argv[sys.argv.index("--") + 1:]; src, dst = a[:2]
def opt(k, d): return float(a[a.index(k) + 1]) if k in a else d
bpy.ops.wm.open_mainfile(filepath=src); sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()
if "머리밑_채움" in bpy.data.objects: bpy.data.objects.remove(bpy.data.objects["머리밑_채움"])   # 다시 돌리면 새로 (겹치지 않게)
cover = bpy.data.objects.get("머리밑_보충") or bpy.data.objects.get("머리밑")
if cover is None or "LongHair" not in bpy.data.objects: print("가닥 머리·머리밑 덮개가 없어 건너뜀"); sys.exit(0)
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
body = max((o for o in bpy.data.objects if o.type == "MESH" and o.parent == arm and "머리밑" not in o.name), key=lambda o: len(o.data.vertices))
hb = next(b for b in ("head", "Head") if b in arm.pose.bones); hz = (arm.matrix_world @ arm.pose.bones[hb].head).z
bev = body.evaluated_get(dg); bme = bev.to_mesh(); bw = body.matrix_world; R = bw.to_3x3()
V = [bw @ v.co for v in bme.vertices]; N = [(R @ v.normal).normalized() for v in bme.vertices]
headV = [v for v in V if v.z > hz]; ztop = max(v.z for v in headV)
xs = sorted(v.x for v in headV); xc = xs[len(xs) // 2]
TOP, EAR, SIDE = opt("--꼭대기", 0.055), opt("--귀위", 0.03), opt("--관자놀이", 0.025)
earz = hz + 0.06 - EAR                                                     # 판머리_가닥 의 귀 높이(머리뼈 + 6cm) 에서 3cm 아래
faces = []
for p in bme.polygons:
    c = bw @ p.center; n = (R @ p.normal).normalized()
    if c.z < earz: continue
    deep = TOP + SIDE * min(1.0, max(0.0, (abs(c.x - xc) - 0.025) / 0.03))    # 이마 가운데는 얕게, 관자놀이 쪽(가운데서 2.5~5.5cm)은 더 깊게 — 1번 관자놀이 위 틈
    if c.z > ztop - deep or (n.y > 0.05 and c.z > earz + 0.01): faces.append(p.vertices[:])   # 꼭대기 / 옆·뒤(앞을 안 봄 — 귀 앞 관자놀이 살은 빼기)
used = sorted({i for f in faces for i in f}); ix = {v: k for k, v in enumerate(used)}
me = bpy.data.meshes.new("머리밑_채움"); me.from_pydata([tuple(V[i] + N[i] * 0.0004) for i in used], [], [tuple(ix[i] for i in f) for f in faces]); me.update()
for pg in me.polygons: pg.use_smooth = True
ea = me.attributes.new("가장자리", "FLOAT", "POINT"); ea.data.foreach_set("value", [1.0] * len(used))   # 덮개 재질이 이 값으로 투명도를 정함(없으면 0 = 안 보임)
me.materials.append(cover.active_material); ob = bpy.data.objects.new("머리밑_채움", me); sc.collection.objects.link(ob)
for c_ in cover.users_collection:
    if ob.name not in c_.objects: c_.objects.link(ob)
ob.parent = arm; ob.parent_type = "BONE"; ob.parent_bone = hb; bpy.context.view_layer.update(); ob.matrix_world = mathutils.Matrix.Identity(4)
bev.to_mesh_clear(); print("두피 덮개 채움: 면", len(faces), "(꼭대기", TOP, "m · 귀 높이", round(earz, 3), ")")
bpy.ops.wm.save_as_mainfile(filepath=dst, compress=True); print("저장", dst)
