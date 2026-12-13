# 큰 3D 장면(비스트로·스폰자 등)에서 건축 부품·가구를 하나씩 떼어 '건축자재' 블렌더 파일(에셋 라이브러리)로 저장
# (사용자 2026-12-13 '산미겔 부품 정리' → '비스트로, 스폰자 부품도 같이 모아줘', '동일한 것은 1개씩만')
# 산미겔은 실사3D/산미겔_건축자재.py (같은 방식).
# 사용: BLENDER_USER_RESOURCES=$PWD/models/blender_user .bpy_venv/bin/python -I 실사3D/건축자재_모으기.py \
#         <원본.blend|.obj> <결과.blend> [--배율 1.0] [--최대 15] [--그림크기 1024]
#   → 결과.blend (부품 = 물체 에셋, 벽·바닥·지붕 겉면 = 재질 에셋, 그림은 jpg 로 줄여 파일 안에 넣음) + 결과_목록.json
import bpy, bmesh, json, sys, re, os, math, collections
from mathutils import Vector, Matrix
A = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
SRC, OUT = A[0], A[1]
def opt(k, d): return A[A.index(k) + 1] if k in A else d
SCALE = float(opt('--배율', '1')); MAXD = float(opt('--최대', '15')); TEX = int(opt('--그림크기', '1024'))

# 이름(영어·스페인어 낱말) → 우리말. 앞에 있는 것이 먼저.
WORDS = [('lion', '사자머리'), ('vase_hanging', '매다는화분'), ('vase_round', '둥근화분'), ('vase', '꽃병'), ('plantpot', '화분'), ('flagpole', '깃대'), ('chain', '쇠사슬'),
         ('fabric', '천'), ('curtain', '커튼'), ('awning', '차양'), ('column', '기둥'), ('pillar', '기둥'), ('arch', '아치'), ('balcony', '발코니'), ('cornice', '처마장식'),
         ('trim', '장식띠'), ('ornament', '장식'), ('focus', '장식'), ('details', '장식'), ('chimney', '굴뚝'), ('roofing', '지붕'), ('roof', '지붕'), ('shingle', '지붕'),
         ('rollup_door', '셔터'), ('door', '문'), ('window', '창'), ('glass', '유리'), ('shopsign', '간판'), ('sign', '간판'), ('banner', '현수막'), ('letters', '간판글자'),
         ('stringlight', '줄전구'), ('streetlight', '가로등'), ('lantern', '등'), ('spotlight', '조명'), ('light_bulb', '전구'), ('bollard', '볼라드'), ('sidewalkbarrier', '울타리'),
         ('manhole', '맨홀'), ('trashcan', '쓰레기통'), ('electricbox', '전기함'), ('antenna', '안테나'), ('aerial', '안테나'), ('vespa', '스쿠터'), ('chair', '의자'),
         ('table', '탁자'), ('ashtray', '재떨이'), ('napkin', '냅킨꽂이'), ('liquorbottle', '술병'), ('bottle', '병'), ('menusign', '메뉴판'), ('book', '책'),
         ('cypress', '사이프러스'), ('linde', '보리수'), ('tree', '나무'), ('hedge', '회양목'), ('bux', '회양목'), ('ivy', '담쟁이'), ('flower', '꽃'), ('leaf', '잎'), ('foliage', '화초'),
         ('cobble', '돌바닥'), ('pavement', '바닥'), ('curbstone', '연석'), ('floor', '바닥'), ('ceiling', '천장'), ('brick', '벽돌'), ('plaster', '회벽'),
         ('concrete', '콘크리트'), ('wood_painted', '창틀'), ('wood', '나무판'), ('metal', '쇠'), ('forge', '쇠'), ('bronze', '청동'), ('pipe', '관'), ('plastic', '플라스틱'), ('street', '길')]
CAT = {'아치': '아치·기둥', '기둥': '아치·기둥', '문': '문·창', '창': '문·창', '셔터': '문·창', '유리': '문·창', '창틀': '문·창', '발코니': '난간·발코니',
       '지붕': '지붕·굴뚝', '굴뚝': '지붕·굴뚝', '처마장식': '장식', '장식띠': '장식', '장식': '장식', '사자머리': '장식', '청동': '장식',
       '돌바닥': '벽·바닥', '바닥': '벽·바닥', '연석': '벽·바닥', '천장': '벽·바닥', '벽돌': '벽·바닥', '회벽': '벽·바닥', '콘크리트': '벽·바닥', '길': '벽·바닥',
       '차양': '차양·천', '천': '차양·천', '커튼': '차양·천', '가로등': '등·조명', '등': '등·조명', '조명': '등·조명', '줄전구': '등·조명', '전구': '등·조명',
       '사이프러스': '나무·화초', '보리수': '나무·화초', '나무': '나무·화초', '회양목': '나무·화초', '담쟁이': '나무·화초', '꽃': '나무·화초', '잎': '나무·화초', '화초': '나무·화초',
       '간판': '간판', '현수막': '간판', '간판글자': '간판', '메뉴판': '간판'}
SURF = {'벽·바닥', '지붕·굴뚝'}

def kor(words):
    t = ' '.join(words).lower()
    for k, v in WORDS:
        if k in t: return v
    return None

def cat(nm): return CAT.get(nm, '가구·소품')

# ── 원본 열기
if SRC.lower().endswith('.obj'):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.obj_import(filepath=SRC, up_axis='Y', forward_axis='NEGATIVE_Z')
else:
    bpy.ops.wm.open_mainfile(filepath=SRC)
src = [o for o in bpy.data.objects if o.type == 'MESH']
print('원본 물체', len(src), flush=True)

def islands(bm):
    seen = set(); out = []
    for v in bm.verts:
        if v.index in seen: continue
        st = [v]; seen.add(v.index); vs = []
        while st:
            x = st.pop(); vs.append(x)
            for e in x.link_edges:
                y = e.other_vert(x)
                if y.index not in seen: seen.add(y.index); st.append(y)
        out.append(vs)
    return out

def groups(isl, t=0.01):
    """닿아 있는 조각끼리 묶기 — 바닥·벽 같은 큰 조각(3m 넘음)은 다른 조각과 묶지 않음(다 삼켜 버림)"""
    t = t / SCALE; BIGL = 3 / SCALE
    bb = []
    for vs in isl:
        bb.append(([min(v.co[k] for v in vs) for k in range(3)], [max(v.co[k] for v in vs) for k in range(3)]))
    n = len(isl); par = list(range(n))
    def f(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    small = [max(bb[i][1][k] - bb[i][0][k] for k in range(3)) < BIGL for i in range(n)]
    idx = sorted(range(n), key=lambda i: bb[i][0][0])
    for a in range(n):
        i = idx[a]
        if not small[i]: continue
        for b in range(a + 1, n):
            j = idx[b]
            if bb[j][0][0] > bb[i][1][0] + t: break
            if not small[j]: continue
            if all(bb[j][0][k] <= bb[i][1][k] + t and bb[i][0][k] <= bb[j][1][k] + t for k in range(3)): par[f(i)] = f(j)
    g = collections.defaultdict(list)
    for i in range(n): g[f(i)].extend(isl[i])
    return list(g.values())

def mesh_from(o, keep, name):
    bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world); bm.transform(Matrix.Scale(SCALE, 4))
    bm.verts.ensure_lookup_table()
    if keep is not None:
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.index not in keep], context='VERTS')
    if not bm.verts: bm.free(); return None
    xs = [v.co for v in bm.verts]
    c = Vector(((min(p.x for p in xs) + max(p.x for p in xs)) / 2, (min(p.y for p in xs) + max(p.y for p in xs)) / 2, min(p.z for p in xs)))
    bm.transform(Matrix.Translation(-c))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for m in o.data.materials: me.materials.append(m)
    # 실제로 쓰는 재질만 남김
    used = {p.material_index for p in me.polygons}
    return me

lib = bpy.data.collections.new('건축자재'); scene = bpy.data.scenes.new('건축자재'); scene.collection.children.link(lib)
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
    d = sorted(max(c[k] for c in xs) - min(c[k] for c in xs) for k in range(2))
    used = sorted({me.materials[p.material_index].name for p in me.polygons if p.material_index < len(me.materials) and me.materials[p.material_index]})
    return (d[0], d[1], max(c.z for c in xs) - min(c.z for c in xs), len(xs), tuple(used))

def same(a, b, na=None, nb=None):
    # 같은 것(돌려 놓은 것, 크기 15cm·꼭짓점 25% 안쪽 차이)은 하나만 (사용자 2026-12-13 '동일한 것은 1개씩만')
    if not (a[4] == b[4] or (na == nb and colclose(a[4], b[4]))): return False
    if abs(a[2] - b[2]) <= 0.1 and abs(a[3] - b[3]) <= 0.05 * max(a[3], b[3]) and max(a[1], b[1]) < 2.5: return True
    if any(abs(a[i] - b[i]) > max(0.15, 0.06 * max(a[i], b[i])) for i in range(3)): return False
    return abs(a[3] - b[3]) <= 0.4 * max(a[3], b[3])

def lod_same(a, b, na, nb):
    """같은 물건의 거친 판·고운 판(꼭짓점 수만 다름): 크기 5cm 안쪽 + 같은 재질"""
    return na == nb and (a[4] == b[4] or colclose(a[4], b[4])) and all(abs(a[i] - b[i]) <= 0.05 for i in range(3))
def add(me, nm, info):
    if me is None or len(me.vertices) < 4: return
    k = sig(me)
    if k is not None:
        for i_, (k2, n2, o2) in enumerate(SEEN):
            if o2 is not None and lod_same(k, k2, nm, n2):
                if k[3] > k2[3]:
                    old = o2.data; on_ = old.name; o2.data = me; bpy.data.meshes.remove(old); me.name = on_; SEEN[i_] = (k, n2, o2)
                else: bpy.data.meshes.remove(me)
                return None
    if max(k[1], k[2]) > MAXD or max(k[1], k[2]) < 0.12 or any(same(k, k2, nm, n2) for k2, n2, _o in SEEN):
        bpy.data.meshes.remove(me); return
    SEEN.append((k, nm, None))
    count[nm] += 1; full = f'{nm}_{count[nm]:03d}'
    me.name = full; ob = bpy.data.objects.new(full, me); lib.objects.link(ob)
    SEEN[-1] = (SEEN[-1][0], SEEN[-1][1], ob)
    ob.asset_mark(); ob.asset_data.tags.new(cat(nm)); ob.asset_data.description = info
    made.append(dict(이름=full, 분류=cat(nm), 크기=[round(x, 2) for x in ob.dimensions], 원래=info))

for i, o in enumerate(src):
    mats = [m.name for m in o.data.materials if m]
    imgs = [n.image.name for m in o.data.materials if m and m.node_tree for n in m.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image]
    base = re.sub(r'^Bistro_Research_Exterior_', '', o.name)
    big = max(o.dimensions) * SCALE > min(MAXD, 6)
    if not big:
        nm = kor([base]) or kor(mats + imgs) or '부품'
        add(mesh_from(o, None, nm), nm, base); continue
    # 큰 물체 = 여러 부품이 뭉친 것 → 닿은 조각끼리 떼어 냄
    bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world); bm.verts.ensure_lookup_table()
    gs = [{v.index for v in g} for g in groups(islands(bm))]; bm.free()
    if len(gs) > 4000: print('조각이 너무 많아 건너뜀', o.name, len(gs)); continue
    for g in gs:
        keep = g
        # 조각이 쓰는 재질 이름으로
        me = mesh_from(o, keep, 'tmp')
        if me is None: continue
        used = [me.materials[p.material_index].name for p in me.polygons if p.material_index < len(me.materials) and me.materials[p.material_index]]
        top = [collections.Counter(used).most_common(1)[0][0]] if used else []
        timg = [n.image.name for m in me.materials if m and m.name in top and m.node_tree for n in m.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image]
        nm = kor(top) or kor(timg) or kor([base]) or '부품'
        add(me, nm, base)
    if i % 50 == 0: print('…', i, len(made), flush=True)

# 벽·바닥·지붕 겉면 재질 → 재질 자산
mats_out = []
for m in bpy.data.materials:
    if not m.node_tree or m.users == 0: continue
    nm = kor([m.name])
    if nm and cat(nm) in SURF:
        m.asset_mark(); m.asset_data.tags.new('겉면'); m['우리말'] = nm; m.use_fake_user = True
        mats_out.append(dict(재질=m.name, 이름=nm))

# 줄지어 놓기
x = 0; row = 0; cur = None
for ob in sorted(lib.objects, key=lambda o: (o.asset_data.tags[0].name, o.name)):
    tg = ob.asset_data.tags[0].name
    if tg != cur: cur = tg; row += 1; x = 0
    ob.location = (x + ob.dimensions.x / 2, row * 20, 0); x += ob.dimensions.x + 0.5

for sc in list(bpy.data.scenes):
    if sc != scene: bpy.data.scenes.remove(sc)
for _ in range(4): bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)

# 그림: 크기를 줄여 jpg 로 → 파일 안에 넣음(깃허브 100MB 제한 안쪽, 다른 서버에서도 열림)
tmpd = os.path.join(os.path.dirname(os.path.abspath(OUT)), '_그림_임시'); os.makedirs(tmpd, exist_ok=True)
for im in list(bpy.data.images):
    if im.source != 'FILE' or im.users == 0: continue
    try:
        im.reload(); w, h = im.size
        if w == 0: continue
        s = min(1, TEX / max(w, h)); im.scale(max(1, int(w * s)), max(1, int(h * s)))
        alpha = im.name.lower().endswith(('.png', '.tga')) and im.channels == 4 and any(k in im.name.lower() for k in ('base', 'diff', 'color', 'albedo', 'leaf', 'foliage', 'ivy', 'flower', 'hedge'))
        ext = 'png' if alpha else 'jpg'
        p = os.path.join(tmpd, re.sub(r'[^\w.-]', '_', os.path.splitext(im.name)[0]) + '.' + ext)
        im.filepath_raw = p; im.file_format = 'PNG' if alpha else 'JPEG'; im.save(quality=85) if not alpha else im.save()
        im.filepath = p; im.reload(); im.pack()
    except Exception as e:
        print('그림 건너뜀', im.name, e)
bpy.context.preferences.filepaths.save_version = 0   # .blend1 예비 파일 안 만듦
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(OUT), compress=True)
import shutil; shutil.rmtree(tmpd, ignore_errors=True)
json.dump(dict(원본=SRC, 부품=made, 재질=mats_out), open(OUT.replace('.blend', '_목록.json'), 'w'), ensure_ascii=False, indent=1)
print('부품', len(made), '재질', len(mats_out), '저장', OUT, collections.Counter(p['분류'] for p in made))
