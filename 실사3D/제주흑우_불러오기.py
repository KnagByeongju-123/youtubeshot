# 국가유산청 제주 흑우 3D 모델(걷기 동작) 불러오기 + 꼬리 고침 (사용자 2026-12-14 공공데이터포털, 이용허락범위 제한 없음)
# 원본 FBX: models/받은자료/제주흑우/JejuCow_Walk.fbx (뼈 53개, 걷기 250장면 24fps)
# 고친 것: 마야에서 넘어오며 꼬리 둘째 뼈(tail_02)에 붙은 '4배 늘리기'(크기 키) → 모든 뼈의 크기 키를 1 로 → 꼬리가 땅까지 늘어나지 않음
# 사용(다른 코드에서): exec(open('실사3D/제주흑우_불러오기.py').read()); 소 = 흑우_불러오기(크기=0.8)
# 저장만: .bpy_venv/bin/python -I 실사3D/제주흑우_불러오기.py -- <결과.blend>
import bpy, sys
FBX = 'models/받은자료/제주흑우/JejuCow_Walk.fbx'
def 흑우_불러오기(크기=1.0):
    bpy.ops.import_scene.fbx(filepath=FBX)
    arm = bpy.data.objects['JOINT']; act = arm.animation_data.action
    fcs = list(act.fcurves) if hasattr(act, 'fcurves') else [fc for l in act.layers for s in l.strips for cb in s.channelbags for fc in cb.fcurves]
    for fc in fcs:
        if fc.data_path.endswith('.scale'):
            for k in fc.keyframe_points: k.co.y = k.handle_left.y = k.handle_right.y = 1.0
    arm.scale = tuple(x * 크기 for x in arm.scale)   # 원래 키(뿔 끝까지) 약 1.8m
    return arm
if __name__ == '__main__' and '--' in sys.argv:
    bpy.ops.wm.read_factory_settings(use_empty=True); 흑우_불러오기()
    bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=sys.argv[sys.argv.index('--') + 1], compress=True)
