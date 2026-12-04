"""MPFB(MakeHuman) 인물 .blend → 촬영 도구(기타샷.py 등)용 GLB (사용자 2026-12-04 '기타연주는 기존 여자모델4 참조')
   MPFB 기본 뼈대 이름을 우리 도구 이름으로 바꿈 (rocketbox_변환.py 와 같은 이름):
     root→Hips, spine03→Spine, spine01→Chest, neck01→Neck, head→Head, jaw→Jaw, shoulder01→Shoulder(쇄골 clavicle 로 하면 기타샷의 어깨 들기가 목 옆 티셔츠 깃을 끌어올렸음), upperarm01→UpperArm,
     lowerarm01→ForeArm, wrist→Hand, finger1-1~3→Thumb1~3, finger2→Index, 3→Middle, 4→Ring, 5→Little,
     upperleg01→UpperLeg, lowerleg01→LowerLeg, foot→Foot, toe1-1→Toes  (나머지 뼈 — 비틀림 뼈 upperarm02 등 — 는 그대로 따라감)
   자세는 처음 모양(A 자세)으로 되돌려 내보냄
   사용: .bpy_venv/bin/python -I 실사3D/MPFB_촬영용.py <인물.blend> <결과.glb>"""
import bpy, sys, re
a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
src, dst = a[0], a[1]
bpy.ops.wm.open_mainfile(filepath=src)
for o in list(bpy.data.objects):
    if o.type in ("CAMERA", "LIGHT"): bpy.data.objects.remove(o)
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
for pb in arm.pose.bones: pb.matrix_basis.identity()
FING = {"1": "Thumb", "2": "Index", "3": "Middle", "4": "Ring", "5": "Little"}
FIX = {"root": "Hips", "spine03": "Spine", "spine01": "Chest", "neck01": "Neck", "head": "Head", "jaw": "Jaw"}
SIDE = {"shoulder01": "Shoulder", "upperarm01": "UpperArm", "lowerarm01": "ForeArm", "wrist": "Hand",
        "upperleg01": "UpperLeg", "lowerleg01": "LowerLeg", "foot": "Foot", "toe1-1": "Toes"}
def newname(n):
    if n in FIX: return FIX[n]
    m = re.match(r"(.+)\.([LR])$", n)
    if not m: return n
    part, sd = m.groups()
    f = re.match(r"finger(\d)-(\d)$", part)
    if f: return f"{FING[f.group(1)]}{f.group(2)}.{sd}"
    return SIDE[part] + f".{sd}" if part in SIDE else n
ren = {b.name: newname(b.name) for b in arm.data.bones if newname(b.name) != b.name}
for b in arm.data.bones:
    if b.name in ren: b.name = ren[b.name]          # 블렌더가 정점 그룹 이름도 같이 바꿈
for o in bpy.data.objects:
    if o.type == "MESH":
        for g in o.vertex_groups:
            if g.name in ren: g.name = ren[g.name]
print("뼈 이름 바꿈", len(ren))
bpy.context.view_layer.update()
bpy.ops.export_scene.gltf(filepath=dst, export_format="GLB", export_skins=True, export_morph=True, export_animations=False,
                          export_image_format="JPEG", export_jpeg_quality=90, export_morph_normal=False, export_morph_tangent=False, export_apply=True)
print("저장:", dst)
