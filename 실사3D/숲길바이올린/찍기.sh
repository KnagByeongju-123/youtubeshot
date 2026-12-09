#!/bin/bash
# 「숲속 오솔길 바이올린」 노을 영상 — 조각 하나를 처음부터 끝까지 (사용자 2026-12-08 '노을로 하고 영상촬영' · '품질 조금 낮춰 분업')
# 사용: bash 실사3D/숲길바이올린/찍기.sh <조각번호 1~6>   (setsid nohup 으로 띄움 — 지시.md)
# 하는 일: 스왑(메모리 보탬) → 블렌더 5.0.1 → Infinigen 설치·숲 재료 만들기(같은 씨앗 → 본 세션과 똑같은 숲) →
#          맡은 장 중 없는 장만 찍기(끊겨도 다시 돌리면 이어서) → 조각 mp4 → 메인 푸시
set -u
cd "$(dirname "$0")/../.."
R=$PWD; N=$1; NF=564; K=6; P=$(( (NF + K - 1) / K )); S=$(( (N-1)*P )); E=$(( N*P < NF ? N*P : NF )); E=$((E-1))
D=실사3D/숲길바이올린; OUT=/tmp/숲길; MAT=$R/output/infinigen_재료; mkdir -p $OUT
echo "[$(date +%T)] 조각 $N: $S~${E}장"
# 1) 메모리: 숲 렌더가 약 13GB 씀 → 스왑 16GB
swapon --show | grep -q swapfile || { fallocate -l 16G /home/user/swapfile && chmod 600 /home/user/swapfile && mkswap -q /home/user/swapfile && swapon /home/user/swapfile; echo "스왑 켬"; }
# 2) 블렌더(우리 도구용)
[ -x .bpy_venv/bin/python ] || { python3.11 -m venv .bpy_venv && .bpy_venv/bin/pip -q install bpy==5.0.1; }
# 3) Infinigen (재료 만들기 전용, bpy 4.2) — 본 세션과 같은 판(커밋 53033dd)
if [ ! -x .infinigen_venv/bin/python ]; then
  echo "[$(date +%T)] Infinigen 설치"
  apt-get install -y -q libgles2-mesa-dev libglew-dev libglfw3-dev libglm-dev zlib1g-dev > /tmp/apt.log 2>&1
  [ -d models/infinigen ] || git clone -q https://github.com/princeton-vl/infinigen.git models/infinigen
  (cd models/infinigen && git checkout -q 53033dd55c7191cbc436be6ffbb63c026935a509 && git submodule update -q --init --recursive --depth 1)
  python3.11 -m venv .infinigen_venv
  (cd models/infinigen && INFINIGEN_MINIMAL_INSTALL=False INFINIGEN_INSTALL_TERRAIN=True ../../.infinigen_venv/bin/pip install -q -e ".[infinigen1]") > /tmp/infinigen_설치.log 2>&1
  .infinigen_venv/bin/pip install -q "landlab>=2.9,<2.10" "pyrender<0.2.0" "numpy<2" >> /tmp/infinigen_설치.log 2>&1
fi
# 4) 숲 재료(약 10분) — 이름·개수·순서를 바꾸지 않음(씨앗 0..n-1 → 똑같은 모양)
mk() { [ -n "$(find $MAT/$2 -name scene.blend 2>/dev/null | head -1)" ] && [ $(find $MAT/$2 -name scene.blend | wc -l) -ge $3 ] && return 0
  (cd models/infinigen/src && $R/.infinigen_venv/bin/python -m infinigen_examples.generate_individual_assets -f $1 -n $3 --save_blend --render none --output_folder $MAT/$2) > /tmp/재료_$2.log 2>&1 || { echo "재료 실패 $2 (/tmp/재료_$2.log)"; exit 3; }; }
echo "[$(date +%T)] 숲 재료"
mk BushFactory BushFactory 4; mk FernFactory FernFactory 3; mk BoulderFactory BoulderFactory 3; mk MushroomFactory MushroomFactory 2
mk infinigen.assets.objects.trees.TreeFactory TreeFactory 6; mk GrassTuftFactory GrassTuftFactory 3
# 5) 찍기 (본 세션이 정한 값 — 바꾸지 않음)
C="--무대 숲길 --모델 여자아나운서10 --얼굴방위 0 --조명 숲 --채움 30 --노출 0.3 --컷 $D/컷.json --활 $D/활.json --초 23.5 --크기 960x540 --샘플 12"
for try in 1 2 3; do
  echo "[$(date +%T)] 찍기 $try"
  .bpy_venv/bin/python -I 실사3D/바이올린_오르빗샷.py -- 실사3D/바이올린합주/자세10.blend 없음 $OUT $C --시작장 $S --끝장 $E > /tmp/찍기.log 2>&1
  M=$(python3 -c "import os; print(','.join(str(i) for i in range($S,$E+1) if not os.path.exists('$OUT/장/%04d.png'%i)))"); [ -z "$M" ] && break
done
[ -n "$M" ] && { echo "못 찍은 장: $M (로그 /tmp/찍기.log)"; exit 1; }
echo "[$(date +%T)] 찍기 끝"
mkdir -p $D/조각
ffmpeg -loglevel error -y -framerate 24 -start_number $S -i $OUT/장/%04d.png -frames:v $((E-S+1)) -c:v libx264 -crf 18 -pix_fmt yuv420p $D/조각/$N.mp4 || exit 1
echo "조각 영상 $(ffprobe -v error -count_frames -select_streams v -show_entries stream=nb_read_frames -of csv=p=0 $D/조각/$N.mp4)장"
git add -f $D/조각/$N.mp4; git rm -q --cached $D/조각/${N}_진행중.txt 2>/dev/null; rm -f $D/조각/${N}_진행중.txt
git commit -qm "숲길 바이올린 영상 조각 $N ($S~${E}장)"
for k in 1 2 3 4; do git pull -q --rebase origin main && git push -q origin HEAD:main && { echo "메인에 푸시 완료"; exit 0; }; sleep $((k*10)); done
echo "메인 푸시 실패 — 작업 브랜치에 올리고 본 세션에 알릴 것"; exit 2
