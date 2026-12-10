"""인물 파일 열기 — 모든 모델이 악기 연주 도구(오르간·드럼·첼로·바이올린 자세)를 쓰게 (사용자 2026-12-10 '모든 모델에 악기연주 가능 적용토록')
   · .blend 면 그대로 열고, .glb 면 새 장면에 불러와 뼈 이름을 MPFB 이름으로 바꿈
     (GLB 로 내보낸 모델은 뼈 이름이 UpperArm·Hand·Index1 처럼 바뀌어 있을 뿐 구조·축은 MPFB 와 같음 — 2번 손가락 축을 7번과 비교해 같음)
   · 뼈 이름을 바꾸면 메시의 무게 그룹 이름도 함께 바뀜
   도구 안에서: 열기(path) (악기 도구들이 이 함수로 인물을 엶)
   따로 .blend 로 저장: .bpy_venv/bin/python -I 실사3D/GLB_MPFB이름.py -- models/glb/여자아나운서2_드레스.glb $PWD/models/glb/여자아나운서2_드레스.blend
   모든 모델 검사: .bpy_venv/bin/python -I 실사3D/GLB_MPFB이름.py -- --검사"""
import bpy, os, sys
MAP = {"Hips": "root", "UpperLeg": "upperleg01", "LowerLeg": "lowerleg01", "Foot": "foot", "Toes": "toe1-1",
       "Spine": "spine03", "Chest": "spine01", "Shoulder": "shoulder01", "UpperArm": "upperarm01", "ForeArm": "lowerarm01", "Hand": "wrist",
       "Thumb1": "finger1-1", "Thumb2": "finger1-2", "Thumb3": "finger1-3", "Index1": "finger2-1", "Index2": "finger2-2", "Index3": "finger2-3",
       "Middle1": "finger3-1", "Middle2": "finger3-2", "Middle3": "finger3-3", "Ring1": "finger4-1", "Ring2": "finger4-2", "Ring3": "finger4-3",
       "Little1": "finger5-1", "Little2": "finger5-2", "Little3": "finger5-3", "Neck": "neck01", "Head": "head", "Jaw": "jaw"}
NEED = ["upperarm01.L", "upperarm02.L", "lowerarm01.L", "lowerarm02.R", "wrist.L", "finger1-3.R", "finger5-3.L", "foot.L", "upperleg01.R",
        "lowerleg02.L", "spine02", "spine05", "neck01", "head"]
def rename(arm):
    n = 0
    for b in list(arm.data.bones):
        base, sd = (b.name[:-2], b.name[-2:]) if b.name[-2:] in (".L", ".R") else (b.name, "")
        if base in MAP and MAP[base] + sd not in arm.data.bones: b.name = MAP[base] + sd; n += 1
    return n
def 열기(path):
    """.blend 는 열고 .glb 는 불러와 MPFB 이름으로. 빠진 뼈가 있으면 멈춤"""
    path = os.path.abspath(path)
    if path.lower().endswith(".blend"): bpy.ops.wm.open_mainfile(filepath=path)
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=path)
        arm = next(o for o in bpy.data.objects if o.type == "ARMATURE"); n = rename(arm)
        print(f"GLB 를 열어 뼈 이름 {n}개를 MPFB 이름으로 바꿈: {os.path.basename(path)}")
    arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    miss = [k for k in NEED if k not in arm.data.bones]
    if miss: raise SystemExit(f"악기 도구에 필요한 뼈가 없음: {miss} — 이 모델은 MPFB 뼈대가 아님")
    if "--옷속살숨김끔" not in sys.argv: 옷속살숨김()
    return arm
CLOTH = ("dress", "suit", "skirt", "shirt", "blouse", "top", "pants", "jean", "coat", "jacket", "camisole", "halter", "sweater", "vest", "gown", "robe", "hanbok")
SKIN = (".body", "face_and_body", "mesh_0", "살테이프")
def 옷속살숨김(reach=0.04):
    """옷이 덮은 살을 숨김(사용자 2026-12-10 '여기 부분 옷이 파고듦' — 3번 드레스 목 뒤 홀터 끈·겨드랑이 아래 옆구리에 살이 옷을 뚫고 나옴).
       열자마자(선 자세) 살 점마다 바깥(점 방향)으로 --살숨김거리 안에 옷이 있으면 '덮인 살' → 가장자리 한 줄은 남기고(틈 막기) MASK 로 숨김.
       숨긴 살은 자세를 바꿔도 옷을 뚫고 나올 수 없음. 끄기: --옷속살숨김끔"""
    from mathutils.bvhtree import BVHTree
    dg = bpy.context.evaluated_depsgraph_get()
    cl = [o for o in bpy.data.objects if o.type == "MESH" and any(k in o.name.lower() for k in CLOTH) and "boot" not in o.name.lower() and "shoe" not in o.name.lower()]
    if not cl: return
    PUFF = float(sys.argv[sys.argv.index("--옷띄움") + 1]) if "--옷띄움" in sys.argv else 0.004
    for o in cl:                                                       # 옷을 살에서 4mm 띄움(뼈대 다음에): 옷 가장자리에서 살과 옷이 같은 자리라 얼룩지며 뚫고 나왔음
        if PUFF > 0 and "옷띄움" not in o.modifiers:
            d = o.modifiers.new("옷띄움", "DISPLACE"); d.direction = "NORMAL"; d.strength = PUFF; d.mid_level = 0.0
    trees = []
    for o in cl:
        me = o.evaluated_get(dg).to_mesh(); M = o.matrix_world
        trees.append(BVHTree.FromPolygons([M @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons])); o.evaluated_get(dg).to_mesh_clear()
    if "--살숨김거리" in sys.argv: reach = float(sys.argv[sys.argv.index("--살숨김거리") + 1])
    for o in bpy.data.objects:
        if o.type != "MESH" or not any(k in o.name.lower() for k in SKIN) or o in cl: continue
        ev = o.evaluated_get(dg); me = ev.to_mesh(); M = o.matrix_world; N3 = M.to_3x3().inverted().transposed()
        if len(me.vertices) != len(o.data.vertices): ev.to_mesh_clear(); continue
        hit = set()
        for v in me.vertices:
            p = M @ v.co; n = (N3 @ v.normal).normalized()
            for t in trees:
                h = t.ray_cast(p + n * 0.0005, n, reach)
                if h[0] is not None: hit.add(v.index); break
        ev.to_mesh_clear()
        if not hit: continue
        nb = {i: set() for i in hit}                                       # 가장자리 한 줄 남김: 이웃 중 하나라도 안 덮인 점은 빼기
        for e in o.data.edges:
            a_, b_ = e.vertices
            if a_ in nb: nb[a_].add(b_)
            if b_ in nb: nb[b_].add(a_)
        keep = [i for i in hit if nb[i] <= hit]
        vg = o.vertex_groups.get("옷속살") or o.vertex_groups.new(name="옷속살"); vg.add(keep, 1.0, "REPLACE")
        mk = o.modifiers.get("옷속살숨김") or o.modifiers.new("옷속살숨김", "MASK"); mk.vertex_group = vg.name; mk.invert_vertex_group = True
        while o.modifiers.find(mk.name) > 0: o.modifiers.move(o.modifiers.find(mk.name), o.modifiers.find(mk.name) - 1)   # 뼈대(armature)보다 먼저: 점 번호 기준으로 숨김
        print(f"옷 속 살 숨김: {o.name} {len(keep)}점 / {len(o.data.vertices)}")
if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]
    if a and a[0] == "--검사":
        import glob
        here = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "models", "glb")
        for f in sorted(glob.glob(os.path.join(here, "*.glb"))):
            try: 열기(f); print("  됨  ", os.path.basename(f))
            except BaseException as e: print("  안 됨", os.path.basename(f), str(e)[:120])
    else:
        열기(a[0]); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a[1])); print("저장:", a[1])
