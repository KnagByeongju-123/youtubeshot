#!/bin/bash
# 「꽃밭 소풍」 4번 컷(오른손 매크로 12~16초) 다시 찍기 — 12~15초 아르페지오 (사용자 2026-12-07 '12~15초 사이에는 아르페지오 주법으로')
# 사용: bash 실사3D/꽃밭돔/영상/찍기_아르.sh <조각 1~4>   (288~383장을 24장씩 넷으로, run_in_background 로)
# 결과: 실사3D/꽃밭돔/영상/조각/4아/<조각>.mp4 를 메인에 푸시
set -u
cd "$(dirname "$0")/../../.."
K=$1; P=24; S=$(( 288 + (K-1)*P )); E=$(( S+P )); OUT=/tmp/장면; D=실사3D/꽃밭돔/영상; mkdir -p $OUT
echo "[$(date +%T)] 4번 컷 조각 $K: $S~$((E-1))장"
[ -x .bpy_venv/bin/python ] || { python3.11 -m venv .bpy_venv && .bpy_venv/bin/pip -q install bpy; }
C="$(cat $D/공통옵션.txt) --크기 960x540 --샘플 16 --아르구간 12,15"
need() { python3 -c "
import os; print(','.join(str(i) for i in range($S,$E) if not os.path.exists('$OUT/f%04d.png'%i)))"; }
for try in 1 2 3; do
  L=$(need); [ -z "$L" ] && break
  BLENDER_USER_RESOURCES=$PWD/models/blender_user .bpy_venv/bin/python -I 실사3D/기타샷.py models/glb/여자아나운서7.glb $OUT $C --장목록 $L > /tmp/찍기.log 2>&1
done
M=$(need); [ -n "$M" ] && { echo "못 찍은 장: $M (로그 /tmp/찍기.log)"; exit 1; }
mkdir -p $D/조각/4아
ffmpeg -loglevel error -y -framerate 24 -start_number $S -i $OUT/f%04d.png -frames:v $P -c:v libx264 -crf 16 -pix_fmt yuv420p $D/조각/4아/$K.mp4 || exit 1
echo "조각 영상 $(ffprobe -v error -count_frames -select_streams v -show_entries stream=nb_read_frames -of csv=p=0 $D/조각/4아/$K.mp4)장"
git add -f $D/조각/4아/$K.mp4; git commit -qm "꽃밭 소풍 4번 컷 아르페지오 조각 $K ($S~$((E-1))장)"
for k in 1 2 3 4; do git pull -q --rebase origin main && git push -q origin HEAD:main && { echo "메인에 푸시 완료"; exit 0; }; sleep $((k*10)); done
echo "메인 푸시 실패"; exit 2
