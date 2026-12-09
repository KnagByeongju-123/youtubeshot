"""MPFB_촬영용.py 로 뼈 이름을 바꾼 GLB(Hips·UpperArm.L …)를 MPFB 원래 이름(root·upperarm01.L …)으로 되돌려 .blend 로 저장
   (바이올린자세.py 처럼 MPFB 이름을 쓰는 도구에 넣으려고, 사용자 2026-12-09 '주인공은 3번으로')
   사용: .bpy_venv/bin/python -I 실사3D/MPFB_뼈이름_되돌리기.py -- <인물.glb> <결과.blend>"""
import bpy, sys, re
a = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[0])
FING = {"Thumb": "1", "Index": "2", "Middle": "3", "Ring": "4", "Little": "5"}
FIX = {"Hips": "root", "Spine": "spine03", "Chest": "spine01", "Neck": "neck01", "Head": "head", "Jaw": "jaw"}
SIDE = {"Shoulder": "shoulder01", "UpperArm": "upperarm01", "ForeArm": "lowerarm01", "Hand": "wrist",
        "UpperLeg": "upperleg01", "LowerLeg": "lowerleg01", "Foot": "foot", "Toes": "toe1-1"}
def old(n):
    if n in FIX: return FIX[n]
    m = re.match(r"(.+)\.([LR])$", n)
    if not m: return n
    part, sd = m.groups(); f = re.match(r"(Thumb|Index|Middle|Ring|Little)(\d)$", part)
    if f: return f"finger{FING[f.group(1)]}-{f.group(2)}.{sd}"
    return SIDE[part] + f".{sd}" if part in SIDE else n
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
ren = {b.name: old(b.name) for b in arm.data.bones if old(b.name) != b.name}
for b in arm.data.bones:
    if b.name in ren: b.name = ren[b.name]
for o in bpy.data.objects:
    if o.type == "MESH":
        for g in o.vertex_groups:
            if g.name in ren: g.name = ren[g.name]
for o in list(bpy.data.objects):
    if o.name == "Icosphere": bpy.data.objects.remove(o)
print("뼈 이름 되돌림", len(ren)); bpy.ops.wm.save_as_mainfile(filepath=a[1])
