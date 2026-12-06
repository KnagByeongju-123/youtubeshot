#!/bin/bash
# 「새벽 빛」 서재 손가락 영상 — 조각 하나를 처음부터 끝까지 (사용자 2026-12-06 '1280으로 2~3개 장면 나눠서 찍어줘. 이런 느낌의 배경')
# 사용: bash 실사3D/서재무대/영상/찍기.sh <조각번호 1~5>   (run_in_background, 시간 제한 2시간)
# 장면: 0~239장 손가락 매크로(줄 높이 옆흐름), 240~455장 줄 따라 손으로, 456~659장 손에서 물러나 서재·스테인드글라스 창
set -u
cd "$(dirname "$0")/../../.."
N=$1; S=$(( (N-1)*132 )); E=$(( N*132 )); OUT=/tmp/서재장면; D=실사3D/서재무대/영상; mkdir -p $OUT
echo "[$(date +%T)] 조각 $N: $S~$((E-1))장"
[ -x .bpy_venv/bin/python ] || { python3.11 -m venv .bpy_venv && .bpy_venv/bin/pip -q install bpy; }
C="--무대 사진 --무대사진 실사3D/서재무대/무대.png --앞소품 0 --서는거리 5.6 --인물옆 -0.5 --다리모으기 5 --왼손말기 0.8 --왼손굽힘 0.6 --부피보존 on --팔뚝비틀림 1.0 --영상 --초 27.5 --코드표 $D/코드.json --오른손 아르페지오 --크기 1280x720 --샘플 12 --역광"
need() {  # $1=시작 $2=끝(제외): 아직 png 가 없는 장
  python3 -c "
import os
print(','.join(str(i) for i in range(max($1,$S),min($2,$E)) if not os.path.exists('$OUT/f%04d.png'%i)))"; }
for try in 1 2 3; do
  L=$(need 0 240); [ -n "$L" ] && .bpy_venv/bin/python -I 실사3D/기타샷.py models/glb/여자아나운서3_고딕.glb $OUT $C --구도 손가락흐름 --장목록 $L > /tmp/서재찍기a.log 2>&1
  L=$(need 240 660); [ -n "$L" ] && .bpy_venv/bin/python -I 실사3D/기타샷.py models/glb/여자아나운서3_고딕.glb $OUT $C --구도 무대컷 --컷표 $D/컷표.json --장목록 $L > /tmp/서재찍기b.log 2>&1
  [ -z "$(need 0 660)" ] && break
done
M=$(need 0 660); [ -n "$M" ] && { echo "못 찍은 장: $M (로그 /tmp/서재찍기a.log b.log)"; exit 1; }
echo "[$(date +%T)] 찍기 끝"
ffmpeg -loglevel error -y -framerate 24 -start_number $S -i $OUT/f%04d.png -frames:v $((E-S)) -c:v libx264 -crf 15 -pix_fmt yuv420p $D/조각/$N.mp4 || exit 1
echo "조각 영상 $(ffprobe -v error -count_frames -select_streams v -show_entries stream=nb_read_frames -of csv=p=0 $D/조각/$N.mp4)장"
git add -f $D/조각/$N.mp4; git rm -q --cached $D/조각/${N}_진행중.txt 2>/dev/null; rm -f $D/조각/${N}_진행중.txt
git commit -qm "새벽 빛 서재 영상 조각 $N ($S~$((E-1))장)"
for k in 1 2 3 4; do git pull -q --rebase origin main && git push -q origin HEAD:main && { echo "메인에 푸시 완료"; exit 0; }; sleep $((k*10)); done
echo "메인 푸시 실패 — 본 세션에 알릴 것"; exit 2
