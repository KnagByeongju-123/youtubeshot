#!/bin/bash
# 비스트로 「파리 왈츠」 조각 18개를 이어 붙이고 가사를 얹고 곡을 넣어 최종 영상으로 (본 세션, 2026-12-05)
# 사용: bash 실사3D/비스트로/영상/합치기.sh <곡.wav> <결과.mp4>
set -e
cd "$(dirname "$0")/../../.."
WAV="$1"; OUT="$2"; T=$(mktemp -d)
D=실사3D/비스트로/영상
for i in 1 2 3 4 5 6 7 8 9 10 11 12 13 14a 14b 15 16 17 18; do   # 14 는 느린 서버라 반으로 나눔(14a 1014~1052, 14b 1053~1091)
  f=$D/조각/$i.mp4; [ "$i" = 14a ] && [ ! -f $f ] && [ -f $D/조각/14.mp4 ] && f=$D/조각/14.mp4; [ "$i" = 14b ] && [ "$f" != "$D/조각/14b.mp4" ] && [ -f $D/조각/14.mp4 ] && [ ! -f $D/조각/14a.mp4 ] && continue
  [ -f $f ] || { echo "조각 $i 없음"; exit 1; }; echo "file '$PWD/$f'" >> $T/목록.txt; done
ffmpeg -v error -y -f concat -safe 0 -i $T/목록.txt -c copy $T/이음.mp4
n=$(ffprobe -v error -count_frames -select_streams v:0 -show_entries stream=nb_read_frames -of csv=p=0 $T/이음.mp4); echo "이은 장 수 $n (1404 이어야 함)"
mkdir -p $T/장 $T/가사
ffmpeg -v error -y -i $T/이음.mp4 -start_number 0 $T/장/f%04d.png
.supertonic_venv/bin/python 실사3D/가사넣기.py $T/장 실사3D/비스트로/파리왈츠_가사.json $T/가사 --코드표 $D/파리왈츠_코드.json
ffmpeg -v error -y -framerate 24 -start_number 0 -i $T/가사/f%04d.png -i "$WAV" -c:v libx264 -crf 17 -preset slow -pix_fmt yuv420p -c:a aac -b:a 192k -shortest "$OUT"
rm -rf $T; echo "완성 → $OUT"
