"""편집기 추가 자료(xlib) 묶음을 이 서버에서 '지금 모델들이 쓰는 것만' 다시 만듦 — 편집기_모델목록.js 로 찍을 때 머리·옷이 빠지지 않게 (사용자 2026-12-15 '편집기 기준으로')
   xlib 묶음(xlib/<종류>_<n>.js)은 아티팩트 자산에만 있고 저장소엔 없음 → m/list.json 의 각 모델 머리·옷 중 xlib 물건만 MPFB data 에서 뽑아
   같은 묶음 이름으로 models/편집기묶음_로컬/<묶음>.js 에 씀 (그 묶음엔 필요한 물건만 들어 있음). 없는 물건의 MakeHuman 묶음은 준비.sh 개인용·전부로 받아야 함
   사용(저장소 맨 위): .supertonic_venv/bin/python 실사3D/편집기_묶음_로컬.py"""
import os, sys, json, glob, subprocess, base64, io
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(ROOT)
DATA = "models/blender_user/extensions/.user/user_default/mpfb/data"; ED = "실사3D/모델편집기"; OUT = "models/편집기묶음_로컬"; TMP = "models/편집기추가_tmp"
X = {e["key"]: e for e in json.load(open(f"{ED}/xlib/list.json", encoding="utf-8"))["items"]}
need = set()
for e in json.load(open(f"{ED}/m/list.json", encoding="utf-8")):
    of = e.get("outfit") or {}
    for it in [of.get("hair")] + (of.get("clothes") or []):
        if it in X: need.add(it)
todo = []
for k in sorted(need):
    kind = X[k]["kind"]; p = next(iter(glob.glob(f"{DATA}/{'hair' if kind == 'hair' else 'clothes'}/{k}/{k}.mhclo")), None)
    if not p: print("MakeHuman 자료 없음(묶음을 받아야 함):", k, X[k]["pack"]); continue
    if not os.path.exists(f"{TMP}/{kind}/{k}.json"): todo.append([kind, k, p])
if todo:
    os.makedirs(TMP, exist_ok=True); lf = f"{TMP}/_목록_로컬.json"; json.dump(todo, open(lf, "w", encoding="utf-8"), ensure_ascii=False)
    subprocess.run([".bpy_venv/bin/python", "-I", "실사3D/모델편집기_자료.py", "--", "models/glb/여자아나운서1.blend", TMP, "--옷만", "_없음", "--기준몸", f"{ED}/m/1/ref", "--목록", lf],
                   env={**os.environ, "BLENDER_USER_RESOURCES": os.path.abspath("models/blender_user")}, check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
def durl(p, q=80):
    im = Image.open(p); fmt = "PNG" if im.mode in ("RGBA", "LA", "P") else "JPEG"; b = io.BytesIO()
    (im if fmt == "PNG" else im.convert("RGB")).save(b, fmt, **({"optimize": True} if fmt == "PNG" else {"quality": q}))
    return f"data:image/{fmt.lower()};base64," + base64.b64encode(b.getvalue()).decode()
packs = {}
for k in sorted(need):
    kind = X[k]["kind"]; d = f"{TMP}/{kind}"; jf = f"{d}/{k}.json"
    if not os.path.exists(jf): print("못 뽑힘:", k); continue
    meta = json.load(open(jf, encoding="utf-8")); b64 = open(f"{d}/{k}.b64.txt").read().strip()
    tex = durl(f"{d}/{meta['tex']}") if meta.get("tex") and os.path.exists(f"{d}/{meta['tex']}") else None
    packs.setdefault(X[k]["b"], {})[k] = {"meta": meta, "b64": b64, "tex": tex}
os.makedirs(OUT, exist_ok=True)
for n, data in packs.items():
    open(f"{OUT}/{n}", "w").write("PAK(" + json.dumps(data, ensure_ascii=False) + ")"); print("묶음", n, len(data), "개")
