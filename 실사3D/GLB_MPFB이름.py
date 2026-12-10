"""GLB 인물(뼈 이름이 UpperArm·Hand·Index1 처럼 바뀐 것, 예: 여자모델2번) → MPFB 뼈 이름(upperarm01·wrist·finger2-1)의 .blend
   (사용자 2026-12-10 '드럼자세 샷 모델2번' — 드럼자세·오르간자세·첼로자세·바이올린자세처럼 .blend + MPFB 이름을 쓰는 도구를 다른 모델에도 쓰려고)
   뼈 구조·축은 MPFB 와 같고(2번 = 0번 몸 + 4번 얼굴, 손가락 축을 7번과 비교해 같음) 이름만 다름. 뼈 이름을 바꾸면 메시의 무게 그룹 이름도 함께 바뀜
   사용: .bpy_venv/bin/python -I 실사3D/GLB_MPFB이름.py -- models/glb/여자아나운서2.glb models/glb/여자아나운서2.blend"""
import bpy, sys
a = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=a[0])
MAP = {"Hips": "root", "UpperLeg": "upperleg01", "LowerLeg": "lowerleg01", "Foot": "foot", "Toes": "toe1-1",
       "Spine": "spine03", "Chest": "spine01", "Shoulder": "shoulder01", "UpperArm": "upperarm01", "ForeArm": "lowerarm01", "Hand": "wrist",
       "Thumb1": "finger1-1", "Thumb2": "finger1-2", "Thumb3": "finger1-3", "Index1": "finger2-1", "Index2": "finger2-2", "Index3": "finger2-3",
       "Middle1": "finger3-1", "Middle2": "finger3-2", "Middle3": "finger3-3", "Ring1": "finger4-1", "Ring2": "finger4-2", "Ring3": "finger4-3",
       "Little1": "finger5-1", "Little2": "finger5-2", "Little3": "finger5-3", "Neck": "neck01", "Head": "head", "Jaw": "jaw"}
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE"); n = 0
for b in list(arm.data.bones):
    base, sd = (b.name[:-2], b.name[-2:]) if b.name[-2:] in (".L", ".R") else (b.name, "")
    if base in MAP: b.name = MAP[base] + sd; n += 1
miss = [k for k in ("upperarm01.L", "lowerarm02.R", "wrist.L", "finger5-3.R", "foot.L", "upperleg01.R", "spine05", "neck01", "head") if k not in arm.data.bones]
vg = sum(1 for o in bpy.data.objects if o.type == "MESH" for g in o.vertex_groups if g.name in ("wrist.L", "finger2-1.L"))
print(f"뼈 이름 {n}개 바꿈, 빠진 것 {miss}, 무게 그룹 확인 {vg}")
bpy.ops.wm.save_as_mainfile(filepath=bpy.path.abspath("//") + a[1] if not a[1].startswith("/") else a[1])
print("저장:", a[1])
