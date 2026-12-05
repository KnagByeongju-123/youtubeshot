"""스폰자(Intel Sponza 2022, Frank Meinl·Anton Kaplanyan, CC BY 4.0 — 'For personal use and educational use. Limited commercial use for marketing and print purposes.')
   크로아티아 두브로브니크 스폰자 궁전 안뜰(2층 아치 회랑) 진짜 3D 세트장 (사용자 2026-12-05 '스폰자로 샘플샷 찍어줘')
   · 받기(한 번, 4GB → 필요한 것만 풀어 3.2GB): mkdir -p models/받은자료/스폰자 && cd models/받은자료/스폰자 &&
       curl -sL -o main_sponza.zip https://cdrdv2.intel.com/v1/dl/getContent/830833 &&
       unzip -q main_sponza.zip "main_sponza/credits_license.txt" "main_sponza/NewSponza_Main_glTF_003.*" "main_sponza/textures/*" && rm main_sponza.zip
   · 준비(한 번): .bpy_venv/bin/python -I 실사3D/스폰자무대.py 준비   → models/받은자료/스폰자/스폰자.blend
   · 설명란 출처: "배경: Intel Sponza 2022 (Frank Meinl, Anton Kaplanyan, CC BY 4.0)" """
import bpy, sys, os
ROOT = "/home/user/youtubeshot"; D = os.path.join(ROOT, "models/받은자료/스폰자"); BLEND = os.path.join(D, "스폰자.blend")
def 준비():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=os.path.join(D, "main_sponza/NewSponza_Main_glTF_003.gltf"))
    for o in list(bpy.data.objects):
        if o.type in ("CAMERA", "LIGHT"): bpy.data.objects.remove(o)
    bpy.ops.file.make_paths_relative(); bpy.ops.wm.save_as_mainfile(filepath=BLEND, compress=False)
def 불러오기(sc):
    """지금 장면에 스폰자 물체를 모두 붙임(append)"""
    with bpy.data.libraries.load(BLEND, link=False) as (src, dst): dst.objects = list(src.objects)
    col = bpy.data.collections.new("스폰자"); sc.collection.children.link(col)
    for o in dst.objects:
        if o is not None and o.users_collection == (): col.objects.link(o)
    return col
if __name__ == "__main__" and "준비" in sys.argv:
    준비()
    import mathutils
    lo = mathutils.Vector((1e9,) * 3); hi = -lo
    for o in bpy.data.objects:
        if o.type == "MESH":
            for c in o.bound_box:
                w = o.matrix_world @ mathutils.Vector(c); lo = mathutils.Vector(map(min, lo, w)); hi = mathutils.Vector(map(max, hi, w))
    print("물체", len(bpy.data.objects), "크기", lo, hi, "그림", len(bpy.data.images))
def 로우폴리(out, ratio=0.1, tex=1024):
    """가볍게 줄인 스폰자(GLB 한 파일, 그림 포함) — 사용자 2026-12-05 '로우폴리로 변환시켜 다운로드 가능할까?'
       삼각형 374만 → 약 10%(물체마다 Decimate·모양 줄이기, 2천 개 미만 물체는 그대로), 그림은 1024px JPEG 로"""
    import bmesh
    bpy.ops.wm.open_mainfile(filepath=BLEND)
    for o in bpy.data.objects:
        if o.type != "MESH": continue
        n = sum(len(p.vertices) - 2 for p in o.data.polygons)
        if n < 2000: continue
        md = o.modifiers.new("줄이기", "DECIMATE"); md.ratio = max(ratio, 2000 / n); md.use_collapse_triangulate = True
        bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier=md.name)
    for im in bpy.data.images:
        if im.size[0] > tex: im.scale(tex, max(1, int(im.size[1] * tex / im.size[0])))
    tot = sum(len(p.vertices) - 2 for o in bpy.data.objects if o.type == "MESH" for p in o.data.polygons); print("줄인 삼각형", tot)
    bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", export_image_format="JPEG", export_jpeg_quality=85, export_apply=True)
if __name__ == "__main__" and "로우폴리" in sys.argv:
    로우폴리(sys.argv[sys.argv.index("로우폴리") + 1], float(sys.argv[sys.argv.index("로우폴리") + 2]) if len(sys.argv) > sys.argv.index("로우폴리") + 2 else 0.1)
