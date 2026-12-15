"""사진으로 모델 만들기 — AI 로 만든 정면 얼굴 사진(격자선 있어도 됨) 한 장 → 그 얼굴 비율·피부의 새 모델 (사용자 2026-12-12 '이미지로 모델편집방법을 메인에 푸쉬')
   ① 사진맞춤.cjs: 모델 편집기 '인물 분석'을 브라우저에서 자동으로(격자 대조 → 하나씩 좁혀 찾기 → 사진 비율 → 눈썹 높이) → 모델값 글
   ② 코 밑 접힘 막기: 코를 많이 내리고 입을 많이 올리면 코 밑이 윗입술에 눌려 주름 줄이 생김(4번, 2026-12-12) → 코 내림 ≤0.3·입 올림 ≤0.1·윗입술 두께 ≤0.3·코 길이 ≤0.7
   ③ 모델갱신.py '모델값(여자모델N번·<바탕>번바탕)': 3D 모델·가닥 머리·GLB·시트·편집기 자료·main 푸시
   ④ 얼굴피부_입히기.py: 같은 사진의 피부를 얼굴에 굽기(코 밑은 바탕 피부 결) → 다시 모델갱신(피부=)
   그다음 Claude 가: 편집기 아티팩트에 m/N 파일·몸 자료(자산 저장소, m/blobs.json) 올림 → 참고 사진과 모델 얼굴을 나란히 보냄
   이 사진은 AI 로 만든 얼굴이 기본 — 실제 사람은 그 사람이 직접 요청·동의한 경우에만(개인 소장, 공개·수익 영상엔 쓰지 않음, 사용자 2026-12-15). 비율만 맞추고 사진을 그대로 붙이지 않음(피부 결·색만)
   사용(저장소 맨 위에서): .supertonic_venv/bin/python -X utf8 실사3D/사진으로_모델만들기.py <얼굴 사진> --번호 N
        [--바탕 0] [--머리 rehmanpolanski_hair_bun_brown] [--머리색 #1e140e,#4a2e1c,0.25] [--옷 toigo_keyhole_neck_dress+toigo_flats]
        [--옆 코끝x,y,뒤통수x,y](정면·옆모습 시트: 옆모습 두 점 픽셀 → 머리 앞뒤 두께도) [--정수리 y] [--머리너비 px 또는 skull=0.72,jaw2=0.41](선 그림: 정수리 높이 픽셀·머리 옆선·턱 너비) [--피부없음] [--맞춤만](모델값 글까지만) [--푸시안함]
   여러 장 동시에: ①은 포트를 달리해(--포트) 함께 돌려도 되지만, ③④는 git 커밋이 겹치므로 한 장씩 차례로"""
import sys, os, re, subprocess, time
a = sys.argv[1:]
def opt(k, d=None): return a[a.index(k) + 1] if k in a else d
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(ROOT)
photo = os.path.abspath(a[0]); num = opt("--번호"); assert num, "--번호 N 이 필요함"
base = opt("--바탕", "0"); port = opt("--포트", "8767")
OUT = f"output/사진모델/{num}번"; os.makedirs(OUT, exist_ok=True)
PY = [".supertonic_venv/bin/python", "-X", "utf8"]
def run(cmd, **k): print("▶", " ".join(cmd)[:200], flush=True); subprocess.run(cmd, check=True, **k)

# ① 편집기 자동 맞춤
srv = subprocess.Popen([sys.executable, "-m", "http.server", port], cwd="실사3D/모델편집기", stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    time.sleep(1); npm = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()
    run(["node", "실사3D/사진맞춤.cjs", photo, base, f"{ROOT}/{OUT}/맞춤.png", port] + [opt("--옆", ""), opt("--정수리", "")] + ([opt("--머리너비")] if opt("--머리너비") else []), env=dict(os.environ, NODE_PATH=npm))
finally: srv.terminate()
txt = open(f"{OUT}/맞춤.txt", encoding="utf-8").read().strip()

# ② 코 밑 접힘 막기 + 머리·옷
CAP = {"nose-trans-down": 0.3, "mouth-trans-up": 0.1, "mouth-upperlip-volume-incr": 0.3, "nose-scale-vert-incr": 0.7}
def cap(m):
    k, v = m.group(1), float(m.group(2)); return f"{k}={min(v, CAP[k]) if k in CAP else m.group(2)}"
head, body = txt.split(":", 1)
parts = [p.strip() for p in body.split("|")]
parts = [re.sub(r"([\w-]+)=(-?[\d.]+)", cap, p) if p.startswith("모양=") else p for p in parts]
SET = {"머리": opt("--머리", "rehmanpolanski_hair_bun_brown"), "머리색": opt("--머리색", "#1e140e,#4a2e1c,0.25"), "옷": opt("--옷", "toigo_keyhole_neck_dress+toigo_flats")}
parts = [p for p in parts if p.split("=", 1)[0].strip() not in SET] + [f"{k}={v}" for k, v in SET.items()]
txt = f"모델값(여자모델{num}번·{base}번바탕): " + " | ".join(parts)
open(f"{OUT}/모델값.txt", "w", encoding="utf-8").write(txt); print("모델값 글", f"{OUT}/모델값.txt")
if "--맞춤만" in a: sys.exit(0)

# ③ 모델 만들기 ④ 피부
push = ["--푸시안함"] if "--푸시안함" in a else []
run(PY + ["실사3D/모델갱신.py", txt, "--번호", num] + push)
if "--피부없음" not in a:
    run(PY + ["실사3D/얼굴피부_입히기.py", photo, "--번호", num] + (["--푸시안함"] if push else []))
print("끝", f"여자모델{num}번", "— 편집기 아티팩트에 m/%s 올리기·참고 사진과 비교는 Claude 가" % num)
