"""얼굴 피부 꾸미기 — AI 로 만든 정면 얼굴 사진을 3D 얼굴에 비춰 피부 그림으로 굳힘 (사용자 2026-12-11 '블렌더 사진 비추기 + 굽기', '모델만들기에서 이 기능도 넣어줘. 얼굴피부텍스쳐 꾸미기로')
   ① 얼굴피부/찍기.py(블렌더): 모델 얼굴 정면 사진 + 몸 그물 자료 + 지금 피부 그림
   ② 얼굴피부/점찾기.py(MediaPipe, .mp_venv): 사진·모델 얼굴 점 478개
   ③ 얼굴피부/굽기.py: 점을 맞춰 사진을 피부 그림에 굽기(그림자·사진 눈썹 빼고, 남은 립스틱은 사진 입술 색)
   ④ --시험: 모델을 바꾸지 않고 전·후 세 각도 비교(output/피부/N번/비교.jpg) — 사용자에게 먼저 보여 줌
      (없으면) 모델갱신.py "모델값(여자모델N번): 피부=<그림>" → 모델·GLB·시트·편집기 자료·main 푸시
   바탕은 사진을 입히기 전 피부(models/glb/여자아나운서N.피부원본.png, 처음 입힐 때 만들어 둠) — 몇 번을 다시 입혀도 사진이 겹쳐 쌓이지 않음
   편집기 '얼굴 → 피부 꾸미기' 탭이 사진 주문 글(프롬프트)·사진 검사를 맡음
   사용(저장소 맨 위에서): .supertonic_venv/bin/python -X utf8 실사3D/얼굴피부_입히기.py <정면 사진> --번호 N [--시험] [--사진눈썹] [--눈썹그리기] [--푸시안함]
   --눈썹그리기: 사진 눈썹을 두 눈동자 기준 같은 자리·크기로 피부에 그림 → 3D 눈썹은 모델값 '눈썹=없음' 으로 지움"""
import sys, os, subprocess, shutil, base64
from PIL import Image
a = sys.argv[1:]
def opt(k, d=None): return a[a.index(k) + 1] if k in a else d
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(ROOT)
photo_in = os.path.abspath(a[0]); num = opt("--번호"); assert num, "--번호 N 이 필요함"
G = f"models/glb/여자아나운서{num}"; assert os.path.exists(G + ".blend"), G + ".blend 없음"
OUT = f"output/피부/{num}번"; os.makedirs(OUT, exist_ok=True)
ENV = dict(os.environ, BLENDER_USER_RESOURCES=f"{ROOT}/models/blender_user"); BPY = [".bpy_venv/bin/python", "-I"]
def run(cmd, **k): k.setdefault("env", ENV); print("▶", " ".join(cmd)[:200], flush=True); subprocess.run(cmd, check=True, **k)

# 얼굴 점 찾기 도구(.mp_venv, 처음 한 번 설치) + 모델 파일(편집기에 넣어 둔 것을 풀어 씀)
MPV = ".mp_venv/bin/python"
if not os.path.exists(MPV):
    run(["python3.12", "-m", "venv", ".mp_venv"]); run([".mp_venv/bin/pip", "install", "-q", "mediapipe", "opencv-python-headless", "numpy", "scipy"])
TASK = "models/face_landmarker.task"
if not os.path.exists(TASK):
    os.makedirs("models", exist_ok=True)
    open(TASK, "wb").write(base64.b64decode(open("실사3D/모델편집기/mp/face_landmarker.b64.txt").read().strip()))

photo = OUT + "/사진.png"; Image.open(photo_in).convert("RGB").save(photo)
run(BPY + ["실사3D/얼굴피부/찍기.py", "--", G + ".blend", OUT])
run([MPV, "-I", "실사3D/얼굴피부/점찾기.py", TASK, photo, OUT + "/model_front.png"])
base = G + ".피부원본.png"
if not os.path.exists(base): shutil.copy(OUT + "/skin_now.png", base); print("사진 입히기 전 피부를 남김:", base)
D = "등장인물/동양여성_MakeHuman/피부"; os.makedirs(D, exist_ok=True); skin = f"{D}/여자모델{num}번_피부.png"
run([MPV, "-I", "실사3D/얼굴피부/굽기.py", OUT, photo, base, skin] + [k for k in ("--사진눈썹", "--눈썹그리기") if k in a])
Image.open(photo).convert("RGB").resize((768, 768)).save(f"{D}/여자모델{num}번_피부사진.jpg", quality=90)   # 어떤 사진으로 입혔는지 기록

def strip(fs, h, dst):
    def rgb(f):
        i = Image.open(f).convert("RGBA"); w = Image.new("RGBA", i.size, (255, 255, 255, 255)); w.alpha_composite(i); return w.convert("RGB")   # 투명 배경 → 흰색(검게 나왔음)
    ims = [rgb(f) for f in fs]; ims = [i.resize((int(i.width * h / i.height), h)) for i in ims]
    o = Image.new("RGB", (sum(i.width for i in ims), h)); x = 0
    for i in ims: o.paste(i, (x, 0)); x += i.width
    o.save(dst, quality=90)
if "--시험" in a:
    run(BPY + ["실사3D/얼굴형_바꾸기.py", "--", G + ".blend", OUT + "/_시험.blend", "--피부그림", skin])
    run(BPY + ["실사3D/얼굴세각도.py", "--", G + ".blend", OUT + "/전"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    run(BPY + ["실사3D/얼굴세각도.py", "--", OUT + "/_시험.blend", OUT + "/후"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    strip([f"{OUT}/전_{i}.png" for i in range(3)], 450, OUT + "/_전.jpg"); strip([f"{OUT}/후_{i}.png" for i in range(3)], 450, OUT + "/_후.jpg")
    t, b = Image.open(OUT + "/_전.jpg"), Image.open(OUT + "/_후.jpg"); o = Image.new("RGB", (t.width, t.height * 2)); o.paste(t, (0, 0)); o.paste(b, (0, t.height)); o.save(OUT + "/비교.jpg", quality=90)
    print("비교 그림(위 = 지금, 아래 = 사진 피부)", OUT + "/비교.jpg"); print("피부 그림", skin)
else:
    extra = ["--푸시안함"] if "--푸시안함" in a else []
    subprocess.run(["git", "add", "-f", skin, f"{D}/여자모델{num}번_피부사진.jpg", base], check=False)
    run([".supertonic_venv/bin/python", "-X", "utf8", "실사3D/모델갱신.py", f"모델값(여자모델{num}번): 피부={skin}", "--번호", num] + extra, env=os.environ)
