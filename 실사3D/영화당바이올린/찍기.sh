#!/bin/bash
# 「영화당 연꽃 연못 바이올린」 영상 — 조각 하나를 처음부터 끝까지 (사용자 2026-12-09 '네' — 계단 위 자리·아리랑경쾌·3번 검정 드레스)  → 2026-12-10 'D3-19로 다시 촬영': 3번 흰 코트 드레스(자세3_D3-19.blend) → 'D로 하고 볼 혈색 조금 줄여줘': 2번 + 얼굴 조명·피부(D, 혈색 1.1)
# 사용: bash 실사3D/영화당바이올린/찍기.sh <조각번호 1~4>   (setsid nohup 으로 띄움 — 지시.md)
# 하는 일: 스왑 → 블렌더 5.0.1 → 맡은 장 중 없는 장만 찍기(끊겨도 다시 돌리면 이어서) → 조각 mp4 → 메인 푸시
set -u
cd "$(dirname "$0")/../.."
R=$PWD; N=$1; NF=584; K=4; P=$(( (NF + K - 1) / K )); S=$(( (N-1)*P )); E=$(( N*P < NF ? N*P : NF )); E=$((E-1))
D=실사3D/영화당바이올린; OUT=/tmp/영화당; mkdir -p $OUT
echo "[$(date +%T)] 조각 $N: $S~${E}장"
swapon --show | grep -q swapfile || { fallocate -l 8G /home/user/swapfile && chmod 600 /home/user/swapfile && mkswap -q /home/user/swapfile && swapon /home/user/swapfile; echo "스왑 켬"; }
[ -x .bpy_venv/bin/python ] || { python3.11 -m venv .bpy_venv && .bpy_venv/bin/pip -q install bpy==5.0.1 pillow; }
PB=실사3D/바이올린합주/자세2_D3-19.blend   # 104MB 라 깃엔 55MB 조각 둘로 올림 → 없으면 이어 붙임
[ -f $PB ] || cat $PB.조각0* > $PB
C="--무대 영화당 --모델 여자아나운서2_D3-19 --얼굴방위 0 --조명 숲 --채움 0 --얼굴주광 30 --주광각 70 --주광높이 30 --피부톤 0.5 --혈색 1.1 --잡티 1.5 --노출 0 --컷 $D/컷.json --활 $D/활.json --초 24.35 --크기 960x540 --샘플 12"
for try in 1 2 3; do
  echo "[$(date +%T)] 찍기 $try"
  .bpy_venv/bin/python -I 실사3D/바이올린_오르빗샷.py -- $PB 없음 $OUT $C --시작장 $S --끝장 $E > /tmp/찍기.log 2>&1
  M=$(python3 -c "import os; print(','.join(str(i) for i in range($S,$E+1) if not os.path.exists('$OUT/장/%04d.png'%i)))"); [ -z "$M" ] && break
done
[ -n "$M" ] && { echo "못 찍은 장: $M (로그 /tmp/찍기.log)"; exit 1; }
echo "[$(date +%T)] 찍기 끝"
mkdir -p $D/조각
ffmpeg -loglevel error -y -framerate 24 -start_number $S -i $OUT/장/%04d.png -frames:v $((E-S+1)) -vf noise=alls=3:allf=t -c:v libx264 -crf 18 -pix_fmt yuv420p $D/조각/$N.mp4 || exit 1
echo "조각 영상 $(ffprobe -v error -count_frames -select_streams v -show_entries stream=nb_read_frames -of csv=p=0 $D/조각/$N.mp4)장"
git add -f $D/조각/$N.mp4; git rm -q --cached $D/조각/${N}_진행중.txt 2>/dev/null; rm -f $D/조각/${N}_진행중.txt
git commit -qm "영화당 바이올린 영상 조각 $N ($S~${E}장)"
for k in 1 2 3 4; do git pull -q --rebase origin main && git push -q origin HEAD:main && { echo "메인에 푸시 완료"; exit 0; }; sleep $((k*10)); done
echo "메인 푸시 실패 — 작업 브랜치에 올리고 본 세션에 알릴 것"; exit 2
