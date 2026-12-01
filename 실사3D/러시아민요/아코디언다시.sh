#!/bin/bash
# 아코디언 장면만 다시 찍기 (사용자 2026-12-01: 검은 건반을 바람통 쪽으로 고친 뒤 '아코디언 장면만 다시 찍어서 바꿔줘') — 18일감
#   일감 1~12 = 두 사람 장면 조각(1 2 4 5 7 8 10 11 13 14 16 18): 1번(아코디언)만 다시 찍어 예전 조각(브랜치 ru3-piece-NN 의 mp4) 위에 덮어씀
#   일감 13~18 = 1번 혼자 장면 조각 3·9·15 를 반씩(앞/뒤) 다시 찍음
# 사용: bash 실사3D/러시아민요/아코디언다시.sh <일감 1~18> [결과폴더=/tmp/아코]   → 실사3D/러시아민요/조각2/<일감>.mp4
set -e
J=$1; T=${2:-/tmp/아코}/$J; mkdir -p $T; D=실사3D/러시아민요
GS="xvfb-run -a .bpy_venv/bin/python -I 실사3D/기타샷.py"
eval "$(grep -E '^(BG|COM|CAM|G1|P1)=' $D/조각찍기.sh)"
eval "$(grep -E '^SEG=' $D/조각찍기.sh)"
DUO=(x 1 2 4 5 7 8 10 11 13 14 16 18); SOLO=(x 3 3 9 9 15 15)
mkdir -p $D/조각2
if [ "$J" -le 12 ]; then
  N=${DUO[$J]}; read S E WHO MODE <<< "${SEG[$N]}"; [ -n "$LIMIT" ] && E=$(($S + $LIMIT))
  git fetch -q origin ru3-piece-$(printf %02d $N); git show "FETCH_HEAD:$D/조각/$N.mp4" > $T/old.mp4
  $GS $G1 $T/b $P1 $COM $CAM --카메라옆 -0.55 --장목록 $(seq -s, $S $(($E - 1))) > $T/lb.txt 2>&1
  .supertonic_venv/bin/python $D/덮어쓰기.py $T/old.mp4 $S $T/b $T/out
  IN="$T/out/f%04d.png"
else
  K=$(($J - 12)); N=${SOLO[$K]}; read S0 E0 WHO MODE <<< "${SEG[$N]}"; H=$(( (E0 - S0) / 2 ))
  if [ $((K % 2)) -eq 1 ]; then S=$S0; E=$(($S0 + $H)); else S=$(($S0 + $H)); E=$E0; fi; [ -n "$LIMIT" ] && E=$(($S + $LIMIT))
  $GS $G1 $T/s $P1 $COM --구도 $MODE --막늘림 4 --장목록 $(seq -s, $S $(($E - 1))) > $T/ls.txt 2>&1
  IN="$T/s/f%04d.png"
fi
ffmpeg -y -loglevel error -framerate 24 -start_number $S -i "$IN" -frames:v $(($E - $S)) -c:v libx264 -crf 17 -pix_fmt yuv420p $D/조각2/$J.mp4
echo "일감 $J 완료: $(($E - $S))장 ($S~$(($E - 1))) → $D/조각2/$J.mp4"
