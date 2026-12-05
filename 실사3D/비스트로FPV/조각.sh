#!/bin/bash
# 비스트로 FPV 드론 영상의 조각 하나(168장)를 준비부터 조각 영상까지 한 번에. 쓰는 법: bash 실사3D/비스트로FPV/조각.sh 03   (멈췄으면 같은 명령을 다시 — 찍은 장은 건너뜀)
set -e; cd "$(dirname "$0")/../.."; NN=$1; N=$((10#$NN)); F0=$(((N-1)*168)); F1=$((F0+167)); D=/tmp/조각$NN; mkdir -p $D
[ -x .bpy_venv/bin/python ] || (python3.11 -m venv .bpy_venv && .bpy_venv/bin/pip -q install bpy)
[ -f models/bistro/Bistro_외부.blend ] || .bpy_venv/bin/python -I 실사3D/비스트로_준비.py
echo "조각 $NN: 장 $F0~$F1"
.bpy_venv/bin/python -I 실사3D/비스트로FPV/굳히기.py -- --누구 A --시작장 $F0 --끝장 $F1 --폴더 $D > $D/A.log 2>&1 &
.bpy_venv/bin/python -I 실사3D/비스트로FPV/굳히기.py -- --누구 B --시작장 $F0 --끝장 $F1 --폴더 $D > $D/B.log 2>&1 &
.bpy_venv/bin/python -I 실사3D/비스트로FPV/촬영.py -- --폴더 $D --시작장 $F0 --끝장 $F1 2>&1 | grep --line-buffered -E "촬영|찍을|rror|Trace" > $D/촬영.log
wait
[ $(ls $D/장/[0-9]*.png | wc -l) -eq 168 ] || { echo "★ 장이 168장이 아님"; exit 1; }
mkdir -p 실사3D/비스트로FPV/조각$NN
ffmpeg -y -loglevel error -framerate 24 -start_number $F0 -i $D/장/%04d.png -frames:v 168 -c:v libx264 -crf 14 -pix_fmt yuv420p 실사3D/비스트로FPV/조각$NN/조각$NN.mp4
echo "조각 $NN 끝: 실사3D/비스트로FPV/조각$NN/조각$NN.mp4"
