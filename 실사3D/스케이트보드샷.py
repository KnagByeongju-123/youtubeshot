"""스케이트보드 타는 정지샷 (사용자 2026-12-01 '여자아나운서2·5 스케이트보드 타는 장면샷', '스케이트보드샷으로 저장')
기타샷.py 의 스케이트보드 부분(--악기 스케이트보드)을 기본값과 함께 부름 — 보드·자세·FPV 구도는 기타샷.py 안에 있음 (같은 코드를 두 곳에 두지 않음)
기본: 노을 해안도로(Poly Haven victoria_sunset, CC0, 배경방향 0.27) + FPV 드론 정지샷(16mm 광각·무릎 높이·14° 기울임·초속 3m 흐름) 16:9 1920×1080
사용: .bpy_venv/bin/python -I 실사3D/스케이트보드샷.py <인물.glb> <결과폴더> [기타샷.py 옵션 …]   → <결과폴더>/스케이트보드_FPV.png
  배경 사진이 없으면(새 서버) 먼저 받음: models/polyhaven/_hdri/victoria_sunset.jpg, victoria_sunset_1k.hdr
  다른 구도: --샷 보드,보드옆 (낮은 앵글) / 옵션: --속도 3.0 --기울기 14 --fpv렌즈 16 --fpv자리 1.25,-1.05,0.36 --무릎굽힘 0.18 --보드색 0.75,0.12,0.06
"""
import os, sys, subprocess, urllib.request
here = os.path.dirname(os.path.abspath(__file__)); root = os.path.dirname(here)
a = sys.argv[1:]
if len(a) < 2: print(__doc__); sys.exit(1)
DEF = {"--악기": "스케이트보드", "--가을": "victoria_sunset", "--저녁": "0", "--낙엽": "0", "--배경방향": "0.27", "--크기": "1920x1080", "--샘플": "48", "--샷": "FPV"}
for k, v in DEF.items():
    if k not in a: a += [k, v]
pl = a[a.index("--가을") + 1]; hd = os.path.join(root, "models", "polyhaven", "_hdri"); os.makedirs(hd, exist_ok=True)
for fn, url in ((f"{pl}.jpg", f"https://dl.polyhaven.org/file/ph-assets/HDRIs/extra/Tonemapped%20JPG/{pl}.jpg"), (f"{pl}_1k.hdr", f"https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/1k/{pl}_1k.hdr")):
    p = os.path.join(hd, fn)
    if not os.path.exists(p):
        print("배경 받기", fn); rq = urllib.request.Request(url, headers={"User-Agent": "asset-fetcher/1.0"})   # Poly Haven 은 프로그램 이름이 없으면 403
        open(p, "wb").write(urllib.request.urlopen(rq).read())
sys.exit(subprocess.call([os.path.join(root, ".bpy_venv", "bin", "python"), "-I", os.path.join(here, "기타샷.py")] + a))
