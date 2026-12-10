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
    return arm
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
