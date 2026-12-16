#!/bin/bash
# 살사 합주(4번 살사 + 7번 기타, 비스트로 밤 테라스) 컷 하나 찍기 — 사용자 2026-12-16 '18개 세션으로 나눠서 완성, 640사이즈'
#   bash 실사3D/비스트로/영상/살사/찍기.sh <조각번호>      → 실사3D/비스트로/영상/살사/조각/<번호>.mp4 (소리 없음)
#   기타 연주자(전체 장 번호, 곡 시각에 맞춤) + 춤추는 사람(컷 안에서 따로, 그림자만 받는 무대) 을 동시에 찍고 겹침.
#   이미 찍은 장은 건너뜀 → 꺼져도 같은 명령으로 이어 찍음. 그림은 /tmp/살사/<번호>/
cd "$(dirname "$0")/../../../.." || exit 1
N=$1; T=실사3D/비스트로/영상/살사; O=/tmp/살사/$N; mkdir -p $O/기타 $O/춤 $O/합
read S E M W < <(python3 -c "import json;c=json.load(open('$T/컷표.json',encoding='utf-8'))[$N-1];print(c['시작'],c['끝'],c['춤'],c['춤시작'])")
L=$((E-S)); SIZE=${SIZE:-640x360}; SAMP=${SAMP:-8}
first_missing(){ local d=$1 a=$2 b=$3 k; for ((k=a;k<b;k++)); do [ -f $d/f$(printf %04d $k).png ] || { echo $k; return; }; done; echo $b; }
G0=$(first_missing $O/기타 $S $E); D0=$(first_missing $O/춤 $S $E)
echo "조각 $N: 장 $S~$((E-1)) ($L장) 기타 $G0부터, 춤 $D0부터"
if [ $G0 -lt $E ]; then
 .bpy_venv/bin/python -I 실사3D/기타샷.py 실사3D/비스트로/영상/여자아나운서7_D219_촬영.glb $O/기타 --무대 비스트로 --조명 없음 --렘브란트빛 120 --노출 0.5 \
  --심취 1 --영상 --초 40 --코드표 $T/살사_코드.json --오른손 아르페지오 --앉기 --머리색 바이올렛 --피부세기 1.5 \
  --카메라표 $T/컷표.json --크기 $SIZE --샘플 $SAMP --시작장 $G0 --끝장 $E > $O/기타.log 2>&1 &
fi
if [ $D0 -lt $E ]; then
 .bpy_venv/bin/python -I 실사3D/야외_오르빗.py $T/여자아나운서4_B.glb $O/춤 --장소 kloofendal_overcast_puresky --무대blend models/bistro/Bistro_외부.blend \
  --무대자리 7.0,-11.6,69,0.55 --무대자리옮김 -1.9,0.35 --그림자무대 --밤 --세상빛 2.0 --등빛 70 --조명 0.15 --걷기 \
  --모션 $M --모션시작 $W --모션몸방향 --장수 $L --장밀기 $S --시작장 $((D0-S)) --카메라표 $T/컷표.json --크기 $SIZE --샘플 $SAMP > $O/춤.log 2>&1 &
fi
wait
for ((k=S;k<E;k++)); do f=f$(printf %04d $k).png
  [ -f $O/기타/$f ] || { echo "기타 $f 없음 — 로그 $O/기타.log"; exit 1; }
  [ -f $O/춤/$f ] || { echo "춤 $f 없음 — 로그 $O/춤.log"; exit 1; }
  ffmpeg -loglevel error -y -i $O/기타/$f -i $O/춤/$f -filter_complex "[0][1]overlay=format=auto" $O/합/$f
done
ffmpeg -loglevel error -y -framerate 24 -start_number $S -i $O/합/f%04d.png -frames:v $L -c:v libx264 -crf 16 -pix_fmt yuv420p $T/조각/$N.mp4
echo "완성: $T/조각/$N.mp4 ($(ffprobe -v error -count_frames -select_streams v -show_entries stream=nb_read_frames -of csv=p=0 $T/조각/$N.mp4)장)"
