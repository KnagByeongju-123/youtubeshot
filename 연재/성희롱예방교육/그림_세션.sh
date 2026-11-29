#!/bin/bash
# 다른 클라우드 세션에서 교육 영상 애니 그림(klein)을 그려 브랜치에 올림 (사용자 2026-11-29 '사례는 애니 이미지 위주로')
# 사용: bash 연재/성희롱예방교육/그림_세션.sh <올릴브랜치> [문장번호,문장번호…]   (저장소 맨 위에서)
set -e
cd "$(dirname "$0")/../.."
BR=$1
if [ ! -f models/FLUX2_klein_4B/transformer/diffusion_pytorch_model.safetensors ]; then bash .claude/hooks/session-start.sh; fi
python3 연재/성희롱예방교육/제작.py 그림 $2
git add -f 연재/성희롱예방교육/_그림/s_*.png
git commit -qm "성희롱 예방교육 그림 완료" && git push -q origin HEAD:$BR || (sleep 5; git push -q origin HEAD:$BR)
echo "그림 올림 → $BR"
