#!/bin/bash
# 남은 장을 여러 세션이 나눠 찍기 (조각 3이 늦어져서 2026-12-06)
# 사용: bash 실사3D/무대1/영상/도움찍기.sh <시작장> <끝장> [mp4시작장]
#   <시작장>~<끝장> 을 /tmp/장면 에 찍고(이미 있는 장은 건너뜀), mp4시작장~끝장 을 조각/3_<mp4시작장>.mp4 로 만들어 메인에 푸시
set -u
cd "$(dirname "$0")/../../.."
A=$1; B=$2; M=${3:-$A}; OUT=/tmp/장면; D=실사3D/무대1/영상; mkdir -p $OUT $D/조각
[ -x .bpy_venv/bin/python ] || { python3.11 -m venv .bpy_venv && .bpy_venv/bin/pip -q install bpy; }
C="$(cat $D/공통옵션.txt) --크기 1024x576 --샘플 16"
need() { python3 -c "
import os; print(','.join(str(i) for i in range($A,$B+1) if not os.path.exists('$OUT/f%04d.png'%i)))"; }
echo "[$(date +%T)] $A~$B 찍기"
for try in 1 2 3; do
  L=$(need); [ -z "$L" ] && break
  BLENDER_USER_RESOURCES=$PWD/models/blender_user .bpy_venv/bin/python -I 실사3D/기타샷.py models/glb/여자아나운서2_D2-19.glb $OUT $C --장목록 $L > /tmp/도움찍기.log 2>&1
done
L=$(need); [ -n "$L" ] && { echo "못 찍은 장: $L (로그 /tmp/도움찍기.log)"; exit 1; }
P=$((B - M + 1))
ffmpeg -loglevel error -y -framerate 24 -start_number $M -i $OUT/f%04d.png -frames:v $P -c:v libx264 -crf 16 -pix_fmt yuv420p $D/조각/3_$M.mp4 || exit 1
echo "[$(date +%T)] 조각/3_$M.mp4 $(ffprobe -v error -count_frames -select_streams v -show_entries stream=nb_read_frames -of csv=p=0 $D/조각/3_$M.mp4)장 (기대 $P)"
git add -f $D/조각/3_$M.mp4; git commit -qm "무대1 영상 조각 3 일부 ($M~$B장)"
for k in 1 2 3 4; do git pull -q --rebase origin main && git push -q origin HEAD:main && { echo "메인에 푸시 완료"; exit 0; }; sleep $((k*10)); done
echo "메인 푸시 실패"; exit 2
