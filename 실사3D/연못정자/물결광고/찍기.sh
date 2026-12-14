#!/bin/bash
# 「연못 두 정자 — 물결자진모리 광고판」 영상 조각 하나를 처음부터 끝까지 (사용자 2026-12-13 '1번과 12번으로' · '다이나믹한 광고영상처럼' · '테스트샷 보고 영상촬영')
# 1번(당의·화관) = 애련정, 12번(한란 한복) = 부용정, 곡 물결자진모리 광고판 19.5초 · 24fps · 960×540 · 468장을 4조각(117장씩)
# 사용: bash 실사3D/연못정자/물결광고/찍기.sh <조각번호 1~4>   (setsid nohup 으로 띄움 — 지시.md)
# 하는 일: 스왑 → 블렌더 → MPFB 준비(표정) → 맡은 장을 컷마다 그 인물로 찍기(있는 장은 건너뜀) → 조각 mp4 → 메인 푸시
set -u
cd "$(dirname "$0")/../../.."
R=$PWD; N=$1; NF=468; K=4; P=$(( (NF + K - 1) / K )); S=$(( (N-1)*P )); E=$(( N*P < NF ? N*P : NF )); E=$((E-1))
D=실사3D/연못정자/물결광고; B=실사3D/부용정; OUT=/tmp/물결광고; mkdir -p $OUT/장
# 컷마다 인물(장 번호, 경계 장은 앞 컷): 1=애련정 1번, 12=부용정 12번
SEG="1:0:64 12:65:108 1:109:129 12:130:216 1:217:302 12:303:388 1:389:467"
echo "[$(date +%T)] 조각 $N: $S~${E}장"
swapon --show | grep -q swapfile || { fallocate -l 8G /home/user/swapfile && chmod 600 /home/user/swapfile && mkswap -q /home/user/swapfile && swapon /home/user/swapfile; echo "스왑 켬"; }
[ -x .bpy_venv/bin/python ] || { python3.11 -m venv .bpy_venv && .bpy_venv/bin/pip -q install bpy==5.0.1 pillow; }
export BLENDER_USER_RESOURCES=$R/models/blender_user
[ -d models/blender_user/extensions/user_default/mpfb ] || bash 실사3D/준비.sh
C="--낮 --바람 0,0 --머리원래 --피부결 1.2 --악기실감 --얼굴빛 90 --얼굴빛크기 3 --얼굴빛자리 -2.2,-2.6,2.0 --미소 0.15 --허리 3.0 --흔들 2.0 --활 $D/활.json --초 19.5 --샘플 24 --크기 960x540 --핏기 1.2"
for try in 1 2 3; do
  for sg in $SEG; do
    IFS=: read who a b <<< "$sg"; s=$(( a > S ? a : S )); e=$(( b < E ? b : E )); [ $s -gt $e ] && continue
    if [ "$who" = 1 ]; then A="$B/자세1번_당의.blend $OUT/p1 --자리 애련정 --모델 여자아나운서1 --건너편 $B/자세12번.blend --영상 $D/1컷.json"
    else A="$B/자세12번.blend $OUT/p12 --모델 여자아나운서12 --건너편 $B/자세1번_당의.blend --영상 $D/12컷.json"; fi
    mkdir -p $OUT/p$who
    echo "[$(date +%T)] 찍기 $try: ${who}번 $s~$e"
    .bpy_venv/bin/python -I 실사3D/연못정자_인물샷.py -- $A $C --시작장 $s --끝장 $e > /tmp/찍기_$who.log 2>&1
    grep -q "표정 켬: \[" /tmp/찍기_$who.log || { echo "표정 건너뜀 — 멈춤 (bash 실사3D/준비.sh 필요)"; exit 3; }
    for i in $(seq $s $e); do f=$(printf %04d $i).png; [ -f $OUT/p$who/$f ] && cp -n $OUT/p$who/$f $OUT/장/$f; done
  done
  M=$(python3 -c "import os; print(','.join(str(i) for i in range($S,$E+1) if not os.path.exists('$OUT/장/%04d.png'%i)))"); [ -z "$M" ] && break
done
[ -n "$M" ] && { echo "못 찍은 장: $M (로그 /tmp/찍기_*.log)"; exit 1; }
echo "[$(date +%T)] 찍기 끝"
mkdir -p $D/조각
ffmpeg -loglevel error -y -framerate 24 -start_number $S -i $OUT/장/%04d.png -frames:v $((E-S+1)) -vf noise=alls=3:allf=t -c:v libx264 -crf 18 -pix_fmt yuv420p $D/조각/$N.mp4 || exit 1
echo "조각 영상 $(ffprobe -v error -count_frames -select_streams v -show_entries stream=nb_read_frames -of csv=p=0 $D/조각/$N.mp4)장"
git add -f $D/조각/$N.mp4; git rm -q --cached $D/조각/${N}_진행중.txt 2>/dev/null; rm -f $D/조각/${N}_진행중.txt
git commit -qm "물결 광고 영상 조각 $N ($S~${E}장)"
for k in 1 2 3 4; do git pull -q --rebase origin main && git push -q origin HEAD:main && { echo "메인에 푸시 완료"; exit 0; }; sleep $((k*10)); done
echo "메인 푸시 실패 — 작업 브랜치에 올리고 본 세션에 알릴 것"; exit 2
