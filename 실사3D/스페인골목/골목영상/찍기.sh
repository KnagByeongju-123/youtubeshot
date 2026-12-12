#!/bin/bash
# 골목세비야나(1번 모델, 스페인 골목 MoGe 무대) 영상 조각 찍기: bash 실사3D/스페인골목/골목영상/찍기.sh <조각 두 자리> <첫 장> <마지막 장> [--장 a,b,c (시험)]
# 무대(사진 입체) → 인물(투명, 그림자 포함) → 합치기(배경 흐림) → 조각 mp4 커밋. 이미 찍은 장은 건너뜀.
NN=$1; S=$2; E=$3; shift 3; cd "$(git rev-parse --show-toplevel)"
export BLENDER_USER_RESOURCES=$PWD/models/blender_user
H=실사3D/스페인골목; CAM=$PWD/$H/골목솔로카메라.py; O=out/골목_$NN; mkdir -p $O
if [ "$1" = "--장" ]; then FR=$2; else FR=$(seq -s, $S $E); fi
TODO=$(for f in ${FR//,/ }; do [ -f $O/무대_$(printf %04d $f).png ] || echo -n "$f,"; done); TODO=${TODO%,}
[ -n "$TODO" ] && .bpy_venv/bin/python -I $H/무대샷.py -- --폴더 $O --장 $TODO --카메라파일 골목솔로카메라.py --샘플 24 2>&1 | grep -v Warning | grep -v "^ *wd\|Fra:" | tail -3
# 인물은 30장씩 블렌더를 새로 켜서 찍음 — 한 번에 100장 넘게 이어 찍으면 끝쪽 장에 살구색 띠가 생기거나 인물이 빠졌음(2026-12-12 조각 01~06)
TODO=$(for f in ${FR//,/ }; do [ -f $O/B_$(printf %04d $f).png ] || echo "$f"; done)
while [ -n "$TODO" ]; do
  B30=$(echo "$TODO" | head -30 | paste -sd,); TODO=$(echo "$TODO" | tail -n +31)
  .bpy_venv/bin/python -I 실사3D/현악이중주/이중주샷.py -- --누구 B --폴더 $O --장 $B30 --그림자판 1.2x6 --의상B 그대로 --카메라 $CAM \
    --핏기 1.6 --피부결 1.2 --악기실감 --샘플 32 2>&1 | grep -v "Warning\|use_nodes\|^ *[a-z_]* = \|Fra:"
done
MISS=$(for f in ${FR//,/ }; do [ -f $O/B_$(printf %04d $f).png ] || echo -n "$f "; done)
[ -n "$MISS" ] && { echo "인물 덜 찍힘: $MISS — 같은 명령을 다시 켜세요"; exit 1; }
TODO=$(for f in ${FR//,/ }; do [ -f $O/합_$(printf %04d $f).png ] || echo -n "$f,"; done); TODO=${TODO%,}
[ -n "$TODO" ] && .supertonic_venv/bin/python $H/무대샷.py 합치기 $O $TODO --카메라파일 골목솔로카메라.py --흐림 1 | tail -1
[ "$1" = "--장" ] && exit 0
N=$(ls $O/합_*.png 2>/dev/null | wc -l); W=$((E - S + 1))
if [ "$N" -ge "$W" ]; then
  G=$H/골목영상/조각/$NN; mkdir -p $G
  ffmpeg -y -loglevel error -framerate 24 -start_number $S -i $O/합_%04d.png -c:v libx264 -preset slow -crf 14 -pix_fmt yuv420p $G/조각.mp4
  git add -f $G/조각.mp4 && git commit -q -m "골목세비야나 영상 조각 $NN (장 $S~$E)"
  echo "조각 $NN 완료 $N장"
else
  echo "조각 $NN 덜 찍힘 $N/$W"
fi
