"""MPFB 인물의 눈알(high-poly) 재질을 촉촉하게: 매끈한 겉막(코트)으로 수정체·각막에 빛이 맺힘(캐치라이트)
   (사용자 2026-12-10 '눈알만 사람처럼 깜빡이고 수정체반사만 되면 비슷할듯' — 원래 거칠기 0.7 이라 반사가 없어 인형 눈 같았음)
   사용: .bpy_venv/bin/python -I 실사3D/눈반사.py <인물.blend> <결과.blend> [--거칠기 0.25] [--겉막거칠기 0.02]
   (깜빡임은 MPFB_촬영용.py --표정키 의 Blink 키 — 기타샷 등 촬영 도구가 자동으로 깜빡임)"""
import bpy, sys
a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
def opt(k, d): return float(a[a.index(k) + 1]) if k in a else d
bpy.ops.wm.open_mainfile(filepath=a[0]); n = 0
for o in [o for o in bpy.data.objects if o.type == "MESH" and "high-poly" in o.name]:
    for m in o.data.materials:
        for bs in [x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED"]:
            bs.inputs["Roughness"].default_value = opt("--거칠기", 0.25)              # 흰자·홍채 자체는 조금 부드럽게
            bs.inputs["Coat Weight"].default_value = 1.0; bs.inputs["Coat Roughness"].default_value = opt("--겉막거칠기", 0.02)
            bs.inputs["Coat IOR"].default_value = 1.376                               # 각막 굴절률
            bs.inputs["Specular IOR Level"].default_value = 0.6; n += 1
print("눈 반사 재질", n)
bpy.ops.wm.save_as_mainfile(filepath=a[1]); print("저장", a[1])
