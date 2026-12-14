#!/bin/bash
# 트롯 밴드 연주자 머리 바꾸기 샘플 (사용자 2026-12-14 '전자오르간, 기타 머리스타일을 긴 머리스타일로' → 샘플 보고 고르기)
# 사용(저장소 맨 위): bash 실사3D/트롯밴드/머리샘플.sh <모델번호> <MPFB 머리 이름> "<머리색 #바탕,#섞을색,비율>"
#   → output/머리샘플/<번호>_<머리>/ 에 blend·glb·가닥머리.npz (모델 파일 자체는 안 건드림)
#   → 실사3D/트롯밴드/머리샘플/<번호>_<머리>.jpg (앞·옆·옆·뒤 시트 한 줄) — 이것만 메인에 올림
#   고른 뒤 쓰기: output/머리샘플/<번호>_<머리>/여자아나운서<번호>.{blend,glb,가닥머리.npz} → models/glb/ 에 복사
set -e
cd "$(dirname "$0")/../.."
N=$1; H=$2; C=${3:-"#22160f,#4a3020,0.2"}
export BLENDER_USER_RESOURCES=$PWD/models/blender_user; BP=".bpy_venv/bin/python -I"
OUT=output/머리샘플/${N}_$H; mkdir -p $OUT 실사3D/트롯밴드/머리샘플
G=$OUT/여자아나운서$N
.supertonic_venv/bin/python -X utf8 실사3D/모델값_적용.py "모델값(여자모델${N}번): 머리=$H | 머리색=$C" --결과 $OUT --시트없음
$BP 실사3D/가닥보충.py -- $G.blend $G.가닥머리.npz $OUT/_보충.blend $OUT/_보충.npz --더 6000
mv $OUT/_보충.blend $G.blend; mv $OUT/_보충.npz $G.가닥머리.npz
$BP 실사3D/모자머리_정리.py -- $G.blend $G.가닥머리.npz
$BP 실사3D/얼굴형_바꾸기.py -- $G.blend $OUT/_시트용.blend --시트 $OUT/시트 여자모델${N}번
.supertonic_venv/bin/python - "$OUT/시트" "여자모델${N}번" "실사3D/트롯밴드/머리샘플/${N}_$H.jpg" <<'EOF'
import sys
from PIL import Image
d, nm, dst = sys.argv[1:4]
ims = [Image.open(f"{d}/{nm}_{i}.png").convert("RGB") for i in range(4)] + [Image.open(f"{d}/{nm}_얼굴0.png").convert("RGB")]
h = 900; ims = [i.resize((int(i.width * h / i.height), h)) for i in ims]
o = Image.new("RGB", (sum(i.width for i in ims), h), "white"); x = 0
for i in ims: o.paste(i, (x, 0)); x += i.width
o.save(dst, quality=88); print("샘플", dst)
EOF
