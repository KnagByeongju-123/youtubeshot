#!/bin/bash
# 실사 3D 준비: 블렌더(파이썬 모듈 bpy) + MPFB2(사람 만들기) + MakeHuman CC0 자료
# 사용: bash 실사3D/준비.sh   (저장소 맨 위 폴더에서, 약 3~5분)
set -e
cd "$(dirname "$0")/.."
if [ ! -x .bpy_venv/bin/python ]; then python3.11 -m venv .bpy_venv; .bpy_venv/bin/pip -q install bpy; fi
.bpy_venv/bin/python -c "import bpy;print('블렌더',bpy.app.version_string)"
export BLENDER_USER_RESOURCES=$PWD/models/blender_user
D=models/mpfb_dl; mkdir -p $D $BLENDER_USER_RESOURCES
UA="asset-fetcher/1.0"   # Poly Haven·MakeHuman 은 프로그램 이름이 없으면 403
if [ ! -d $BLENDER_USER_RESOURCES/extensions/user_default/mpfb ]; then
  URL=$(curl -s -A $UA https://extensions.blender.org/api/v1/extensions/ | python3 -c "import json,sys;print(next(e['archive_url'] for e in json.load(sys.stdin)['data'] if e['id']=='mpfb'))")
  curl -s -A $UA -L -o $D/mpfb.zip "$URL"
  .bpy_venv/bin/python -I 실사3D/_mpfb_설치.py $PWD/$D/mpfb.zip
fi
DATA=$BLENDER_USER_RESOURCES/extensions/.user/user_default/mpfb/data
for u in asset_packs/makehuman_system_assets/makehuman_system_assets_cc0.zip functional/faceunits01.zip functional/visemes01.zip; do
  f=$D/$(basename $u); [ -f $f ] || curl -s -A $UA -L -o $f https://files.makehumancommunity.org/$u
  unzip -oq $f -d $DATA
done
# 커스텀(MakeHuman 사용자 제작, CC0) 머리 25종 + 옷(티셔츠·바지·신발) 묶음 (사용자 결정 2026-12-04: 커스텀 머리를 모든 모델에서 쓰게)
#   머리 이름은 실사3D.md '커스텀 머리' 표 — 인물_만들기.py 의 <머리> 자리나 얼굴형_바꾸기.py --머리 에 그대로 씀
for p in hair01 shirts01 pants01 shoes01 dress01 underwear01; do   # underwear01(CC0): 투피스 수영복처럼 쓰는 wolgade_female_top_01·panties_01 (여자모델9, 2026-12-05)
  f=$D/${p}_cc0.zip; [ -f $f ] || curl -s -A $UA -L -o $f https://files.makehumancommunity.org/asset_packs/$p/${p}_cc0.zip
  unzip -oq $f -d $DATA
done
# 개인 소장용 추가 묶음(사용자 결정 2026-12-04 '수익용이 아님, 개인소장용 → MakeHuman 머리·의상 추가 확보'): CC-BY(만든이 표시) 묶음 포함, 약 1GB
#   bash 실사3D/준비.sh 개인용  으로 돌릴 때만 받음. 번호·이름은 실사3D/커스텀자료/이름표.txt
if [ "$1" = "개인용" ]; then
  for x in hair02_ccby hair03_ccby dress02_cc-by dress03_cc-by skirts01_cc0 skirts02_cc-by suits01_cc0 suits02_cc0 suits03_cc-by shirts02_ccby shirts03_ccby pants02_ccby pants03_ccby shoes02_ccby shoes03_ccby eyebrows01_cc0 eyelashes01_cc0; do
    p=${x%%_*}; f=$D/$x.zip; [ -f $f ] || curl -s -A $UA -L -o $f https://files.makehumancommunity.org/asset_packs/$p/$x.zip
    unzip -oq $f -d $DATA
  done
  mkdir -p models/받은자료/바이올린; [ -f models/받은자료/바이올린/violin_mikeeusa.blend ] || curl -s -o models/받은자료/바이올린/violin_mikeeusa.blend https://opengameart.org/sites/default/files/violin_mikeeusa.blend
fi
echo "준비 끝: $DATA"
