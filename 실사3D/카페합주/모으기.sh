#!/bin/bash
# 19개 조각(결과 브랜치 claude/cafe-duo-NN)을 모아 두 사람을 합치고 곡을 넣어 완성 (본 세션이 씀)
# 사용: bash 실사3D/카페합주/모으기.sh <작업폴더>
set -e; W=${1:-out/카페모음}; mkdir -p $W/A $W/B $W/합침
cd "$(git rev-parse --show-toplevel)"
for n in $(seq -w 1 19); do
  git fetch -q origin claude/cafe-duo-$n
  P=실사3D/카페합주/조각/$n; who=$(grep "^| $n |" 실사3D/카페합주/분업.md | awk -F'|' '{print $3}' | tr -d ' ')
  S=$(grep "^| $n |" 실사3D/카페합주/분업.md | awk -F'|' '{print $4}' | tr -d ' ')
  git show FETCH_HEAD:$P/조각.mp4 > $W/$n.mp4; git show FETCH_HEAD:$P/가림판.mp4 > $W/${n}_m.mp4
  ffmpeg -y -loglevel error -i $W/$n.mp4 -start_number $S $W/$who/f%04d.png
  ffmpeg -y -loglevel error -i $W/${n}_m.mp4 -start_number $S -pix_fmt gray $W/$who/m%04d.png
  echo "조각 $n ($who, 첫 장 $S) 풀어 놓음"
done
.supertonic_venv/bin/python 실사3D/두사람합치기.py $W/B $W/A $W/합침 --안개 0.02
.supertonic_venv/bin/python 실사3D/앤틱이중주.py 1 $W/곡1.wav
ffmpeg -y -loglevel error -framerate 24 -i $W/합침/f%04d.png -i $W/곡1.wav -c:v libx264 -preset slow -crf 18 -pix_fmt yuv420p -c:a aac -b:a 192k -shortest $W/카페합주_영상.mp4
echo "완성: $W/카페합주_영상.mp4"
