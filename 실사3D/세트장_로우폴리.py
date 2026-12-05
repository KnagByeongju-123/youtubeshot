"""3D 세트장(.blend)을 가볍게 줄여 GLB 한 파일(그림 포함)로 내보냄 — 내려받아 다른 프로그램(PC 블렌더·게임 엔진·드론 시뮬레이터 등)에서 열기용
   (사용자 2026-12-05 '로우폴리로 변환시켜 다운로드 가능할까?' · '비스트로가 나을듯')
   사용: .bpy_venv/bin/python -I 실사3D/세트장_로우폴리.py <세트장.blend> <결과.glb> [--비율 0.25] [--그림 1024]
   · 물체마다 Decimate(모양 줄이기)로 삼각형을 --비율 만큼만 남김(2천 개 미만 작은 물체는 그대로), 그림은 --그림 px JPEG
   · 비스트로: models/bistro/Bistro_외부.blend (CC BY 4.0, 출처 "Amazon Lumberyard Bistro (Amazon Lumberyard, NVIDIA ORCA, CC BY 4.0)")"""
import bpy, sys
a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
def opt(k, d): return a[a.index(k) + 1] if k in a else d
SRC, OUT = a[0], a[1]; R = float(opt("--비율", "0.25")); TEX = int(opt("--그림", "1024"))
bpy.ops.wm.open_mainfile(filepath=SRC)
tri = lambda: sum(len(p.vertices) - 2 for o in bpy.data.objects if o.type == "MESH" for p in o.data.polygons)
before = tri(); seen = set()
for o in bpy.data.objects:
    if o.type != "MESH" or o.data.name in seen: continue
    seen.add(o.data.name); n = sum(len(p.vertices) - 2 for p in o.data.polygons)
    if n < 2000: continue
    if o.data.users > 1: o.data = o.data.copy()
    md = o.modifiers.new("줄이기", "DECIMATE"); md.ratio = max(R, 2000 / n); md.use_collapse_triangulate = True
    with bpy.context.temp_override(object=o, active_object=o): bpy.ops.object.modifier_apply(modifier=md.name)
for im in bpy.data.images:
    if im.size[0] > TEX: im.scale(TEX, max(1, int(im.size[1] * TEX / im.size[0])))
for o in list(bpy.data.objects):
    if o.type in ("CAMERA", "LIGHT"): bpy.data.objects.remove(o)
print(f"삼각형 {before:,} → {tri():,}")
bpy.ops.export_scene.gltf(filepath=OUT, export_format="GLB", export_image_format="JPEG", export_jpeg_quality=85, export_apply=True)
