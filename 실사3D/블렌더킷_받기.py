# BlenderKit 무료 3D 자료 찾기·받기 (사용자 2026-12-16 'BlenderKit' — 무료 회원 API 키는 환경의 네트워크 비밀로 저장, 코드엔 없음)
# 라이선스: 무료(is_free) 자료 중 royalty_free(BlenderKit 로열티 프리: 영상·그림에 넣어 수익 가능, 자료 파일 자체를 다시 나눠 주는 것은 안 됨)
#          또는 cc_zero 만 받음 → 받은 파일은 models/blenderkit/ (깃에 안 올림)
# 사용: python3 실사3D/블렌더킷_받기.py 찾기 "gothic library" [--종류 model|material|hdr] [--개수 15]
#       python3 실사3D/블렌더킷_받기.py 받기 <assetBaseId 앞 8자 이상 또는 전체> [--해상도 1K|2K|0_5K|blend] [--이름 폴더이름]
import json, sys, os, re, urllib.request, urllib.parse
API = 'https://www.blenderkit.com/api/v1'
A = sys.argv[1:]
def opt(k, d): return A[A.index(k) + 1] if k in A else d
def get(url):
    req = urllib.request.Request(url, headers={'Authorization': 'Bearer proxy-injected', 'User-Agent': 'blender-asset-fetch'})
    with urllib.request.urlopen(req, timeout=60) as r: return json.load(r)
def search(q, kind='model', n=15):
    qq = f"{q} asset_type:{kind} is_free:true"
    return get(f"{API}/search/?query={urllib.parse.quote(qq)}&page_size={n}").get('results', [])
OK_LIC = ('royalty_free', 'cc_zero')
if not A: print(__doc__ if __doc__ else open(__file__, encoding='utf8').read()[:800]); sys.exit()
if A[0] == '찾기':
    for r in search(A[1], opt('--종류', 'model'), int(opt('--개수', '15'))):
        d = r.get('dictParameters', {}) or {}
        sz = [d.get(k) for k in ('dimensionX', 'dimensionY', 'dimensionZ')]
        mark = '' if r.get('license') in OK_LIC else '  ← 라이선스 확인 필요'
        print(f"{r['assetBaseId']}  {r['name']}  | {r.get('license')} | 크기 {['%.2f' % x if x else '?' for x in sz]} | 작가 {r.get('author', {}).get('fullName', '')}{mark}")
elif A[0] == '받기':
    key = A[1]
    res = get(f"{API}/search/?query={urllib.parse.quote('asset_base_id:' + key)}").get('results', []) if len(key) >= 32 else []
    if not res:  # 앞 몇 자만 준 경우: 이름으로 다시 찾지 않고, 최근 검색 결과 캐시에서 찾음
        cache = os.path.join('models', 'blenderkit', '_검색.json')
        res = [r for r in (json.load(open(cache)) if os.path.exists(cache) else []) if r['assetBaseId'].startswith(key)]
    if not res: sys.exit('자료를 못 찾음 — assetBaseId 전체를 주거나 먼저 찾기를 하세요')
    r = res[0]
    if r.get('license') not in OK_LIC: sys.exit(f"라이선스 {r.get('license')} — 받지 않음")
    want = 'resolution_' + opt('--해상도', '1K') if opt('--해상도', '1K') != 'blend' else 'blend'
    files = {f['fileType']: f for f in r['files']}
    f = files.get(want) or files.get('blend')
    name = opt('--이름', re.sub(r'[^0-9A-Za-z가-힣_]+', '_', r['name']).strip('_').lower())
    out = os.path.join('models', 'blenderkit', name); os.makedirs(out, exist_ok=True)
    info = get(f['downloadUrl'] + '?scene_uuid=00000000-0000-0000-0000-000000000001')
    dst = os.path.join(out, name + '.blend')
    rq = urllib.request.Request(info['filePath'], headers={'User-Agent': 'Mozilla/5.0 (blender-asset-fetch)'})   # 파일 서버는 기본 urllib 이름을 막음
    with urllib.request.urlopen(rq, timeout=300) as r_, open(dst, 'wb') as w_: w_.write(r_.read())
    json.dump({'이름': r['name'], 'assetBaseId': r['assetBaseId'], '라이선스': r.get('license'),
               '작가': r.get('author', {}).get('fullName', ''), '파일': want}, open(os.path.join(out, '정보.json'), 'w'), ensure_ascii=False, indent=1)
    print('받음', dst, os.path.getsize(dst) // 1024, 'KB', '|', r.get('license'))
if A[0] == '찾기':  # 받기에서 앞 몇 자로 고를 수 있게 마지막 검색 결과를 남김
    os.makedirs(os.path.join('models', 'blenderkit'), exist_ok=True)
    json.dump(search(A[1], opt('--종류', 'model'), int(opt('--개수', '15'))), open(os.path.join('models', 'blenderkit', '_검색.json'), 'w'))
