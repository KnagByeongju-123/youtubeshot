#!/bin/bash
# 여자모델3번에 다른 드레스 입히기 → 바이올린 자세 파일까지 (사용자 2026-12-10 'D3-4' · '아니면 D3-19')
# 사용: [MODEL=2] bash 실사3D/영화당바이올린/드레스바꾸기.sh <번호표 이름 D3-4> <MPFB 옷 이름> [신발]   (모델 기본 3, 2 = 4번 얼굴 + 살테이프, 사용자 2026-12-10 '모델 2번으로 다시해줘')
# 순서는 실사3D.md 의 3번 드레스판과 같음: 날씬한 몸+옷 → 촬영용 GLB → 목까지 → 목 굵게 → 1번 얼굴 → 목 그라데이션 → 손 가늘게 → 팔 굵기 1번 → 바이올린 자세
set -eu
cd "$(dirname "$0")/../.."
T=$1; CL=$2; SH=${3:-toigo_ballet_flats}
W=/tmp/드레스_$T; mkdir -p $W; B=".bpy_venv/bin/python -I"
export BLENDER_USER_RESOURCES=$PWD/models/blender_user
SLIM="measure-waist-circ-decr=0.7,measure-shoulder-dist-decr=0.35,measure-upperarm-circ-decr=0.6,l-lowerarm-fat-decr=0.5,r-lowerarm-fat-decr=0.5,measure-thigh-circ-decr=0.5,measure-calf-circ-decr=0.4,stomach-tone-incr=0.4,measure-underbust-circ-decr=0.4,measure-hips-circ-decr=0.2"
M=${MODEL:-3}; W=$W$([ $M = 3 ] || echo _$M); mkdir -p $W
G=models/glb/여자아나운서${M}_$T.glb
echo "[$(date +%T)] $T: 몸+옷"
$B 실사3D/얼굴형_바꾸기.py -- models/glb/여자아나운서7_라벤더.blend $W/몸.blend --모양 "$SLIM" --옷 $CL+$SH > $W/1.log 2>&1
$B 실사3D/MPFB_촬영용.py $W/몸.blend $W/몸.glb > $W/2.log 2>&1
$B 애니3D/몸_목까지.py -- $W/몸.glb $W/목1.glb 1.40 --늘림 0.07 --좁힘 0.85 --옷남김 > $W/3.log 2>&1
$B 애니3D/목_굵게.py -- $W/목1.glb $W/목2.glb 0.92 --아래 1.30 --위 1.37 > $W/4.log 2>&1
echo "[$(date +%T)] $T: 얼굴"
if [ $M = 2 ]; then   # 2번 = 0번 몸 + 지운 예전 4번 얼굴 + 살테이프 (실사3D.md '부르는 이름')
[ -f /tmp/옛4/여자아나운서4.glb ] || { mkdir -p /tmp/옛4; git show b92044b^:models/glb/여자아나운서4.glb > /tmp/옛4/여자아나운서4.glb; }
$B 애니3D/얼굴바꾸기.py -- /tmp/옛4/여자아나운서4.glb $W/목2.glb $W/얼굴.glb --몸한색 목 --목띠 0.015 --경계다듬기 12 --숙이기 8 --숙임축 0.06,0.78 --자르기 0.663 --턱선 0.663,13,0.085,0.715,0.025 --목조임 0.92,0.02 --안머리 0.075 --턱 0.668,1.398 --코앞 -0.155,-0.145 --배율 0.80 --이음 0 --안으로 off --구멍메우기 off --머리카락아래 0.35 --짙은옷 off --검은머리 on --지울재질 body --지우기 1.6 > $W/5.log 2>&1
$B 애니3D/살테이프.py -- $W/얼굴.glb $W/목색.glb --카메라 밑옆 --줄 "얼굴:338,347 350,360 351,388" --줄 "몸/0.016:420,443 450,425 480,410 498,401" --목두께 0.0008 --끝비탈 12 > $W/6.log 2>&1
else
[ -f /tmp/옛1/여자아나운서1.glb ] || { mkdir -p /tmp/옛1; git show b92044b^:models/glb/여자아나운서1.glb > /tmp/옛1/여자아나운서1.glb; }   # 3번 얼굴 원본 = 지운 예전 1번(지금 1번은 다른 사람)
$B 애니3D/얼굴바꾸기.py -- /tmp/옛1/여자아나운서1.glb $W/목2.glb $W/결합.glb --몸한색 목 --목띠 0.015 --경계다듬기 12 --숙이기 8 --숙임축 0.10,0.769 --자르기 0.652 --턱선 0.652,13,0.085,0.704,0.065 --목조임 0.92,0.02 --안머리 0.10 --안머리뒤 0.088,0.09 --목축y 0.03 --턱 0.657,1.398 --코앞 -0.115,-0.145 --배율 0.80 --이음 0 --안으로 off --구멍메우기 off --머리카락아래 0.66 --짙은옷 off --검은머리 on --갈색머리 on --지울재질 body --지우기 1.6 > $W/5.log 2>&1
$B 애니3D/목_그라데이션.py -- $W/결합.glb $W/목색.glb --목색 0.935,0.735,0.65 > $W/6.log 2>&1
fi
$B 애니3D/손_가늘게.py -- $W/목색.glb $W/손.glb > $W/7.log 2>&1
$B 애니3D/팔굵기_맞춤.py -- $W/손.glb $G 애니3D/팔굵기_1번.json > $W/8.log 2>&1
echo "[$(date +%T)] $T: 바이올린 자세"
$B 실사3D/MPFB_뼈이름_되돌리기.py -- $G $W/뼈.blend > $W/9.log 2>&1
$B 실사3D/바이올린자세.py -- $W/뼈.blend $W/자세 자세${M}_$T --장수 0 --저장 실사3D/바이올린합주/자세${M}_$T.blend > $W/10.log 2>&1
echo "[$(date +%T)] $T: 끝 → 실사3D/바이올린합주/자세${M}_$T.blend"
