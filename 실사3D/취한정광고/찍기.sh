#!/bin/bash
# 「취한정 바위산 바이올린 — 광고판 강산자진모리」 영상 조각 하나를 처음부터 끝까지 (사용자 2026-12-13 '촬영 컷 구성 짜서 영상을 제작해줘')
# 사용: bash 실사3D/취한정광고/찍기.sh <조각번호 1~4>   (setsid nohup 으로 띄움 — 지시.md)
# 하는 일: 스왑 → 블렌더(bpy) → MPFB 준비(표정) → 맡은 장 중 없는 장만 찍기(끊겨도 다시 돌리면 이어서) → 조각 mp4 → 메인 푸시
set -u
cd "$(dirname "$0")/../.."
R=$PWD; N=$1; NF=468; K=4; P=$(( (NF + K - 1) / K )); S=$(( (N-1)*P )); E=$(( N*P < NF ? N*P : NF )); E=$((E-1))
D=실사3D/취한정광고; OUT=/tmp/취한정광고; mkdir -p $OUT/장
echo "[$(date +%T)] 조각 $N: $S~${E}장"
swapon --show | grep -q swapfile || { fallocate -l 8G /home/user/swapfile && chmod 600 /home/user/swapfile && mkswap -q /home/user/swapfile && swapon /home/user/swapfile; echo "스왑 켬"; }
[ -x .bpy_venv/bin/python ] || { python3.11 -m venv .bpy_venv && .bpy_venv/bin/pip -q install bpy==5.0.1 pillow; }
export BLENDER_USER_RESOURCES=$R/models/blender_user
[ -d models/blender_user/extensions/user_default/mpfb ] || bash 실사3D/준비.sh
C="--모델 여자아나운서12 --무대blend 실사3D/누각/취한정_가벼움.blend --무대자리 0,0 --무대천장 1.5 --바람 0.05,0.012 --배경사진 실사3D/누각/배경_바위산.jpg --하늘 흐림 --활 $D/활.json --연주시각 0.0 --컷 $D/컷.json --장폴더 $OUT/장 --샘플 24 --크기 960x540"
for try in 1 2 3; do
  echo "[$(date +%T)] 찍기 $try"
  .bpy_venv/bin/python -I 실사3D/부용정샷.py -- 실사3D/부용정/자세12번.blend $OUT/s $C --시작장 $S --끝장 $E > /tmp/찍기.log 2>&1
  grep -q "표정 켬" /tmp/찍기.log || { echo "표정 건너뜀 — 멈춤 (bash 실사3D/준비.sh 필요)"; exit 3; }
  M=$(python3 -c "import os; print(','.join(str(i) for i in range($S,$E+1) if not os.path.exists('$OUT/장/%04d.png'%i)))"); [ -z "$M" ] && break
done
[ -n "$M" ] && { echo "못 찍은 장: $M (로그 /tmp/찍기.log)"; exit 1; }
echo "[$(date +%T)] 찍기 끝"
mkdir -p $D/조각
ffmpeg -loglevel error -y -framerate 24 -start_number $S -i $OUT/장/%04d.png -frames:v $((E-S+1)) -vf noise=alls=3:allf=t -c:v libx264 -crf 18 -pix_fmt yuv420p $D/조각/$N.mp4 || exit 1
echo "조각 영상 $(ffprobe -v error -count_frames -select_streams v -show_entries stream=nb_read_frames -of csv=p=0 $D/조각/$N.mp4)장"
git add -f $D/조각/$N.mp4; git rm -q --cached $D/조각/${N}_진행중.txt 2>/dev/null; rm -f $D/조각/${N}_진행중.txt
git commit -qm "취한정 광고 영상 조각 $N ($S~${E}장)"
for k in 1 2 3 4; do git pull -q --rebase origin main && git push -q origin HEAD:main && { echo "메인에 푸시 완료"; exit 0; }; sleep $((k*10)); done
echo "메인 푸시 실패 — 작업 브랜치에 올리고 본 세션에 알릴 것"; exit 2
