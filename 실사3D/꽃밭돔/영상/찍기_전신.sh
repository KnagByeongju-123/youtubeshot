#!/bin/bash
# 「꽃밭 소풍」 봄→가을 다시 찍기 — 조각 하나를 처음부터 끝까지 (사용자 2026-12-07 '영상으로 만들어줘, 10개 세션, 벌 시점 샷 추가')
# 사용: bash 실사3D/꽃밭돔/영상/찍기.sh <조각번호 1~4> (12~16초 전신 샷 다시 찍기, 사용자 2026-12-07)   (run_in_background 로 한 번에)
# 하는 일: 블렌더 준비(없으면) → 맡은 96장 중 아직 없는 장만 찍기(끊겨도 다시 돌리면 이어서) → 조각 mp4 → 메인에 푸시
set -u
cd "$(dirname "$0")/../../.."
N=$1; P=24; S=$(( 288+(N-1)*P )); E=$(( S+P )); OUT=/tmp/장면전신; D=실사3D/꽃밭돔/영상; mkdir -p $OUT
echo "[$(date +%T)] 조각 $N: $S~$((E-1))장"
[ -x .bpy_venv/bin/python ] || { python3.11 -m venv .bpy_venv && .bpy_venv/bin/pip -q install bpy; }
C="$(cat $D/공통옵션_가을.txt) --크기 960x540 --샘플 16"
need() { python3 -c "
import os; print(','.join(str(i) for i in range($S,$E) if not os.path.exists('$OUT/f%04d.png'%i)))"; }
for try in 1 2 3; do
  L=$(need); [ -z "$L" ] && break
  BLENDER_USER_RESOURCES=$PWD/models/blender_user .bpy_venv/bin/python -I 실사3D/기타샷.py models/glb/여자아나운서7.glb $OUT $C --장목록 $L > /tmp/찍기가을.log 2>&1
done
M=$(need); [ -n "$M" ] && { echo "못 찍은 장: $M (로그 /tmp/찍기가을.log)"; exit 1; }
echo "[$(date +%T)] 찍기 끝 $(ls $OUT/f*.png | wc -l)장"
mkdir -p $D/조각전신
ffmpeg -loglevel error -y -framerate 24 -start_number $S -i $OUT/f%04d.png -frames:v $P -c:v libx264 -crf 16 -pix_fmt yuv420p $D/조각전신/$N.mp4 || exit 1
echo "조각 영상 $(ffprobe -v error -count_frames -select_streams v -show_entries stream=nb_read_frames -of csv=p=0 $D/조각전신/$N.mp4)장"
git add -f $D/조각전신/$N.mp4; git rm -q --cached $D/조각전신/${N}_진행중.txt 2>/dev/null; rm -f $D/조각전신/${N}_진행중.txt
git commit -qm "꽃밭 소풍 전신 조각 $N ($S~$((E-1))장)"
for k in 1 2 3 4; do git pull -q --rebase origin main && git push -q origin HEAD:main && { echo "메인에 푸시 완료"; exit 0; }; sleep $((k*10)); done
echo "메인 푸시 실패 — 작업 브랜치에 올리고 본 세션에 알릴 것"; exit 2
