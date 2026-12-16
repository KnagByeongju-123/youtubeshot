"""편집기 사진 찍기(편집기_모델목록.js)용: 아티팩트 창고에만 있는 추가 옷 묶음(xlib/*.js)을 이 서버에 필요한 것만 만듦 (2026-12-15)
   편집기_모델목록.js 는 자산 주소(/_blob/…)를 이 서버 파일로 바꿔 주는데, xlib 묶음은 저장소에 없어(깃 제외, 수 GB)
   옷·신발·장신구가 빠진 채 찍혔음 → 찍을 모델이 입은 xlib 옷만 뽑아 같은 이름의 묶음 파일로 둠(실사3D/모델편집기/xlib/<묶음>.js)
   사용(저장소 맨 위): .supertonic_venv/bin/python -X utf8 실사3D/편집기_묶음_로컬.py 1,2,8
   옷 자료(MPFB data)가 없으면 bash 실사3D/준비.sh 개인용(또는 전부) 먼저"""
import os, sys, json, glob, base64, io, subprocess
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(ROOT)
ED = "실사3D/모델편집기"; XL = f"{ED}/xlib"; TMP = "models/편집기추가_tmp"
DATA = "models/blender_user/extensions/.user/user_default/mpfb/data"
nums = sys.argv[1].split(",") if len(sys.argv) > 1 else None
L = json.load(open(f"{ED}/m/list.json", encoding="utf-8")); X = json.load(open(f"{XL}/list.json", encoding="utf-8"))
XI = {i["key"]: i for i in X["items"]}
want = sorted({c for e in L if nums is None or e["key"] in nums for c in e["outfit"].get("clothes", []) + [e["outfit"].get("hair", "")] if c in XI})
print("필요한 추가 물건", want)
todo = []
for k in want:
    it = XI[k]
    if os.path.exists(f"{TMP}/{it['kind']}/{k}.json"): continue
    p = next(iter(glob.glob(f"{DATA}/**/{k}/{k}.mhclo", recursive=True)), None)
    if not p: sys.exit(f"자료 없음: {k} → bash 실사3D/준비.sh 개인용 (또는 전부)")
    todo.append([it["kind"], k, p])
if todo:
    os.makedirs(TMP, exist_ok=True); lf = f"{TMP}/_목록_로컬.json"; json.dump(todo, open(lf, "w", encoding="utf-8"), ensure_ascii=False)
    subprocess.run([".bpy_venv/bin/python", "-I", "실사3D/모델편집기_자료.py", "--", "models/glb/여자아나운서1.blend", TMP, "--옷만", "_없음",
                    "--기준몸", f"{ED}/m/1/ref", "--목록", lf], env={**os.environ, "BLENDER_USER_RESOURCES": os.path.abspath("models/blender_user")},
                   check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
def durl(p):
    im = Image.open(p); fmt = "PNG" if im.mode in ("RGBA", "LA", "P") else "JPEG"; b = io.BytesIO()
    (im if fmt == "PNG" else im.convert("RGB")).save(b, fmt, **({"optimize": True} if fmt == "PNG" else {"quality": 80}))
    return f"data:image/{fmt.lower()};base64," + base64.b64encode(b.getvalue()).decode()
packs = {}
for f in glob.glob(f"{XL}/*.js"):                                     # 전에 만든 로컬 묶음에 보탬
    try: packs[os.path.basename(f)] = json.loads(open(f).read()[4:-1])
    except Exception: pass
for k in want:
    it = XI[k]; d = f"{TMP}/{it['kind']}"; jf = f"{d}/{k}.json"
    if not os.path.exists(jf): print("  못 뽑힘", k); continue
    meta = json.load(open(jf, encoding="utf-8")); b64 = open(f"{d}/{k}.b64.txt").read().strip()
    tex = durl(f"{d}/{meta['tex']}") if meta.get("tex") and os.path.exists(f"{d}/{meta['tex']}") else None
    packs.setdefault(it["b"], {})[k] = {"meta": meta, "b64": b64, "tex": tex}; print("  넣음", k, "→", it["b"])
for n, data in packs.items(): open(f"{XL}/{n}", "w").write("PAK(" + json.dumps(data, ensure_ascii=False) + ")")
print("로컬 묶음", sorted(packs))
