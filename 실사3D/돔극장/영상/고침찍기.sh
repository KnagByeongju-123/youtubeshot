#!/bin/bash
# 오른손 고친 판(가슴에 안 묻히게 --활중심 0.25, 손목 꺾임 줄이기 --손목굴림비 60 --팔꿈치돌림 -55, 머리 윤기 --머리윤기 1.0 — 사용자 2026-12-07)으로 전체 624장 다시 찍기 — 10조각
# 사용: bash 실사3D/돔극장/영상/고침찍기.sh <조각번호 1~10>  → 조각3/<번호>.mp4 를 메인에 푸시
set -u
cd "$(dirname "$0")/../../.."
N=$1; A=0; B=624; P=$(( (B-A+9)/10 )); S=$(( A+(N-1)*P )); E=$(( S+P )); [ $E -gt $B ] && E=$B; OUT=/tmp/돔고침3; D=실사3D/돔극장/영상
echo "[$(date +%T)] 고침 조각 $N: $S~$((E-1))장"
[ -x .bpy_venv/bin/python ] || { python3.11 -m venv .bpy_venv && .bpy_venv/bin/pip -q install bpy; }
export BLENDER_USER_RESOURCES=$PWD/models/blender_user
need() { python3 -c "
import os; print(sum(1 for i in range($S,$E) if not os.path.exists('$OUT/장/%04d.png'%i)))"; }
for try in 1 2 3; do
  [ "$(need)" = "0" ] && break
  .bpy_venv/bin/python -I 실사3D/바이올린_오르빗샷.py -- 실사3D/바이올린합주/자세10.blend 실사3D/돔극장/극장돔.jpg $OUT \
    --무대 돔극장 --모델 여자아나운서10 --얼굴방위 0 --컷 $D/컷.json --활 $D/활.json --초 26 --크기 960x540 --샘플 24 --활중심 0.25 --손목굴림비 60 --팔꿈치돌림 -55 --머리윤기 1.0 \
    --시작장 $S --끝장 $((E-1)) > /tmp/돔고침3.log 2>&1
done
M=$(need); [ "$M" != "0" ] && { echo "못 찍은 장 $M 개 (로그 /tmp/돔고침3.log)"; exit 1; }
mkdir -p $D/조각3
ffmpeg -loglevel error -y -framerate 24 -start_number $S -i $OUT/장/%04d.png -frames:v $((E-S)) -c:v libx264 -crf 16 -pix_fmt yuv420p $D/조각3/$N.mp4 || exit 1
echo "조각 영상 $(ffprobe -v error -count_frames -select_streams v -show_entries stream=nb_read_frames -of csv=p=0 $D/조각3/$N.mp4)장 (기대 $((E-S)))"
git add -f $D/조각3/$N.mp4; git commit -qm "돔 극장 금빛 왈츠 손 고침 조각 $N ($S~$((E-1))장)"
for k in 1 2 3 4; do git pull -q --rebase origin main && git push -q origin HEAD:main && { echo "메인에 푸시 완료"; exit 0; }; sleep $((k*10)); done
echo "메인 푸시 실패 — 작업 브랜치에 올리고 본 세션에 알릴 것"; exit 2
