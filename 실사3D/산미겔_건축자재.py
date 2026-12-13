# 산미겔 장면에서 건축 부품·가구를 하나씩 떼어 '건축자재' 블렌더 파일(에셋 라이브러리)로 저장
# (사용자 2026-12-13 '산미겔 부품 정리 시작해줘' · '다 정리되면 저장해둬. 건축자재로')
# 비상업용(산미겔 라이선스) — 설명란 출처 필수.
# 사용: BLENDER_USER_RESOURCES=$PWD/models/blender_user .bpy_venv/bin/python -I 실사3D/산미겔_건축자재.py <부품종류.json> [--사진 폴더]
import bpy, bmesh, json, sys, re, os, collections
from mathutils import Vector, Matrix
A = sys.argv
SRC = '실사3D/산미겔/산미겔_가벼움.blend'
OUT = '실사3D/산미겔/산미겔_건축자재.blend'
TYPES = json.load(open(A[1]))
PICS = A[A.index('--사진') + 1] if '--사진' in A else None

# 겉면 사진 이름(스페인어) → 우리말 이름
WORDS = [('arcos_lisos', '아치'), ('mold_arco', '아치장식띠'), ('arco', '아치'), ('columna', '기둥'), ('detmoldura', '장식조각'),
         ('molduraterraza', '테라스장식띠'), ('moldura_volado', '처마장식띠'), ('moldura_techo', '천장장식띠'), ('moldura2piso', '2층장식띠'), ('moldura', '장식띠'),
         ('escalera', '계단'), ('postes_barandal', '난간기둥'), ('barandal', '난간'), ('marco_puerta', '문틀'), ('puerta', '문'),
         ('vigas', '들보'), ('techo_01', '지붕2'), ('techo', '지붕'), ('muros', '벽'), ('pared_barro', '흙벽'), ('pared_calle', '길가벽'), ('piso_rustico', '돌바닥'),
         ('piso_patio', '안뜰바닥'), ('concreto', '콘크리트'), ('cantera', '주황돌'), ('losa', '판석'), ('Barro', '흙기와'), ('escurridera', '물받이'),
         ('jardinera', '화단'), ('fuente', '분수'), ('madera_rustica', '거친나무'), ('rust_detalle', '녹슨쇠장식'), ('rust', '녹슨쇠'), ('ceramic_tile', '타일'),
         ('Fierro', '쇠'), ('fierro', '쇠'), ('WOOD', '나무'), ('madera', '나무')]
NAMED = {'Arch': '아치', 'Beam': '들보', 'Candle': '초', 'Chair_Cafe_Round': '카페의자_둥근', 'Chair_Cafe_Square': '카페의자_네모', 'Chair_Patio': '안뜰의자',
         'Chair_Wood': '나무의자', 'Chandelier': '샹들리에', 'Dish': '접시', 'Door_Arch': '아치문', 'Door': '문', 'Fountain': '분수', 'Glass': '유리잔',
         'Handrail_Bracket': '난간받침', 'Pendant': '매다는등', 'Pillar': '기둥', 'PlaceMat': '식탁매트', 'PlantHolder': '화분받침', 'Portraits': '액자',
         'Pot': '화분', 'Rings': '쇠고리화분걸이', 'SaltShaker': '소금통', 'Silverware': '수저', 'Table_Cafe': '카페탁자', 'Table_Patio': '안뜰탁자',
         'Table_Wood': '나무탁자', 'Tree_Bases': '나무받침', 'AshTray': '재떨이', 'Water': '분수물', 'Dirt': '화분흙', 'Mesh': '기타'}
CAT = {'아치': '아치·기둥', '기둥': '아치·기둥', '아치문': '문·창', '문': '문·창', '문틀': '문·창', '난간': '난간·계단', '난간기둥': '난간·계단', '난간받침': '난간·계단', '계단': '난간·계단',
       '지붕': '지붕·들보', '지붕2': '지붕·들보', '들보': '지붕·들보', '흙기와': '지붕·들보', '거친나무': '지붕·들보', '물받이': '지붕·들보',
       '벽': '벽·바닥', '흙벽': '벽·바닥', '길가벽': '벽·바닥', '돌바닥': '벽·바닥', '안뜰바닥': '벽·바닥', '콘크리트': '벽·바닥', '주황돌': '벽·바닥', '판석': '벽·바닥', '타일': '벽·바닥'}

def kor(img, fallback):
    for k, v in WORDS:
        if any(k in i for i in img): return v
    return fallback

def cat(nm):
    if nm in CAT: return CAT[nm]
    if '장식' in nm: return '장식띠'
    if '쇠' in nm: return '쇠장식'
    return '가구·소품'

bpy.ops.wm.open_mainfile(filepath=SRC)
src_objs = [o for o in bpy.data.objects if o.type == 'MESH']
lib = bpy.data.collections.new('건축자재'); 
scene = bpy.data.scenes.new('건축자재'); scene.collection.children.link(lib)

def part_mesh(o, mn, mx, name):
    """o 에서 bbox(mn,mx) 안에 통째로 들어가는 조각만 떼어 바닥 가운데가 원점인 새 메시로"""
    bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world); bm.verts.ensure_lookup_table()
    t = 0.012; seen = set(); keep = set()
    for v in bm.verts:
        if v.index in seen: continue
        st = [v]; seen.add(v.index); vs = []
        while st:
            x = st.pop(); vs.append(x)
            for e in x.link_edges:
                y = e.other_vert(x)
                if y.index not in seen: seen.add(y.index); st.append(y)
        if all(mn[k] - t <= x.co[k] <= mx[k] + t for x in vs for k in range(3)): keep.update(x.index for x in vs)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.index not in keep], context='VERTS')
    c = Vector(((mn[0] + mx[0]) / 2, (mn[1] + mx[1]) / 2, mn[2]))
    bm.transform(Matrix.Translation(-c))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for m in o.data.materials: me.materials.append(m)
    return me

made = []; count = collections.Counter(); SEEN = []
_COL = {}
def matcol(m):
    """재질의 대표 색(첫 그림 평균) — 무늬만 살짝 다른 같은 부품을 하나로 보기 위해"""
    if m is None: return (0, 0, 0)
    if m.name in _COL: return _COL[m.name]
    c = (0.5, 0.5, 0.5)
    try:
        im = next(n.image for n in m.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image)
        px = im.pixels[:]; n = len(px) // 4; st = max(1, n // 4000)
        r = g = b = 0; k = 0
        for i in range(0, n, st): r += px[i*4]; g += px[i*4+1]; b += px[i*4+2]; k += 1
        c = (r / k, g / k, b / k)
    except Exception: pass
    _COL[m.name] = c; return c
def colclose(ma, mb):
    if len(ma) != len(mb): return False
    import bpy as _b
    for x, y in zip(ma, mb):
        ca, cb = matcol(_b.data.materials.get(x)), matcol(_b.data.materials.get(y))
        if max(abs(ca[i] - cb[i]) for i in range(3)) > 0.1: return False
    return True
def sig(me):
    xs = [v.co for v in me.vertices]
    if not xs: return None
    d = sorted(max(c[k] for c in xs) - min(c[k] for c in xs) for k in range(2))
    return (d[0], d[1], max(c.z for c in xs) - min(c.z for c in xs), len(xs), tuple(sorted(m.name for m in me.materials if m)))
def same(a, b, nm_a, nm_b):
    # 같은 것(돌려 놓은 것, 크기 15cm·꼭짓점 25% 안쪽 차이)은 하나만 (사용자 2026-12-13 '동일한 것은 1개씩만')
    if nm_a != nm_b or not (a[4] == b[4] or colclose(a[4], b[4])): return False
    if abs(a[2] - b[2]) <= 0.1 and abs(a[3] - b[3]) <= 0.05 * max(a[3], b[3]) and max(a[1], b[1]) < 2.5: return True   # 돌려 놓은 같은 가구
    if any(abs(a[i] - b[i]) > max(0.15, 0.06 * max(a[i], b[i])) for i in range(3)): return False
    return abs(a[3] - b[3]) <= 0.4 * max(a[3], b[3])
def lod_same(a, b, na, nb):
    """같은 물건의 거친 판·고운 판(꼭짓점 수만 다름): 크기 5cm 안쪽 + 같은 재질"""
    return na == nb and (a[4] == b[4] or colclose(a[4], b[4])) and all(abs(a[i] - b[i]) <= 0.05 for i in range(3))
def add(me, nm, info):
    k = sig(me)
    if k is not None:
        for i_, (k2, n2, o2) in enumerate(SEEN):
            if o2 is not None and lod_same(k, k2, nm, n2):
                if k[3] > k2[3]:
                    old = o2.data; on_ = old.name; o2.data = me; bpy.data.meshes.remove(old); me.name = on_; SEEN[i_] = (k, n2, o2)
                else: bpy.data.meshes.remove(me)
                return None
    if k is None or any(same(k, k2, nm, n2) for k2, n2, _o in SEEN): bpy.data.meshes.remove(me); return None
    SEEN.append((k, nm, None))
    count[nm] += 1; full = f'{nm}_{count[nm]:02d}'
    me.name = full; ob = bpy.data.objects.new(full, me); lib.objects.link(ob)
    SEEN[-1] = (SEEN[-1][0], SEEN[-1][1], ob)
    ob.asset_mark(); ob.asset_data.tags.new(cat(nm)); ob.asset_data.description = info
    made.append(dict(이름=full, 분류=cat(nm), 크기=[round(x, 2) for x in ob.dimensions], 장면속개수=info))
    return ob

# 1) 건축 부품(뭉친 메시에서 떼어 낸 것) — 8m 넘는 통 벽·바닥은 빼고 겉면 재질로만 저장
byname = {o.name: o for o in src_objs}
for t in TYPES['types']:
    if max(t['dims']) > 8 or len(len(t['img']) and t['img'] or [1]) == 0: continue
    o = byname[t['o']]; nm = kor(t['img'], '부품')
    me = part_mesh(o, t['mn'], t['mx'], nm)
    if len(me.vertices) == 0: continue
    add(me, nm, f"산미겔 장면 속 {t['cnt']}개 · 원래 {t['o']}")
# 2) 이름 있는 가구·소품
stems = collections.OrderedDict()
for o in src_objs:
    if o.name.startswith('group') or o.name.isdigit(): continue
    s = re.sub(r'[\s._]*\(?\d+\)?$', '', re.sub(r'\.\d+$', '', o.name))
    stems.setdefault(s, []).append(o)
for s, L in stems.items():
    key = next((k for k in sorted(NAMED, key=len, reverse=True) if s.startswith(k)), None)
    if key in ('Water', 'Dirt', 'Mesh', None): continue
    # 같은 이름 안에서도 모양이 다르면 따로
    shapes = {}
    for o in L: shapes.setdefault((len(o.data.vertices), tuple(round(x, 1) for x in o.dimensions)), o)
    for o in shapes.values():
        me = o.data.copy(); bm = bmesh.new(); bm.from_mesh(me); bm.transform(Matrix.Diagonal(o.matrix_world.to_scale()).to_4x4() @ o.matrix_world.to_quaternion().to_matrix().to_4x4())
        lo = min((v.co.z for v in bm.verts), default=0); xs = [v.co.x for v in bm.verts]; ys = [v.co.y for v in bm.verts]
        if xs: bm.transform(Matrix.Translation(Vector((-(min(xs) + max(xs)) / 2, -(min(ys) + max(ys)) / 2, -lo))))
        bm.to_mesh(me); bm.free()
        add(me, NAMED[key], f'산미겔 장면 속 {len(L)}개 · 원래 {s}')
# 3) 벽·바닥·지붕 겉면 재질 → 재질 자산(새 건물에 입힘)
mats = []
for m in bpy.data.materials:
    if not m.node_tree: continue
    imgs = [n.image.name for n in m.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image]
    nm = kor(imgs, None)
    if nm and cat(nm) != '가구·소품':
        m.asset_mark(); m.asset_data.tags.new('겉면'); m.asset_data.description = ', '.join(imgs)
        m['우리말'] = nm; mats.append(dict(재질=m.name, 이름=nm, 사진=imgs)); m.use_fake_user = True

# 줄지어 놓기(블렌더에서 열었을 때 보기 좋게)
x = 0; row = 0; cur = None
for ob in sorted(lib.objects, key=lambda o: (o.asset_data.tags[0].name, o.name)):
    tg = ob.asset_data.tags[0].name
    if tg != cur: cur = tg; row += 1; x = 0
    ob.location = (x + ob.dimensions.x / 2, row * 10, 0); x += ob.dimensions.x + 0.5

# 원래 장면 지우고 저장
for sc in list(bpy.data.scenes):
    if sc != scene: bpy.data.scenes.remove(sc)
bpy.context.window.scene = scene if bpy.context.window else None
for _ in range(4): bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
bpy.ops.file.pack_all()
bpy.context.preferences.filepaths.save_version = 0   # .blend1 예비 파일 안 만듦
bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True)
json.dump(dict(부품=made, 재질=mats), open(OUT.replace('.blend', '_목록.json'), 'w'), ensure_ascii=False, indent=1)
print('부품', len(made), '재질', len(mats), '저장', OUT)
