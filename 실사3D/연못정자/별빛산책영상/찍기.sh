#!/bin/bash
# 별빛산책 영상 조각 찍기: bash 실사3D/연못정자/별빛산책영상/찍기.sh <조각번호 두 자리> <첫 장> <마지막 장>
# 손크기 0.8,0.75 는 이 영상만(이미 찍은 조각과 맞춤, 다음 영상부터는 기본 크기 — 사용자 2026-12-12)
# 이미 찍은 장은 건너뜀(다시 켜도 이어짐). 다 찍으면 조각 mp4 를 만들어 커밋까지.
NN=$1; S=$2; E=$3; cd "$(git rev-parse --show-toplevel)"
export BLENDER_USER_RESOURCES=$PWD/models/blender_user
V=실사3D/연못정자/연주영상
mkdir -p out/$NN
.bpy_venv/bin/python -I 실사3D/연못정자_인물샷.py -- 실사3D/부용정/자세2번_흰드레스.blend out/$NN \
  --모델 여자아나운서2 --자리 지붕 --머리흡수 0.10,0.28,0.06 --머리밑색 0.35,0.25,0.42 \
  --옷색 0.85,0.62,0.28,0.7 --옷광택 0.28 --피부그림 등장인물/동양여성_MakeHuman/피부/여자모델2번_피부_선홍립.png \
  --미소 0.15 --뜬머리 무중력 --뜬세기 0.8 --손크기 0.8,0.75 \
  --영상 $V/별빛산책_컷.json --활 $V/별빛산책_활.json --초 38 --샘플 24 --크기 960x540 \
  --시작장 $S --끝장 $E
N=$(ls out/$NN/*.png 2>/dev/null | wc -l); W=$((E - S + 1))
if [ "$N" -ge "$W" ]; then
  mkdir -p 실사3D/연못정자/별빛산책영상/조각/$NN
  ffmpeg -y -loglevel error -framerate 24 -start_number $S -i out/$NN/%04d.png -c:v libx264 -preset slow -crf 14 -pix_fmt yuv420p 실사3D/연못정자/별빛산책영상/조각/$NN/조각.mp4
  git add -f 실사3D/연못정자/별빛산책영상/조각/$NN/조각.mp4 && git commit -q -m "별빛산책 영상 조각 $NN (장 $S~$E)"
  echo "조각 $NN 완료 $N장"
else
  echo "조각 $NN 덜 찍힘 $N/$W"
fi
