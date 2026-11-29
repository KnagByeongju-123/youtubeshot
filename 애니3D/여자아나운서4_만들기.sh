#!/bin/bash
# 여자아나운서4 를 원본(뼈 없는 GLB)에서 처음부터 다시 만드는 순서 (애니3D.md '뼈 없는 3D 사람…') — 사용: bash 애니3D/여자아나운서4_만들기.sh <원본.glb> <작업폴더> <결과.glb>
set -e
SRC=$1; W=$2; OUT=$3; mkdir -p $W
PY=${PY:-python}; BPY=${BPY:-.bpy_venv/bin/python}
$PY 애니3D/glb_시작뼈대.py $SRC $W/a0.glb
$PY 애니3D/glb_다시리깅.py $W/a0.glb $W/a1.glb --어깨바깥 0.014 --엉덩관절 0.50 --엉덩관절폭 0.045 --확인 $W/a1_손.png
$PY 애니3D/glb_어깨다듬기.py $W/a1.glb $W/a2.glb --반경 0.16 --번 60
$PY 애니3D/glb_어깨뼈.py $W/a2.glb $W/a3.glb
$PY 애니3D/glb_빈키추가.py $W/a3.glb $W/a4.glb
$PY 애니3D/glb_입모양고치기.py $W/a4.glb $W/a5.glb --입술칠
$PY 애니3D/glb_눈감기.py $W/a5.glb $W/a6.glb '[[0.0375,0.8015,0.7912,0.0185],[-0.0375,0.8015,0.7912,0.0185]]'
$PY 애니3D/glb_머리경계정리.py $W/a6.glb $W/a7.glb
$PY 애니3D/glb_손구멍메우기.py $W/a0.glb $W/a7.glb $W/a8.glb --여유 0.025
$PY 애니3D/glb_구멍막기.py $W/a8.glb $W/a9.glb --손
$PY 애니3D/glb_엄지모으기.py $W/a9.glb $W/b1.glb --각 28 --다듬기 25 --반경 0.035
$PY 애니3D/glb_부분다듬기.py $W/b1.glb $W/b2.glb --사이 Thumb2,Index1 --반경 0.03 --번 40
$PY 애니3D/glb_부분다듬기.py $W/b2.glb $W/b3.glb --사이 Thumb1,Thumb3 --반경 0.03 --번 40
$PY 애니3D/glb_어깨다듬기.py $W/b3.glb $W/b4.glb --뼈 Thumb1 --반경 0.035 --번 30
$PY 애니3D/glb_손가늘게.py $W/b4.glb $W/b5.glb
$PY 애니3D/glb_손가락다듬기.py $W/b5.glb $W/b6.glb
$BPY -I 애니3D/glb_입모양늘리기.py $W/b6.glb $W/b7.glb
$BPY -I 애니3D/glb_이넣기.py $W/b7.glb $W/b8.glb
$BPY -I 애니3D/glb_손크기.py $W/b8.glb $W/b9.glb --크기 0.88
$PY 애니3D/glb_어깨다듬기.py $W/b9.glb $W/c1.glb --반경 0.26 --번 150
$PY 애니3D/glb_부분다듬기.py $W/c1.glb $W/c2.glb --사이 Shoulder,UpperArm --반경 0.11 --번 80   # 가운데가 몸속 깊이라 반경 0.06 이면 살에 안 닿음(0개)
$PY 애니3D/glb_부분다듬기.py $W/c2.glb $W/c3.glb --사이 UpperArm,UpperArm --반경 0.09 --번 60
# 손: 1번 손을 통째로 옮겨 붙임 (4번 엄지 살이 겹쳐 접혀 다듬기로는 안 펴졌음, 사용자 2026-11-29)
$PY 애니3D/glb_손이식.py models/glb/여자아나운서1.glb $W/c3.glb $W/c4.glb --겹침 0.035
# 손목: 흰 천 커프스 띠 (이식한 손목·커프스 입구를 덮음)
$PY 애니3D/glb_커프스.py $W/c4.glb $W/c5.glb --재는곳 -0.012 --틈 0.010 --밖 0.008 --무게옷
$PY 애니3D/glb_손목다듬기.py $W/c5.glb $OUT --칠안함 --옛커프스지움
echo "완성 → $OUT"
