#!/bin/bash
# 물결자진모리 두 정자 영상 조각 찍기: bash 실사3D/연못정자/물결영상/찍기.sh <인물 7|8> <조각 두 자리> <첫 장> <마지막 장> [--시험 초,...]
# 7번 = 애련정(구슬 술 드레스, 숱 보충·립스틱), 8번 = 부용정(드레스9). 건너편 정자에 다른 인물이 서 있음. 낮·바람 없음·핏기·니스칠 바이올린. 이미 찍은 장은 건너뜀. 다 찍으면 조각 mp4 커밋까지.
P=$1; NN=$2; S=$3; E=$4; shift 4; cd "$(git rev-parse --show-toplevel)"
export BLENDER_USER_RESOURCES=$PWD/models/blender_user
V=실사3D/연못정자/물결영상; B=실사3D/부용정
if [ "$P" = 7 ]; then
  A=($B/자세7번_숱.blend --자리 애련정 --모델 여자아나운서7 --피부그림 등장인물/동양여성_MakeHuman/피부/여자모델7번_피부_립.png --핏기 1.2 --건너편 $B/자세8번_드레스9.blend)
else
  A=($B/자세8번_드레스9.blend --모델 여자아나운서8 --판머리광택 0.55 --핏기 1.6 --건너편 $B/자세7번_숱.blend)
fi
O=out/m${P}_$NN; mkdir -p $O
.bpy_venv/bin/python -I 실사3D/연못정자_인물샷.py -- ${A[0]} $O "${A[@]:1}" --낮 --바람 0,0 --머리원래 --피부결 1.2 --악기실감 \
  --얼굴빛 90 --얼굴빛크기 3 --얼굴빛자리 -2.2,-2.6,2.0 --미소 0.15 --허리 3.0 --흔들 2.0 \
  --영상 $V/물결_${P}컷.json --활 $V/물결_활.json --초 41.4 --샘플 24 --크기 960x540 --시작장 $S --끝장 $E "$@"
[ "$1" = "--시험" ] && exit 0
N=$(ls $O/*.png 2>/dev/null | wc -l); W=$((E - S + 1))
if [ "$N" -ge "$W" ]; then
  G=$V/조각/${P}_$NN; mkdir -p $G
  ffmpeg -y -loglevel error -framerate 24 -start_number $S -i $O/%04d.png -c:v libx264 -preset slow -crf 14 -pix_fmt yuv420p $G/조각.mp4
  git add -f $G/조각.mp4 && git commit -q -m "물결자진모리 영상 조각 ${P}_$NN (장 $S~$E)"
  echo "조각 $NN 완료 $N장"
else
  echo "조각 $NN 덜 찍힘 $N/$W"
fi
