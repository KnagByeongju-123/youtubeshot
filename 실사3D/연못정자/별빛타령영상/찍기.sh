#!/bin/bash
# 별빛타령 클립 조각 찍기: bash 실사3D/연못정자/별빛타령영상/찍기.sh <클립> <조각 두 자리> <첫 장> <마지막 장>
# 연못 쪽 난간에 걸터앉음(마루 한쪽 끝)·빨간 러플 드레스·바람 머리·허리 흔들기·기본 손 크기. 이미 찍은 장은 건너뜀. 다 찍으면 조각 mp4 커밋까지.
C=$1; NN=$2; S=$3; E=$4; cd "$(git rev-parse --show-toplevel)"
export BLENDER_USER_RESOURCES=$PWD/models/blender_user
V=실사3D/연못정자/연주영상
mkdir -p out/c${C}_$NN
.bpy_venv/bin/python -I 실사3D/연못정자_인물샷.py -- 실사3D/부용정/자세2번_빨강드레스.blend out/c${C}_$NN --마루자리 1.0,0 --걸터앉기 \
  --모델 여자아나운서2 --머리흡수 0.10,0.28,0.06 --머리밑색 0.35,0.25,0.42 \
  --피부그림 등장인물/동양여성_MakeHuman/피부/여자모델2번_피부_선홍립.png --미소 0.15 --허리 3.0 --흔들 2.0 \
  --영상 $V/별빛타령_컷.json --활 $V/별빛타령_활.json --초 41.3 --샘플 24 --크기 960x540 \
  --시작장 $S --끝장 $E
N=$(ls out/c${C}_$NN/*.png 2>/dev/null | wc -l); W=$((E - S + 1))
if [ "$N" -ge "$W" ]; then
  G=실사3D/연못정자/별빛타령영상/클립$C/조각$NN; mkdir -p $G
  ffmpeg -y -loglevel error -framerate 24 -start_number $S -i out/c${C}_$NN/%04d.png -c:v libx264 -preset slow -crf 14 -pix_fmt yuv420p $G/조각.mp4
  git add -f $G/조각.mp4 && git commit -q -m "별빛타령 클립$C 조각 $NN (장 $S~$E)"
  echo "조각 $NN 완료 $N장"
else
  echo "조각 $NN 덜 찍힘 $N/$W"
fi
