# 국가유산청 실측모델 건물을 '한국부품세트' 하나로 모음 (사용자 2026-12-13 '한국 문화재청에서 받은 건물들도 한국부품세트으로 저장')
# 이미 깃에 있는 무대 파일(…_가벼움.blend)에서 건물만 꺼냄 → 원점 = 바닥 가운데, 위치 0, 겉면 그림은 최대 2048 jpg 로 줄여 파일 안에,
# 블렌더 '자산(asset)' 표시 + 분류 태그. 출처: 국가유산청 실측모델(공공누리 제1유형) — 설명란 "무대: <이름> 실측모델 (국가유산청, 공공누리 제1유형)"
# 사용: .bpy_venv/bin/python -I 실사3D/한국부품세트_모으기.py -- --묶음 궁궐|정자 [--그림크기 2048]
# 쓰기: bpy.data.libraries.load('실사3D/한국부품세트/한국부품세트_궁궐.blend' 또는 _정자.blend) 로 이름('인정전' 등)을 불러 놓음
import bpy, sys, os, json, tempfile
from mathutils import Vector, Matrix
A = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
# 깃 한 파일 100MB 한도 → 두 파일로 나눔: 궁궐(전각·문·행각·비각) / 정자(정자·안향청)
GROUP = A[A.index('--묶음') + 1] if '--묶음' in A else '궁궐'
OUT = f'실사3D/한국부품세트/한국부품세트_{GROUP}.blend'
SZ = int(A[A.index('--그림크기') + 1]) if '--그림크기' in A else 2048

# (원본 파일, 원본 이름, 새 이름, 분류, 설명, 공공데이터포털 번호)
SRC = [
    ('실사3D/영화당/영화당_무대_가벼움.blend', '영화당_창덕궁_영화당_실측모델링_저용량', '영화당', '전각', '창덕궁 후원 영화당(부용지 동쪽, 과거 시험 보던 곳)', ''),
    ('실사3D/인정전마당/인정전마당_가벼움.blend', '인정전', '인정전', '전각', '창덕궁 정전 인정전(2층 지붕·월대·계단)', '15114624'),
    ('실사3D/인정전마당/인정전마당_가벼움.blend', '인정문', '인정문', '문', '창덕궁 인정문(인정전 앞 정문)', '15114623'),
    ('실사3D/인정전마당/인정전마당_가벼움.blend', '인정전_동행각', '동행각', '행각', '인정전 동쪽 행각(긴 회랑, 아주 김)', '15114636'),
    ('실사3D/인정전마당/인정전마당_가벼움.blend', '인정전_서행각', '서행각', '행각', '인정전 서쪽 행각(회랑)', '15114639'),
    ('실사3D/창덕궁마당/창덕궁마당_가벼움.blend', '관광청', '관광청', '행각', '창덕궁 관광청(긴 행각 건물)', '15114612'),
    ('실사3D/창덕궁마당/창덕궁마당_가벼움.blend', '사정기비각', '사정기비각', '비각', '창덕궁 사정기비각(비석을 모신 작은 집)', ''),
    ('실사3D/연못정자/연못정자_가벼움.blend', '부용정', '부용정', '정자', '창덕궁 후원 부용정(열 십 자 모양 정자, 한쪽 발이 연못에)', '15114611'),
    ('실사3D/연못정자/연못정자_가벼움.blend', '애련정', '애련정', '정자', '창덕궁 후원 애련정(연못가 네모 정자, 축대·물속 돌기둥)', '15114670'),
    ('실사3D/누각/취한정_가벼움.blend', '취한정', '취한정', '정자', '창덕궁 후원 옥류천 취한정', '15114647'),
    ('실사3D/누각/청의정_가벼움.blend', '청의정', '청의정', '정자', '창덕궁 후원 옥류천 청의정(초가 둥근 지붕)', '15114645'),
    ('실사3D/누각/천석정_가벼움.blend', '천석정', '천석정', '정자', '창덕궁 후원 천석정', '15114644'),
    ('실사3D/누각/안향청_가벼움.blend', '안향청', '안향청', '전각', '사직단 안향청', '15115309'),
]

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
tmp = tempfile.mkdtemp()
목록 = []
done_img = set()
for f, src, nm, cat, desc, no in SRC:
    if (cat == '정자' or nm == '안향청') != (GROUP == '정자'): continue
    with bpy.data.libraries.load(f, link=False) as (a, b):
        b.objects = [src] if src in a.objects else []
    if not b.objects: print('없음', f, src); continue
    o = b.objects[0]; o.name = nm; o.parent = None
    o.data = o.data.copy() if o.data.users > 1 else o.data
    o.data.transform(o.matrix_basis); o.matrix_basis = Matrix()      # 돌림·크기를 메시에 넣음(장면에 넣기 전이라 matrix_world 는 아직 계산 안 됨)
    vs = [v.co for v in o.data.vertices]
    c = Vector(((min(v.x for v in vs) + max(v.x for v in vs)) / 2, (min(v.y for v in vs) + max(v.y for v in vs)) / 2, min(v.z for v in vs)))
    o.data.transform(Matrix.Translation(-c)); o.data.update()
    o.modifiers.clear(); sc.collection.objects.link(o)
    o.asset_mark(); o.asset_data.description = desc
    for t in ('국가유산', '한국', cat): o.asset_data.tags.new(t)
    # 겉면 그림 줄이기(jpg) → 파일 안에
    for m in o.data.materials:
        if not m or not m.node_tree: continue
        for n in m.node_tree.nodes:
            if n.type != 'TEX_IMAGE' or not n.image or n.image.name in done_img: continue
            im = n.image; done_img.add(im.name)
            if im.packed_file is None and not os.path.exists(bpy.path.abspath(im.filepath)): print('  그림 없음', im.name); continue
            w, h = im.size
            if max(w, h) > SZ: im.scale(SZ * w // max(w, h), SZ * h // max(w, h))
            p = os.path.join(tmp, f'{len(done_img)}.jpg'); im.filepath_raw = p; im.file_format = 'JPEG'
            sc.render.image_settings.quality = 88; im.save()
            if im.packed_file: im.unpack(method='REMOVE')
            im.filepath = p; im.reload(); im.pack()
    d = o.dimensions
    목록.append({'이름': nm, '분류': cat, '설명': desc, '크기': [round(d.x, 2), round(d.y, 2), round(d.z, 2)], '면': len(o.data.polygons),
               '출처': f'국가유산청 실측모델 {("공공데이터포털 " + no) if no else ""} (공공누리 제1유형)'.replace('  ', ' ')})
    print(f'{nm}: {d.x:.1f}×{d.y:.1f}×{d.z:.1f}m, 면 {len(o.data.polygons)}', flush=True)

os.makedirs(os.path.dirname(OUT), exist_ok=True)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(OUT), compress=True)
json.dump({'원본': '국가유산청 실측모델(공공누리 제1유형, 출처 표시하면 수익 영상 가능)', '부품': 목록},
          open(OUT.replace('.blend', '_목록.json'), 'w'), ensure_ascii=False, indent=1)
print('저장', OUT, f'{os.path.getsize(OUT) / 1e6:.0f}MB', len(목록), '채')
