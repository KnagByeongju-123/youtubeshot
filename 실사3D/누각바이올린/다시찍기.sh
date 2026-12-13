#!/bin/bash
# 구름 바다를 넣은 무대로 드론 컷만 다시 찍기 (2026-12-13 본 세션 검수: 높이 뜬 드론에서 터 원판 아래 받침이 보였음)
# 사용: bash 실사3D/누각바이올린/다시찍기.sh <시작장> <끝장>   → 조각/다시_<시작장>.mp4 → 메인 푸시
set -u
cd "$(dirname "$0")/../.."
R=$PWD; S=$1; E=$2; D=실사3D/누각바이올린; OUT=/tmp/누각바이올린_다시; mkdir -p $OUT
echo "[$(date +%T)] 다시 찍기 $S~${E}장"
swapon --show | grep -q swapfile || { fallocate -l 8G /home/user/swapfile && chmod 600 /home/user/swapfile && mkswap -q /home/user/swapfile && swapon /home/user/swapfile; }
[ -x .bpy_venv/bin/python ] || { python3.11 -m venv .bpy_venv && .bpy_venv/bin/pip -q install bpy==5.0.1 pillow; }
export BLENDER_USER_RESOURCES=$R/models/blender_user
[ -d models/blender_user/extensions/user_default/mpfb ] || bash 실사3D/준비.sh
PB=실사3D/바이올린합주/자세12_납매.blend
C="--무대 누각 --모델 여자아나운서12 --얼굴방위 0 --조명 숲 --채움 0 --얼굴주광 30 --주광각 70 --주광높이 30 --노출 0 --컷 실사3D/누각/바이올린컷.json --활 실사3D/누각/아리랑서정_활.json --초 25 --크기 960x540 --샘플 12"
for try in 1 2 3; do
  .bpy_venv/bin/python -I 실사3D/바이올린_오르빗샷.py -- $PB 없음 $OUT $C --시작장 $S --끝장 $E > /tmp/다시찍기.log 2>&1
  grep -q "표정 켬" /tmp/다시찍기.log || { echo "표정 건너뜀 — 멈춤"; exit 3; }
  M=$(python3 -c "import os; print(','.join(str(i) for i in range($S,$E+1) if not os.path.exists('$OUT/장/%04d.png'%i)))"); [ -z "$M" ] && break
done
[ -n "$M" ] && { echo "못 찍은 장: $M"; exit 1; }
ffmpeg -loglevel error -y -framerate 24 -start_number $S -i $OUT/장/%04d.png -frames:v $((E-S+1)) -vf noise=alls=3:allf=t -c:v libx264 -crf 18 -pix_fmt yuv420p $D/조각/다시_$S.mp4 || exit 1
echo "[$(date +%T)] 다시 찍기 끝"
git add -f $D/조각/다시_$S.mp4; git commit -qm "누각 바이올린 드론 컷 다시 찍기 ($S~${E}장, 구름 바다)"
for k in 1 2 3 4; do git pull -q --rebase origin main && git push -q origin HEAD:main && { echo "메인에 푸시 완료"; exit 0; }; sleep $((k*10)); done
echo "메인 푸시 실패"; exit 2
