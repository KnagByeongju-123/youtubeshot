#!/bin/bash
# 가을 숲 기타 연주 영상 나눠 찍기 (사용자 2026-12-01 '영상을 만들어줘, 촬영기법은 영화 느낌'): 4번이 가을 숲길에서 와인 버스트 기타로 「샹송 대학가요」(직접 지은 곡)를 연주
#   마이크·립싱크 없음, 영화식 카메라 50mm f1.8(기본), 가을 조명(얼굴 빛 낮춤), 바람에 날리는 낙엽, 오른손 아르페지오(손가락 연주 곡), 코드표 = 곡의 화음 기록
#   82초(1968장) = 16조각 × 123장
# 사용: bash 실사3D/가을기타/조각찍기.sh <조각번호 1~16> [결과폴더=/tmp/가을]   → 실사3D/가을기타/조각/<번호>.mp4
set -e
N=$1; T=${2:-/tmp/가을}/$N; mkdir -p $T; D=실사3D/가을기타
[ "$N" -ge 1 ] && [ "$N" -le 16 ] || { echo "조각 번호는 1~16"; exit 1; }
S=$(( (N - 1) * 123 )); E=$(( S + 123 )); [ -n "$LIMIT" ] && E=$(( S + LIMIT ))
xvfb-run -a .bpy_venv/bin/python -I 실사3D/기타샷.py models/glb/여자아나운서4.glb $T/s --의상 5 --가을 autumn_crossing --배경폴더 $D/배경 --조명 가을 \
  --영상 --코드표 실사3D/샹송대학가요/코드.json --곡길이 82 --초 82 --오른손 아르페지오 --크기 960x540 --샘플 16 --장목록 $(seq -s, $S $((E - 1))) > $T/log.txt 2>&1
mkdir -p $D/조각
ffmpeg -y -loglevel error -framerate 24 -start_number $S -i "$T/s/f%04d.png" -frames:v $((E - S)) -c:v libx264 -crf 17 -pix_fmt yuv420p $D/조각/$N.mp4
echo "조각 $N 완료: $((E - S))장 → $D/조각/$N.mp4"
