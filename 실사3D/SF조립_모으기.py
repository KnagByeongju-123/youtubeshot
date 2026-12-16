# Quaternius 'Ultimate Modular Sci-Fi'(CC0) 91개 부품을 한 자산 파일로 모음 (사용자 2026-12-16 '로우폴리 SF 조립 부품으로 하는게 낫겠어')
# 원본: models/받은자료/SF조립_Quaternius/ (OpenGameArt 에서 받음, 깃에 안 올림 — 새 서버는 아래 주소에서 받아 풂)
#   curl -L -o pack.zip https://opengameart.org/sites/default/files/ultimate_modular_sci-fi_-_feb_2021.zip
# 결과: 실사3D/SF조립/SF조립_부품.blend (부품 이름 = 원래 파일 이름: Wall_1 · FloorTile_Basic · Props_Pod …, 원점 = 원래 맞춤 자리)
#       재질은 부품마다 따로였던 것(Main.012 …)을 이름별 하나로 합침 → 색을 한 번에 바꿀 수 있음: Main(흰 판)·Accent(금빛)·DarkAccent·DarkGrey·Black·Light(빛 띠)·Glass·Pipes
#       격자: 바닥·천장 타일 2m×2m, 벽 4m 폭 × 4.43m 높이(벽 가운데 y=0, SideA 쪽 = +y 로 문틀이 튀어나옴)
# 사용: .bpy_venv/bin/python -I 실사3D/SF조립_모으기.py
import bpy, glob, os, json
R = 'models/받은자료/SF조립_Quaternius/Ultimate Modular Sci-Fi - Feb 2021/Blends/'
OUT = '실사3D/SF조립/SF조립_부품.blend'
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
분류 = lambda n: ('벽' if 'Wall' in n or n == 'Pipes' else '바닥' if n.startswith('FloorTile') else '천장' if n.startswith('RoofTile') else
                 '기둥' if n.startswith('Column') else '문' if n.startswith('Door') else '소품' if n.startswith('Props') else
                 '장식' if n.startswith('Details') else '계단' if n == 'Staircase' else '기타')
목록 = []; 재질 = {}
for f in sorted(glob.glob(R + '**/*.blend', recursive=True)):
    name = os.path.basename(f)[:-6]
    with bpy.data.libraries.load(f) as (s, d): d.objects = list(s.objects)
    ms = [o for o in d.objects if o and o.type == 'MESH']
    for x in d.objects:
        if x and x.type != 'MESH': bpy.data.objects.remove(x)
    for o in ms: sc.collection.objects.link(o)
    bpy.ops.object.select_all(action='DESELECT')
    for o in ms: o.select_set(True)
    bpy.context.view_layer.objects.active = ms[0]
    if len(ms) > 1: bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active; o.name = name; o.data.name = name
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    for i, m in enumerate(o.data.materials):                       # 이름별 재질 하나로
        if not m: continue
        base = m.name.split('.')[0]
        if base not in 재질: m.name = base; 재질[base] = m
        o.data.materials[i] = 재질[base]
    o.asset_mark(); o.asset_data.tags.new(분류(name)); o.asset_data.tags.new('SF')
    dm = [round(v, 2) for v in o.dimensions]
    목록.append({'이름': name, '분류': 분류(name), '크기': dm})
bpy.ops.outliner.orphans_purge(do_recursive=True)
os.makedirs(os.path.dirname(OUT), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(OUT), compress=True)
json.dump({'원본': 'Quaternius Ultimate Modular Sci-Fi (Feb 2021), CC0 1.0 — 출처 표시 의무 없음, 수익 영상 가능', '재질': sorted(재질), '부품': 목록},
          open(OUT[:-6] + '_목록.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('부품', len(목록), '재질', sorted(재질), '저장', OUT)
