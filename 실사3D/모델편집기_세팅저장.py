# -*- coding: utf-8 -*-
"""모델 편집기의 모델별 세팅 상태를 저장소(메인)에 남김 (사용자 2026-12-17 '현재 모델편집기의 모델별 세팅상태를 메인에 저장해둬')
- 실사3D/모델편집기/모델값/<N>번.txt : 그 모델에 마지막으로 적용한 모델값 글 그대로 (output/모델값/<N>번/모델값.txt 에서 복사 — output 은 서버가 지워지면 사라짐)
- 실사3D/모델편집기/모델별_세팅.md : 모델마다 이름·머리·머리색·머리모양·옷·모델값 글 한눈에
실행: python3 실사3D/모델편집기_세팅저장.py   (모델갱신.py 를 돌린 뒤 다시 실행하면 갱신됨)
모델값 글은 편집기 '저장' 탭에 붙여 넣거나 실사3D/모델갱신.py "<글>" --번호 N 으로 그대로 다시 만들 수 있음"""
import json, os, re, shutil
R = os.path.dirname(os.path.abspath(__file__))
ED = os.path.join(R, "모델편집기"); OUTV = os.path.join(os.path.dirname(R), "output", "모델값")
DST = os.path.join(ED, "모델값"); os.makedirs(DST, exist_ok=True)
L = json.load(open(os.path.join(ED, "m", "list.json"), encoding="utf-8"))
lines = ["# 모델 편집기 — 모델별 세팅 상태", "",
         "`python3 실사3D/모델편집기_세팅저장.py` 로 만듦. 모델값 글(`모델값/<번호>번.txt`)은 `실사3D/모델갱신.py \"<글>\" --번호 <번호>` 로 그대로 다시 적용할 수 있음.", ""]
for e in L:
    k = str(e.get("key")); n = e.get("name", k); o = e.get("outfit") or {}
    src = os.path.join(OUTV, f"{k}번", "모델값.txt"); dst = os.path.join(DST, f"{k}번.txt")
    if os.path.exists(src): shutil.copyfile(src, dst)
    val = open(dst, encoding="utf-8").read().strip() if os.path.exists(dst) else ""
    lines += [f"## {k}번 — {n}", ""]
    lines.append(f"- 머리: {o.get('hair') or '(없음)'} · 색 {o.get('c1', '')} + {o.get('c2', '')} 섞기 {o.get('ratio', '')}")
    if o.get("hs"): lines.append("- 머리모양: " + ", ".join(f"{a}={b}" for a, b in o["hs"].items()))
    lines.append("- 옷: " + (" + ".join(o.get("clothes") or []) or "(없음)"))
    if e.get("lib") and e.get("lib") != k: lines.append(f"- 옷·머리 자료: {e['lib']}번 것을 같이 씀")
    lines.append(f"- 모델값 글: " + (f"`모델값/{k}번.txt`" if val else "(저장된 것 없음 — 편집기에서 처음 만든 상태)"))
    if val:
        short = re.sub(r"(?<=: )모양=[^|]*", lambda m: f"모양=(슬라이더 {m.group(0).count('=') - 1}개)", val)
        lines.append(f"  - 요약: {short}")
    lines.append("")
lines += ["## 로봇", "",
          "- **사람 모양 로봇 = 편집기 19번 '로봇1'**: 남자1 몸에 로봇 겉모습(`robot1_suit`, 시트 `실사3D/옷그림/로봇1/`)을 씌움. 옷을 따로 입히지 않고 그대로 씀(사용자 2026-12-17). 움직임 시험 `실사3D/로봇사람_시험영상.py`",
          "- **편집기에 없는 로봇 3가지**(블렌더 코드로 만든 오리지널, 사람 몸·슬라이더가 없어 편집기 모델로는 못 넣음): 네발 `models/glb/로봇4족.blend·.glb`(`실사3D/로봇4족_만들기.py`), 바퀴 `models/glb/로봇바퀴.blend·.glb`(`로봇바퀴_만들기.py`), 육족 `models/glb/로봇6족.blend·.glb`(`로봇6족_만들기.py`). 움직임 시험 `실사3D/로봇_시험영상.py`", ""]
open(os.path.join(ED, "모델별_세팅.md"), "w", encoding="utf-8").write("\n".join(lines))
print("저장:", os.path.join(ED, "모델별_세팅.md"), "모델", len(L), "개, 모델값 글", len(os.listdir(DST)), "개")
