# -*- coding: utf-8 -*-
"""산 미겔(San Miguel 2.0, 멕시코 옛 저택 안뜰) 3D 무대를 받아 블렌더 파일로 만듦 (사용자 2026-12-05 '산 미겔 배경으로 연주샷')
쓰는 법: .bpy_venv/bin/python -I 실사3D/산미겔_준비.py   → models/sanmiguel/SanMiguel.blend (받기 520MB + 변환 몇 분, models/ 는 깃에 안 올림)
출처(설명란 필수): "무대: San Miguel (Guillermo M. Leal Llaguno, McGuire Computer Graphics Archive, CC BY 3.0)"
조건: 자료실 목록은 CC BY 3.0, 압축 파일 안 license.txt 는 '연구·교육용 무료(출처 표시)' — 서로 달라 수익 영상에 쓰기 전 사용자 확인."""
import bpy, os, subprocess, zipfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); D = os.path.join(ROOT, "models", "sanmiguel"); SRC = os.path.join(D, "src")
OBJ = os.path.join(SRC, "san-miguel-low-poly.obj"); OUT = os.path.join(D, "SanMiguel.blend")
os.makedirs(D, exist_ok=True)
if not os.path.exists(OBJ):
    z = os.path.join(D, "San_Miguel.zip")
    if not os.path.exists(z): subprocess.run(["curl", "-sL", "--retry", "4", "-o", z, "https://casual-effects.com/g3d/data10/research/model/San_Miguel/San_Miguel.zip"], check=True)
    zipfile.ZipFile(z).extractall(SRC)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.obj_import(filepath=OBJ, forward_axis="NEGATIVE_Z", up_axis="Y")
ob = [o for o in bpy.data.objects if o.type == "MESH"]; print("물체", len(ob), "면", sum(len(o.data.polygons) for o in ob), flush=True)
for m in bpy.data.materials:                                             # 잎·꽃·천 그림의 뚫린 곳(알파) 잇기, 너무 번들거리는 면은 거칠게
    nt = m.node_tree
    if not nt: continue
    bs = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if not bs: continue
    for n in nt.nodes:
        if n.type == "TEX_IMAGE" and n.image and any(l.to_socket.name == "Base Color" for l in n.outputs["Color"].links):
            if not bs.inputs["Alpha"].is_linked and n.image.depth == 32: nt.links.new(n.outputs["Alpha"], bs.inputs["Alpha"])
    if not bs.inputs["Roughness"].is_linked: bs.inputs["Roughness"].default_value = max(0.45, bs.inputs["Roughness"].default_value)
bpy.ops.file.pack_all() if False else None
bpy.ops.wm.save_as_mainfile(filepath=OUT); print("저장:", OUT)
import mathutils
lo = [1e9] * 3; hi = [-1e9] * 3
for o in ob:
    for b in o.bound_box:
        p = o.matrix_world @ mathutils.Vector(b)
        for i in range(3): lo[i] = min(lo[i], p[i]); hi[i] = max(hi[i], p[i])
print("크기", [round(x, 2) for x in lo], [round(x, 2) for x in hi])
