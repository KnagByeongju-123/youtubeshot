"""모델 편집기 '갱신' 버튼(또는 붙여 넣은 모델값 글)을 그 모델에 한 번에 넣고 메인까지 올림 (사용자 2026-12-11 '모델을 저장시 갱신버튼 추가, 클릭시 수정내용을 선택한모델에 적용하고 메인에 푸쉬')
   ① 모델값_적용.py --저장 --시트없음 (얼굴·체형·머리 가닥·옷 → models/glb/여자아나운서N.blend·.glb·.가닥머리.npz)
   ② 머리를 바꿨으면 가닥보충.py --더 6000 (가르마·정수리 빈 곳 메움 — 새 머리마다 살이 비쳤음)
   ②-2 두피덮개채움.py (정수리·옆·뒤 살을 짙은 덮개로 — 가닥 사이 살색 비침 막음)
   ③ 시트(앞·옆·옆·뒤 + 얼굴 2장) → 등장인물/동양여성_MakeHuman/여자모델N번_시트.jpg·_얼굴.jpg·.모델값.txt
   ④ 편집기 자료 m/N 몸 새로 + 얼굴형 기준값(presets.json) — 다음에 편집기에서 불러오면 지금 모습
   ⑤ 확인 그림 output/모델값/N번/확인.jpg (Claude 가 열어 봄) ⑥ 커밋 → 작업 브랜치·main 푸시
   편집기 아티팩트에 m/N 파일 6개 + 몸 자료 2개(자산 저장소, m/blobs.json)를 올리는 것은 Claude 가 Artifact 도구로 (스크립트가 마지막에 목록을 적어 줌)
   아직 없는 번호(편집기 목록에서 '0번 기본'으로 보이는 칸)는 글이 '모델값(여자모델5번·0번바탕): …' → 0번에서 만들고 목록 칸도 만든 모델로 바꿈
   사용(저장소 맨 위에서): .supertonic_venv/bin/python -X utf8 실사3D/모델갱신.py "<모델값 글>" [--번호 N] [--푸시안함] [--이어서(④ 편집기 자료부터)]"""
import sys, os, re, json, subprocess, shutil, time
from PIL import Image
a = sys.argv[1:]; txt = a[0].strip()
def opt(k, d=None): return a[a.index(k) + 1] if k in a else d
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(ROOT)
name = re.match(r"모델값\((.+?)\)", txt).group(1); num = opt("--번호", re.search(r"(\d+)", name).group(1))
ENV = dict(os.environ, BLENDER_USER_RESOURCES=f"{ROOT}/models/blender_user"); BPY = [".bpy_venv/bin/python", "-I"]
OUT = f"output/모델값/{num}번"; G = f"models/glb/여자아나운서{num}"; D = "등장인물/동양여성_MakeHuman"; NM = f"여자모델{num}번"
def run(cmd, **k): k.setdefault("env", ENV); print("▶", " ".join(cmd)[:200], flush=True); subprocess.run(cmd, check=True, **k)
if "--이어서" not in a:   # --이어서: ①~③(3D 파일·시트)은 이미 됐고 ④부터 (2026-12-19 2번 — .bpy_venv 에 PIL 이 없어 ④에서 멈췄음)
    # ①
    run([".supertonic_venv/bin/python", "-X", "utf8", "실사3D/모델값_적용.py", txt, "--번호", num, "--저장", "--시트없음", "--결과", OUT])
    # ②
    if re.search(r"(^|\|)\s*머리\s*=", txt.split(":", 1)[1]):
        run(BPY + ["실사3D/가닥보충.py", "--", G + ".blend", G + ".가닥머리.npz", OUT + "/_보충.blend", OUT + "/_보충.npz", "--더", "6000"])
        shutil.move(OUT + "/_보충.blend", G + ".blend"); shutil.move(OUT + "/_보충.npz", G + ".가닥머리.npz")
        run(BPY + ["실사3D/모자머리_정리.py", "--", G + ".blend", G + ".가닥머리.npz"])   # 보충 가닥이 모자 밖으로 나오지 않게 (2026-12-12 3번 탐험모)
    run(BPY + ["실사3D/두피덮개채움.py", "--", G + ".blend", G + ".blend"])   # 정수리·옆·뒤 두피를 짙게 — 가닥이 뜬 머리(올림머리·단발)에서 살색이 비쳤음 (2026-12-15 1번·14번)
    # ③
    run(BPY + ["실사3D/얼굴형_바꾸기.py", "--", G + ".blend", OUT + "/_시트용.blend", "--시트", OUT + "/시트", NM])
def strip(fs, h, dst):
    ims = [Image.open(f).convert("RGB") for f in fs]; ims = [i.resize((int(i.width * h / i.height), h)) for i in ims]
    o = Image.new("RGB", (sum(i.width for i in ims), h)); x = 0
    for i in ims: o.paste(i, (x, 0)); x += i.width
    o.save(dst, quality=90)
if "--이어서" not in a:
    strip([f"{OUT}/시트/{NM}_{i}.png" for i in range(4)], 1120, f"{D}/{NM}_시트.jpg")
    strip([f"{OUT}/시트/{NM}_얼굴{i}.png" for i in range(2)], 900, f"{D}/{NM}_얼굴.jpg")
    shutil.copy(OUT + "/모델값.txt", f"{D}/{NM}.모델값.txt")
# ④
run(BPY + ["실사3D/모델편집기_자료.py", "--", G + ".blend", f"실사3D/모델편집기/m/{num}", "--이름", NM, "--몸만"])
# ④-2 편집기 목록: 그 번호 칸을 만든 모델로(0번 바탕 표시를 지우고) + 입은 옷·머리(outfit) — 글에 없으면 예전 칸 값 그대로(사용자 2026-12-11 '기존에 있는 모델은 의상까지 나오게')
LJ = "실사3D/모델편집기/m/list.json"; L = json.load(open(LJ, encoding="utf-8")); ent = next((e for e in L if e["key"] == num), None)
if ent is None: ent = {"key": num}; L.append(ent); L.sort(key=lambda e: int(e["key"]))
of = dict(ent.get("outfit") or {}); V_ = {k.strip(): v.strip() for k, v in (p_.split("=", 1) for p_ in txt.split(":", 1)[1].split("|") if "=" in p_)}
if V_.get("머리"): of["hair"] = V_["머리"]
if V_.get("머리색"): c_ = V_["머리색"].split(","); of.update(c1=c_[0], c2=c_[1], ratio=float(c_[2]))
if V_.get("옷"): of["clothes"] = V_["옷"].split("+")
if V_.get("머리"): of["hs"] = {k.strip(): float(v) for k, v in (x.split("=", 1) for x in V_.get("머리모양", "").split(",") if "=" in x)}   # 머리 모양 다듬기 값(편집기가 다시 불러옴, 2026-12-16) — 머리를 다시 만들 때 글에 없으면 0
ent.update(name=NM, lib="1", outfit=of); ent.pop("base", None)
json.dump(L, open(LJ, "w", encoding="utf-8"), ensure_ascii=False)
port = "8768"; srv = subprocess.Popen([sys.executable, "-m", "http.server", port], cwd="실사3D/모델편집기", stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    time.sleep(1); npm = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()
    run(["node", "실사3D/모델편집기_기준맞춤.js", f"{ROOT}/실사3D/모델편집기/m/{num}/presets.json", num, port], env=dict(ENV, NODE_PATH=npm))
finally: srv.terminate()
# ⑤
run(BPY + ["실사3D/얼굴세각도.py", "--", G + ".blend", OUT + "/확인"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
strip([f"{OUT}/확인_{i}.png" for i in range(3)], 500, OUT + "/확인.jpg"); print("확인 그림", OUT + "/확인.jpg")
# ⑥
if "--푸시안함" not in a:
    br = subprocess.run(["git", "rev-parse", "--abbrev-ref", "HEAD"], capture_output=True, text=True).stdout.strip()
    files = [G + e for e in (".blend", ".glb", ".가닥머리.npz")] + [f"실사3D/모델편집기/m/{num}/{f}" for f in os.listdir(f"실사3D/모델편집기/m/{num}") if "." in f] + [f"{D}/{NM}_시트.jpg", f"{D}/{NM}_얼굴.jpg", f"{D}/{NM}.모델값.txt", "실사3D/모델편집기/m/list.json"]
    subprocess.run(["git", "add", "-f"] + files, check=True)
    msg = f"{NM} 갱신(모델 편집기 값)\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: {os.environ.get('CLAUDE_SESSION_URL', 'https://claude.ai/code')}"
    if subprocess.run(["git", "diff", "--cached", "--quiet"]).returncode: subprocess.run(["git", "commit", "-q", "-m", msg], check=True)
    def push(ref):
        for t in range(4):
            if subprocess.run(["git", "push", "-q", "origin", ref]).returncode == 0: return True
            time.sleep(2 ** (t + 1))
        return False
    push(br)
    subprocess.run(["git", "fetch", "-q", "origin", "main"], check=True)
    subprocess.run(["git", "checkout", "-q", "-B", "_갱신main", "origin/main"], check=True)
    ok = subprocess.run(["git", "merge", "-q", "--no-edit", br]).returncode == 0 and push("_갱신main:main")
    subprocess.run(["git", "checkout", "-q", br]); subprocess.run(["git", "branch", "-q", "-D", "_갱신main"])
    print("메인 푸시", "됨" if ok else "실패 — 손으로 확인")
print("편집기 아티팩트에 올릴 파일:", " ".join([f"m/{num}/{f}" for f in ("body.json", "body.jpg", "brow.png", "eye.png", "lash.png", "presets.json")] + ["m/list.json", "m/blobs.json"]))
print(f"  몸 자료 body.b64.txt·body.b64.2.txt 는 아티팩트 256MB 한도 때문에 자산 저장소로: .js 이름으로 복사해 asset 업로드 → 받은 /_blob/주소를 실사3D/모델편집기/m/blobs.json 의 'm/{num}/body.b64.txt'·'.2.txt' 에 적음(2026-12-12)")
print(f"  아티팩트 파일 수 한도(512개)도 거의 찼으므로 body.json·presets.json·body.jpg·brow/eye/lash.png 도 자산으로 올리고 blobs.json 에 적음 — 아티팩트 파일로는 m/list.json·m/blobs.json 만 고침(편집기는 getB 로 읽음, 2026-12-14)")
print("끝", NM)
