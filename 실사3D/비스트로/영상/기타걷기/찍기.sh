#!/bin/bash
# 1번 모델(최신)이 기타를 등에 메고 낮의 파리 비스트로 거리를 걸음 — 허깅페이스 100STYLE 보통 걸음(CC BY 4.0), 20초 6컷(컷표.json, 카메라는 인물을 따라감)
#   사용자 2026-12-17 '모델1번 기타메고 파리거리를 걸어가는 영상샷' → '1번최신모델 허깅페이스 걸음걸이' → 보통 걸음·여러 컷 20초
#   bash 찍기.sh <결과폴더> [더 붙일 옵션…]   예) 시험: --장목록 0,95,96,167   전체: --시작장 0 --끝장 480
cd "$(dirname "$0")/../../../.." || exit 1
T=실사3D/비스트로/영상/기타걷기; O=$1; shift; mkdir -p $O
.bpy_venv/bin/python -I 실사3D/야외_오르빗.py models/glb/여자아나운서1.glb $O --장소 kloofendal_48d_partly_cloudy_puresky --방향 0.095 --해 180,62,3 \
  --무대blend models/bistro/Bistro_거리.blend --무대자리 20,53,236,0.55 --기타메기 models/소품/어쿠스틱기타.blend --어깨내림 10 --겉옷정리 \
  --걷기 --장수 ${FRAMES:-120} --모션 실사3D/모션/100style/Neutral_FW.npz \
  --카메라표 $T/컷표.json --크기 ${SIZE:-480x270} --샘플 ${SAMP:-12} "$@"
