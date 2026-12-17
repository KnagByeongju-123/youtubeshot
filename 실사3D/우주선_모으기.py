# -*- coding: utf-8 -*-
"""'꿈의 도서관'에 떠다니던 우주선 4종을 블렌더 파일 하나로 모음 (사용자 2026-12-17 '도서관에 떠다니는 우주선도 블랜더로 저장해두면 좋겠어')
자료(BlenderKit, 꿈의도서관.py 와 같은 것): 케즈렉 G1(CC0, AnonmalyFound) · 제트(Spaceship Jet, Dennis Hafemann) ·
  로켓(Spaceship Passenger Rocket, Dennis Hafemann) · 비행접시(UFO - Flying Saucer UAP, Dennis Scheucher) — 로열티 프리(영상 수익 가능, 자료 파일 자체를 남에게 나눠 주면 안 됨)
받기(처음 한 번, 각 1분 안쪽): python3 실사3D/블렌더킷_받기.py 받기 <id> --이름 <폴더>
  dfe12646-d42c-45c3-8f2d-6c3b3108816c 우주선_케즈렉 · 1716005e-58de-4aa8-a9d1-a4f5d596825f 우주선_제트 ·
  d48a5498-fcc9-4bf6-9c3d-b4b0d0718651 우주선_로켓 · 8a6a5b1d-a90a-4f37-9763-ff416c04dec5 우주선_비행접시
모으기: .bpy_venv/bin/python -I 실사3D/우주선_모으기.py -- <결과.blend> [--확인 <확인.png>] [--함선]
함선(--함선, 원래 크기 약 140~210m, 모두 로열티 프리): 중순양함(Heavy Space Cruise Ship, Alexander Novgorodtsev) 634b6db9-e97e-4390-8212-90f244c78191 함선_중순양함 ·
  중순양함2(Heavy Space Cruise Ship 2, 같은 작가) 20eb8a2b-d6ba-4555-9a2a-1d8e2eacec28 함선_중순양함2 · 과학선(JRV042 Science Spaceship, OuterSpaceSimon) 6bbcfb41-4ace-49e0-880d-d4876bbad6ce 함선_과학선
  → 우주선마다 컬렉션 하나(이름 = 우주선_…), 길이 = 도서관에서 쓴 크기(2~2.6m), 머리는 -Y 쪽, 바닥 가운데가 기준점, 4대를 X 로 나란히"""
import bpy, sys, os, math
from mathutils import Vector
A = sys.argv[sys.argv.index('--') + 1:]
OUT = os.path.abspath(A[0]); CHK = A[A.index('--확인') + 1] if '--확인' in A else None
SHIPS = (('우주선_케즈렉', 2.6), ('우주선_제트', 2.4), ('우주선_로켓', 2.0), ('우주선_비행접시', 2.2))
if '--함선' in A:   # 함선급 큰 우주선(사용자 2026-12-17 '함선정도 되는게 있으면') — 원래 크기 그대로(None), 영화 우주선을 본뜬 자료는 뺌(Munificent Class 등)
    SHIPS = (('함선_중순양함', None), ('함선_중순양함2', None), ('함선_과학선', None))
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
x = 0.0
for name, L in SHIPS:
    f = f'models/blenderkit/{name}/{name}.blend'
    if not os.path.exists(f): sys.exit(f'{f} 없음 — 위 받기 명령을 먼저')
    with bpy.data.libraries.load(f, link=False) as (s, d): d.objects = list(s.objects)
    col = bpy.data.collections.new(name); sc.collection.children.link(col)
    objs = [o for o in d.objects if o]
    for o in objs: col.objects.link(o)
    root = bpy.data.objects.new(name + '_기준', None); col.objects.link(root)
    for o in objs:
        if o.parent is None: o.parent = root
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in objs if o.type in ('MESH', 'CURVE') for c in o.bound_box]
    mn = Vector([min(p[i] for p in pts) for i in range(3)]); mx = Vector([max(p[i] for p in pts) for i in range(3)])
    k = L / max(mx - mn) if L else 1.0; L = L or max(mx - mn)
    for o in objs:
        if o.parent is root: o.location = (o.location - Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, mn.z)))
    root.scale = (k, k, k); root.location = (x + L / 2, 0, 0); x += L + max(0.8, L * 0.15)
    print(name, '원래 크기', tuple(round(v, 2) for v in mx - mn), '→ 길이', L, 'm')
os.makedirs(os.path.dirname(OUT), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=OUT); print('저장', OUT)
if CHK:   # 확인 그림(저장본에는 조명·카메라를 넣지 않음)
    eng = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items]
    sc.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in eng else 'BLENDER_EEVEE'
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.5, 0.52, 0.56, 1)
    bpy.ops.object.light_add(type='SUN', rotation=(math.radians(45), 0, math.radians(30))); bpy.context.object.data.energy = 3
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 35; cam.data.clip_end = max(1000, x * 5)
    c = Vector((x / 2, 0, x * 0.06)); cam.location = c + Vector((0, -1.07, 0.34)) * x; cam.rotation_euler = (c - cam.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.resolution_x, sc.render.resolution_y = 1280, 540; sc.render.filepath = os.path.abspath(CHK)
    bpy.ops.render.render(write_still=True); print('확인', CHK)
