#!/bin/bash
# 다른 클라우드 세션에서 조각 몇 개를 찍어 브랜치에 올림 (사용자 2026-11-28 '여러 세션에서 나눠서')
# 사용: bash 연재/성희롱예방교육/조각_세션.sh <올릴브랜치> <조각번호> [<조각번호> ...]   (저장소 맨 위에서)
set -e
cd "$(dirname "$0")/../.."
BR=$1; shift
command -v ffmpeg >/dev/null && command -v xvfb-run >/dev/null && [ -f /usr/share/fonts/truetype/nanum/NanumBarunGothicBold.ttf ] || \
  (apt-get update -qq && apt-get install -y -qq ffmpeg xvfb fonts-nanum >/dev/null)
if [ ! -x .bpy_venv/bin/python ]; then python3.11 -m venv .bpy_venv; fi
.bpy_venv/bin/python -c "import bpy, numpy, PIL, cv2" 2>/dev/null || .bpy_venv/bin/pip -q install bpy "numpy<2" pillow "opencv-python-headless<4.11"
PY=python3; $PY -c "import PIL" 2>/dev/null || PY=.bpy_venv/bin/python
NP=$(( $(nproc) / 2 )); [ $NP -lt 1 ] && NP=1; [ $NP -gt 4 ] && NP=4
for p in "$@"; do
  env 나누기=$NP $PY 연재/성희롱예방교육/제작.py 찍기 $p
  f=$(printf "연재/성희롱예방교육/_조각/조각_%02d.mp4" $p)
  git add -f "$f" && git commit -qm "성희롱 예방교육 조각 $p v11" && git push -q origin HEAD:refs/heads/$BR || \
    (sleep 5; git pull -q --no-edit origin $BR || true; git push -q origin HEAD:refs/heads/$BR)
  echo "조각 $p 올림 → $BR"
done
