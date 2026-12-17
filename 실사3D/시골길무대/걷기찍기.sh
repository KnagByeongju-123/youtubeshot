#!/bin/bash
# 시골길 사진 무대(Depth Anything 3 깊이)에서 1번 모델이 길 따라 걸어감 — 사용: bash 실사3D/시골길무대/걷기찍기.sh <결과폴더> [--장목록 ...]
#   처음 36장(1.5초)은 몸이 돌아서는 동안이라 영상에선 빼고 36~155 장(5초)을 씀
#   무대 파일: 사진무대_배경.py 실사3D/시골길무대/무대.png output/시골길걷기 --앞소품 0 --서는거리 4 → 무대_배경.blend (사진 카메라 (0,-4,1.72) → 180° 돌려 (0,4))
cd "$(dirname "$0")/../.." || exit 1
O=$1; shift; mkdir -p $O; T=실사3D/시골길무대
.bpy_venv/bin/python -I 실사3D/야외_오르빗.py models/glb/여자아나운서1.glb $O --장소 kloofendal_48d_partly_cloudy_puresky --해 ${SUN:-210,12,30} --조명 ${FILL:-0.07} --해색 ${SUNC:-1,0.72,0.45} \
  --무대blend output/시골길걷기/무대_배경.blend --무대돌림 180 --무대옮김 ${SHIFT:-1.15,0} --무대그림자끔 --겉옷정리 \
  --걷기 --장수 ${FRAMES:-156} --모션 실사3D/모션/100style/Neutral_FW.npz \
  --카메라표 $T/걷기컷표.json --크기 ${SIZE:-480x270} --샘플 ${SAMP:-12} "$@"
