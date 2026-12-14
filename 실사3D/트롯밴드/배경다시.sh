#!/bin/bash
# 무대 사진을 바꾼 뒤(2026-12-14 오른쪽 카메라 크레인 지움) 빈 무대만 다시 찍고 다시 합침 — 연주자 층은 그대로 씀
# 사용(저장소 맨 위, 찍기.sh 로 이미 찍은 세션): bash 실사3D/트롯밴드/배경다시.sh <시작장> <끝장>
set -e
cd "$(dirname "$0")/../.."
S=$1; E=$2; D=실사3D/트롯밴드; O=output/트롯밴드/층; S4=$(printf %04d $S)
export BLENDER_USER_RESOURCES=$PWD/models/blender_user
rm -rf $O/bg $D/조각/${S4}_장 $D/조각/$S4.mp4
pos="드럼@0,2.0,0 건반@1.35,0.1,-15 베이스@2.7,0.5,-18 일렉@-2.7,0.5,18 아코디언@-1.25,-0.2,10"
echo "== 빈 무대 다시 $S~$E"; .bpy_venv/bin/python -I -u 실사3D/트로트무대.py -- $D/무대/무대2_DA.png $O $pos --서는거리 8.0 --크기 960x540 --샘플 12 --영상 $D/곡.json --시작장 $S --끝장 $E > $O/bg2_$S.log 2>&1
echo "== 합치기"; .supertonic_venv/bin/python -X utf8 실사3D/트롯합성.py $D/카메라표.json $O $D/조각/$S4.mp4 --시작장 $S --끝장 $E
echo "끝 $S~$E"
