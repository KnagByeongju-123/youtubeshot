#!/bin/bash
# 사진 한 장 → 소품 3D (TripoSR, CPU). 배경은 자동으로 지움(rembg)
# 사용: bash 실사3D/소품3D_만들기.sh <사진.png> <결과폴더>
# 결과: <결과폴더>/mesh.obj + texture.png (블렌더: 파일 > 가져오기 > OBJ, 위쪽 축 Z·앞쪽 축 Y) + 확인.png (원본·앞·비스듬히·옆·뒤)
# 시간(CPU 4개): 처음 모델 불러오기 약 30초 + 한 장 약 1분(모양 20초 + 텍스처 굽기 40초)
set -e
cd "$(dirname "$0")/.."
IMG=$(realpath "$1"); OUT=$(realpath -m "$2"); mkdir -p "$OUT"
[ -x .triposr_venv/bin/python ] || bash 실사3D/소품3D_준비.sh
export HF_HOME=$PWD/models/hf_triposr
T=$(mktemp -d)
(cd models/triposr_src && xvfb-run -a ../../.triposr_venv/bin/python -W ignore run.py "$IMG" --device cpu --output-dir "$T" \
   --model-save-format obj --mc-resolution 256 --bake-texture --texture-resolution 1024 2>&1 | grep -E "finished|Error" || true)
cp "$T/0/mesh.obj" "$T/0/texture.png" "$T/0/input.png" "$OUT/"; rm -rf "$T"
.bpy_venv/bin/python -I 실사3D/소품3D_확인.py "$OUT/mesh.obj" "$OUT/확인.png" --텍스처 "$OUT/texture.png" --원본 "$OUT/input.png" 2>&1 | grep -E "저장|rror"
echo "완성: $OUT/mesh.obj"
