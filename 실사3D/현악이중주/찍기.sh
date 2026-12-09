#!/bin/bash
# 이중주 「촛불춤」 조각 N(1~8) 찍기 → 합성 → 조각 mp4 → 브랜치 duo2-cut-N 에 푸시 (세션지시.md)
# 사용: setsid nohup bash 실사3D/현악이중주/찍기.sh N > /tmp/이중주N.log 2>&1 < /dev/null & disown   (이미 찍은 장은 건너뜀 — 다시 켜면 이어짐)
N=$1; cd /home/user/youtubeshot
S=$(( (N - 1) * 110 )); E=$(( S + 109 )); [ $E -gt 873 ] && E=873; C=$(( E - S + 1 ))
D=/tmp/이중주$N; mkdir -p $D
[ -x .bpy_venv/bin/python ] || (python3.11 -m venv .bpy_venv && .bpy_venv/bin/pip -q install bpy) || exit 1
export BLENDER_USER_RESOURCES=$PWD/models/blender_user   # 표정(MPFB 얼굴 움직임)에 필요 — 새 서버면 준비.sh 로 받음
[ -d $BLENDER_USER_RESOURCES/extensions/user_default/mpfb ] && [ -d $BLENDER_USER_RESOURCES/extensions/.user/user_default/mpfb/data/targets/faceunits ] || bash 실사3D/준비.sh > $D/준비.log 2>&1 || { echo "★ 준비.sh 실패"; exit 1; }
PY=.supertonic_venv/bin/python; [ -x $PY ] || PY=python3
echo "조각 $N: 장 $S~$E ($C장) 시작 $(date +%T)"
.bpy_venv/bin/python -u -I 실사3D/현악이중주/이중주샷.py -- --누구 A --폴더 $D --시작장 $S --끝장 $E --코어 2 > $D/A.log 2>&1 &
.bpy_venv/bin/python -u -I 실사3D/현악이중주/이중주샷.py -- --누구 B --폴더 $D --시작장 $S --끝장 $E --코어 2 > $D/B.log 2>&1 &
wait
echo "찍기 끝 $(date +%T)"; tail -n 1 $D/A.log; tail -n 1 $D/B.log
grep -q "표정 건너뜀" $D/A.log $D/B.log && { echo "★ 표정이 꺼졌음(MPFB 없음) — 본 세션에 알림"; exit 1; }
$PY 실사3D/현악이중주/이중주_합성.py $D $S $E | grep -v "^합성 끝" | head -20
n=$(ls $D/장 2>/dev/null | wc -l); [ $n -lt $C ] && { echo "★ 합성된 장 $n/$C — 다시 켜서 이어 찍기"; exit 1; }
mkdir -p 실사3D/현악이중주/조각$N
ffmpeg -y -loglevel error -framerate 24 -start_number $S -i $D/장/%04d.png -frames:v $C -c:v libx264 -crf 16 -pix_fmt yuv420p 실사3D/현악이중주/조각$N/조각$N.mp4 || exit 1
git checkout -q -B duo2-cut-$N && git add -f 실사3D/현악이중주/조각$N/조각$N.mp4 && git commit -qm "이중주 촛불춤 조각$N (장 $S~$E)" 
for i in 1 2 3 4; do git push -q -u origin duo2-cut-$N && break; sleep $((2 ** i)); done
echo "끝 조각$N $(date +%T)"
