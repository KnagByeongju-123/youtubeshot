"""모델 삭제 (사용자 2026-12-15 '모델이 너무 많이 늘어난 것 같은데, 모델 삭제기능도 모델편집기에 넣어줘')
   편집기 '🗑 삭제' 버튼이 {request:'모델 삭제', number:N} 을 보내면 Claude 가 돌림:
     .supertonic_venv/bin/python -X utf8 실사3D/모델삭제.py N [--강제] [--푸시안함]
   ① m/list.json 에서 N 번을 뺌  ② m/blobs.json 의 m/N/… 주소를 빼고 그 자산 id 를 '지울자산:' 줄로 알려 줌
   ③ 편집기 m/N 폴더와 3D 파일(models/glb/<이름>.blend·.glb·.가닥머리.npz …)을 git 에서 지움  ④ 커밋 → 작업 브랜치·main 푸시
   그다음 Claude 가: '지울자산' id 를 편집기 아티팩트에서 delete_asset, m/list.json·m/blobs.json 을 올리고(publish_files), m/N 아티팩트 파일이 있으면 remove
   지키는 것: 다른 모델이 lib·base 로 쓰는 번호(1번 = 머리·옷 공용 자료)는 목록에서만 빼고 m/N 자료는 남김.
             12번은 다른 세션이 고치는 모델이라 --강제 없이는 지우지 않음. 마지막 남은 모델은 지우지 않음"""
import sys, os, json, re, glob, subprocess
a = sys.argv[1:]; N = a[0]; FORCE = "--강제" in a
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(ROOT)
ED = "실사3D/모델편집기/m"
L = json.load(open(f"{ED}/list.json", encoding="utf-8"))
ent = next((e for e in L if e["key"] == N), None)
if ent is None: sys.exit(f"{N}번 모델이 목록에 없음")
if N == "12" and not FORCE: sys.exit("12번은 다른 세션이 고치는 모델 — 지우려면 --강제")
if len(L) < 2: sys.exit("마지막 남은 모델은 지우지 않음")
shared = any(e is not ent and (e.get("lib") == N or e.get("base") == N) for e in L)
name = ent.get("name", "")
L = [e for e in L if e is not ent]
json.dump(L, open(f"{ED}/list.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
B = json.load(open(f"{ED}/blobs.json", encoding="utf-8")); gone = []
if not shared:
    for k in [k for k in B if k.startswith(f"m/{N}/")]: gone.append(B.pop(k).split("/")[-1])
json.dump(B, open(f"{ED}/blobs.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
rm = []
if not shared and os.path.isdir(f"{ED}/{N}"): rm.append(f"{ED}/{N}")
# 3D 파일: 이름 '여자모델N번' → 여자아나운서N, '남자N' → 남자아나운서N
m = re.match(r"(여자|남자)\D*(\d+)", name)
if m:
    stem = f"models/glb/{m.group(1)}아나운서{m.group(2)}"
    rm += [f for f in glob.glob(stem + ".*") if re.fullmatch(re.escape(stem) + r"\.[^/]*", f)]
tracked = [f for f in rm if subprocess.run(["git", "ls-files", "--error-unmatch", f], capture_output=True).returncode == 0 or os.path.isdir(f)]
if tracked: subprocess.run(["git", "rm", "-rq", "--ignore-unmatch", "--"] + tracked, check=True)
for f in rm:
    if os.path.isfile(f): os.remove(f)
subprocess.run(["git", "add", f"{ED}/list.json", f"{ED}/blobs.json"], check=True)
msg = f"모델 삭제: {name}({N}번)\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01HCMiusj517yKKwQ2qtdux2"
subprocess.run(["git", "commit", "-qm", msg], check=True)
if "--푸시안함" not in a:
    br = subprocess.run(["git", "rev-parse", "--abbrev-ref", "HEAD"], capture_output=True, text=True).stdout.strip()
    subprocess.run("git fetch -q origin main && (git merge-base --is-ancestor origin/main HEAD || git merge -q --no-edit origin/main) && "
                   f"git push -q origin HEAD:refs/heads/main && git push -q origin HEAD:refs/heads/{br}", shell=True, check=True)
print("지운 파일:", ", ".join(rm) or "없음", "(공용 자료라 m/%s 는 남김)" % N if shared else "")
print("지울자산:", " ".join(gone) or "없음")
print("끝", name)
