#!/bin/bash
# 「노을 기도」 산 미겔 해질녘 합주 영상 — 조각 하나를 처음부터 끝까지 (사용자 2026-12-06 '1024 사이즈로 본편 영상을 촬영')
# 사용: bash 실사3D/산미겔/영상_노을기도/찍기.sh <조각번호 1~5> [시작장 끝장(제외)]   (다시 찍기 예: bash 찍기.sh 3a 436 509)   (run_in_background, 시간 제한 2시간)
# 하는 일: 블렌더·무대 준비(없으면) → 맡은 장 중 아직 없는 장만 3번·2번 차례로 찍기(끊겨도 다시 돌리면 이어서) → 조각 mp4 → 메인에 푸시
set -u
cd "$(dirname "$0")/../../.."
N=$1; S=${2:-$(( (N-1)*218 ))}; E=${3:-$(( N*218 ))}; [ $E -gt 1086 ] && E=1086; OUT=/tmp/기도장면; D=실사3D/산미겔/영상_노을기도; mkdir -p $OUT
echo "[$(date +%T)] 조각 $N: $S~$((E-1))장"
[ -x .bpy_venv/bin/python ] || { python3.11 -m venv .bpy_venv && .bpy_venv/bin/pip -q install bpy; }
[ -f models/sanmiguel/SanMiguel.blend ] || .bpy_venv/bin/python -I 실사3D/산미겔_준비.py > /tmp/무대준비.log 2>&1
[ -f models/sanmiguel/SanMiguel.blend ] || { echo "무대 준비 실패 — /tmp/무대준비.log"; exit 1; }
C="--무대 산미겔 --조명 없음 --길폭 2.8 --왼손말기 0.8 --왼손굽힘 0.6 --부피보존 on --팔뚝비틀림 1.0 --다리모으기 8 --온몸 1.5 --심취 0.6 --영상 --초 45.24 --코드표 $D/코드.json --오른손 악보 --크기 1024x576 --샘플 14 --역광 --구도 무대컷 --컷표 $D/컷표.json --해높이 6 --하늘빛 1.1 --노을햇살 4 --노출 0.45"
need() {  # 그 사람 컷의 장 중 아직 png 가 없는 장 번호(쉼표)
  python3 -c "
import json,os
cs=json.load(open('$D/컷표.json'))['컷']; t0=0; out=[]
for c in cs:
    for i in range($S,$E):
        t=i/24
        if t0<=t<c['끝초'] and str(c['인물'])=='$1' and not os.path.exists('$OUT/f%04d.png'%i): out.append(str(i))
    t0=c['끝초']
print(','.join(out))"; }
for try in 1 2 3; do
  L3=$(need 3); [ -n "$L3" ] && .bpy_venv/bin/python -I 실사3D/기타샷.py models/glb/여자아나운서3_고딕.glb $OUT $C --파트 3 --자리 벽앞 --컷인물 3 --해방향 150 --렘브란트빛 30 --장목록 $L3 > /tmp/찍기3.log 2>&1
  git pull -q origin main 2>/dev/null   # 본 세션이 컷표를 고쳤으면 받아 옴
  L2=$(need 2); [ -n "$L2" ] && .bpy_venv/bin/python -I 실사3D/기타샷.py models/glb/여자아나운서2_카미솔.glb $OUT $C --파트 2 --자리 회랑앞 --컷인물 2 --해방향 330 --노을쪽 110 --렘브란트빛 25 --장목록 $L2 > /tmp/찍기2.log 2>&1
  [ -z "$(need 3)$(need 2)" ] && break
done
M=$( (need 3; need 2) | tr -d '\n'); [ -n "$M" ] && { echo "못 찍은 장: $M (로그 /tmp/찍기3.log /tmp/찍기2.log)"; exit 1; }
echo "[$(date +%T)] 찍기 끝 $(ls $OUT/f*.png | wc -l)장"
ffmpeg -loglevel error -y -framerate 24 -start_number $S -i $OUT/f%04d.png -frames:v $((E-S)) -c:v libx264 -crf 16 -pix_fmt yuv420p $D/조각/$N.mp4 || exit 1
echo "조각 영상 $(ffprobe -v error -count_frames -select_streams v -show_entries stream=nb_read_frames -of csv=p=0 $D/조각/$N.mp4)장"
[ "${NOPUSH:-}" = 1 ] && exit 0
git add -f $D/조각/$N.mp4; git rm -q --cached $D/조각/${N}_진행중.txt 2>/dev/null; rm -f $D/조각/${N}_진행중.txt
git commit -qm "노을 기도 산 미겔 영상 조각 $N ($S~$((E-1))장)"
for k in 1 2 3 4; do git pull -q --rebase origin main && git push -q origin HEAD:main && { echo "메인에 푸시 완료"; exit 0; }; sleep $((k*10)); done
echo "메인 푸시 실패 — 본 세션에 알릴 것"; exit 2
