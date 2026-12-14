#!/bin/bash
# 트로트 밴드 연주 영상 한 조각 찍기 (사용자 2026-12-14 '이 곡으로 연주 영상', 분업 세션용)
# 사용(저장소 맨 위): bash 실사3D/트롯밴드/찍기.sh <시작장> <끝장(안 들어감)>   → 실사3D/트롯밴드/조각/<시작장 4자리>.mp4 (소리 없음)
#   이미 찍은 장은 건너뜀(다시 켜도 이어짐). 층 그림은 output/트롯밴드/층/<연주자>/####.png
set -e
cd "$(dirname "$0")/../.."
S=$1; E=$2; D=실사3D/트롯밴드; O=output/트롯밴드/층; mkdir -p $O $D/조각
export BLENDER_USER_RESOURCES=$PWD/models/blender_user
BP=".bpy_venv/bin/python -I -u"; TB=$D/카메라표.json; SONG=$D/곡.json; SM=${SAMPLE_N:-24}
P="$D/무대/무대2_DA.png"
pos="드럼@0,2.0,0 건반@1.35,0.1,-15 베이스@2.7,0.5,-18 일렉@-2.7,0.5,18 아코디언@-1.25,-0.2,10"
echo "== 빈 무대 $S~$E"; $BP 실사3D/트로트무대.py -- $P $O $pos --서는거리 8.0 --크기 960x540 --샘플 12 --영상 $SONG --시작장 $S --끝장 $E > $O/bg_$S.log 2>&1
echo "== 드럼"; $BP 실사3D/드럼자세.py -- models/glb/여자아나운서13.glb $O/드럼 드럼 --치기 기본 --방향없음 --영상 1 --리듬 트롯 --곡 $SONG --트롯표 $TB --트롯이름 드럼 --프레임 $S-$((E-1)) --샘플 $SM > $O/드럼_$S.log 2>&1
echo "== 건반"; [ -f $O/건반자세.blend ] || $BP 실사3D/오르간자세.py -- models/glb/여자아나운서14.glb $O/건반자세 건반 --방향 앞 --샘플 1 --저장 $O/건반자세.blend > $O/건반자세.log 2>&1
$BP 실사3D/트롯건반.py -- $O/건반자세.blend $O/건반 --곡 $SONG --트롯표 $TB --시작장 $S --끝장 $E --샘플 $SM > $O/건반_$S.log 2>&1
G="--영상 --코드표 $D/코드표.json --트롯표 $TB --시작장 $S --끝장 $E --샘플 $SM"
echo "== 베이스"; $BP 실사3D/기타샷.py -- models/glb/여자아나운서15.glb $O/베이스 --기타종류 베이스 --기타색 크림 --끈색 111111 --오른손 아르페지오 --트롯이름 베이스 $G > $O/베이스_$S.log 2>&1
echo "== 일렉"; $BP 실사3D/기타샷.py -- models/glb/여자아나운서16.glb $O/일렉 --기타종류 전자 --오른손 스트로크 --긁기 1.05 --트롯이름 일렉 $G > $O/일렉_$S.log 2>&1
echo "== 아코디언"; $BP 실사3D/기타샷.py -- models/glb/여자아나운서17.glb $O/아코디언 --악기 아코디언 --악보 $D/아코디언악보.json --트롯이름 아코디언 $G > $O/아코디언_$S.log 2>&1
echo "== 합치기"; .supertonic_venv/bin/python -X utf8 실사3D/트롯합성.py $TB $O $D/조각/$(printf %04d $S).mp4 --시작장 $S --끝장 $E
echo "끝 $S~$E"
