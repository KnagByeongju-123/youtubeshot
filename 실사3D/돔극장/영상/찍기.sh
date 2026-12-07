#!/bin/bash
# 돔 극장 「금빛 왈츠」 10번 바이올린 영상 — 조각 하나 (사용자 2026-12-06 '좋아 그렇게 촬영 시작해줘 세션 10개')
# 사용: bash 실사3D/돔극장/영상/찍기.sh <조각번호 1~10>
# 하는 일: 블렌더 준비(없으면) → 맡은 장 중 없는 장만 찍기(다시 돌리면 이어서) → 조각 mp4 → 메인에 푸시
set -u
cd "$(dirname "$0")/../../.."
N=$1; NF=624; P=63; S=$(( (N-1)*P )); E=$(( N*P )); [ $E -gt $NF ] && E=$NF; OUT=/tmp/돔장면; D=실사3D/돔극장/영상
echo "[$(date +%T)] 조각 $N: $S~$((E-1))장"
[ -x .bpy_venv/bin/python ] || { python3.11 -m venv .bpy_venv && .bpy_venv/bin/pip -q install bpy; }
export BLENDER_USER_RESOURCES=$PWD/models/blender_user
need() { python3 -c "
import os; print(sum(1 for i in range($S,$E) if not os.path.exists('$OUT/장/%04d.png'%i)))"; }
for try in 1 2 3; do
  [ "$(need)" = "0" ] && break
  .bpy_venv/bin/python -I 실사3D/바이올린_오르빗샷.py -- 실사3D/바이올린합주/자세10.blend 실사3D/돔극장/극장돔.jpg $OUT \
    --무대 돔극장 --모델 여자아나운서10 --얼굴방위 0 --컷 $D/컷.json --활 $D/활.json --초 26 --크기 960x540 --샘플 24 --활중심 0.25 --손목굴림비 60 --팔꿈치돌림 -55 --머리윤기 1.0 \
    --시작장 $S --끝장 $((E-1)) > /tmp/돔찍기.log 2>&1
done
M=$(need); [ "$M" != "0" ] && { echo "못 찍은 장 $M 개 (로그 /tmp/돔찍기.log)"; exit 1; }
echo "[$(date +%T)] 찍기 끝"
mkdir -p $D/조각
ffmpeg -loglevel error -y -framerate 24 -start_number $S -i $OUT/장/%04d.png -frames:v $((E-S)) -c:v libx264 -crf 16 -pix_fmt yuv420p $D/조각/$N.mp4 || exit 1
echo "조각 영상 $(ffprobe -v error -count_frames -select_streams v -show_entries stream=nb_read_frames -of csv=p=0 $D/조각/$N.mp4)장 (기대 $((E-S)))"
git add -f $D/조각/$N.mp4; git commit -qm "돔 극장 금빛 왈츠 영상 조각 $N ($S~$((E-1))장)"
for k in 1 2 3 4; do git pull -q --rebase origin main && git push -q origin HEAD:main && { echo "메인에 푸시 완료"; exit 0; }; sleep $((k*10)); done
echo "메인 푸시 실패 — 작업 브랜치에 올리고 본 세션에 알릴 것"; exit 2
