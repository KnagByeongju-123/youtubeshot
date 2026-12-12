"""서버(files2.makehumancommunity.org/asset_packs)의 MakeHuman 자료 전부를 모델 편집기·3D 에 넣기 (사용자 2026-12-12 '서버의 모든걸 적용가능하게 해줘')
   ① 받은 묶음 zip(models/mpfb_dl/*.zip, mat/*.zip) 을 MPFB data 에 풀기 → 3D(얼굴형_바꾸기·모델값_적용)는 이름으로 바로 씀
   ② 모양(target) 묶음 → 커뮤니티모양_설치.py, 재질(피부·눈) → 편집기_재질자료.py
   ③ 편집기에 아직 없는 머리·옷·모자·안경·장신구·속옷·장갑·가면·장비·몸 부위(뿔·꼬리)·눈썹/속눈썹 모양을 기준 몸(m/1/ref)에 맞춰 뽑고
      종류별로 6MB 안팎 묶음(xlib/<종류>_<n>.js)으로 합침 — 편집기 한 판은 파일 511개·256MB 한도라 묶음은 아티팩트 '자료 창고'(assets)에 올림
   ④ 포즈(poses01~05, 시스템 포즈) 목록 → 편집기 '포즈' (3D 에만 들어감)
   사용(저장소 맨 위): python3 실사3D/편집기_추가자료.py [--풀기만] [--다시]
        올린 뒤: python3 실사3D/편집기_추가자료.py --주소 <묶음이름=주소 json>   (xlib/list.json 에 묶음 주소를 적음)"""
import os, sys, glob, json, zipfile, subprocess, base64, io, re, shutil
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(ROOT)
a = sys.argv[1:]
def opt(k, d=None): return a[a.index(k) + 1] if k in a else d
DATA = "models/blender_user/extensions/.user/user_default/mpfb/data"; ED = "실사3D/모델편집기"; XL = f"{ED}/xlib"; os.makedirs(XL, exist_ok=True)
LP = f"{XL}/list.json"
if opt("--주소"):
    L = json.load(open(LP, encoding="utf-8")); U = json.load(open(opt("--주소"), encoding="utf-8"))
    for k, v in U.items(): L["bundles"][k] = v
    json.dump(L, open(LP, "w", encoding="utf-8"), ensure_ascii=False); print("주소 적음", len(U), "남은 빈 주소", [k for k, v in L["bundles"].items() if not v]); sys.exit(0)
SKIPZ = ("mpfb.zip", "visemes", "faceunits")
zips = [z for z in sorted(glob.glob("models/mpfb_dl/*.zip") + glob.glob("models/mpfb_dl/mat/*.zip")) if not any(s in z for s in SKIPZ)]
CAT = {"dress": "드레스", "shirts": "상의", "pants": "하의", "skirts": "하의", "shoes": "신발", "suits": "한 벌·정장", "underwear": "속옷", "hats": "모자", "glasses": "안경",
       "gloves": "장갑", "jewelry": "장신구", "masks": "가면", "equipment": "소품·장비", "bodyparts": "몸 부위(뿔·꼬리·날개)", "cartoon": "만화", "eyebrows01": "눈썹 모양",
       "eyelashes01": "속눈썹 모양", "hair": "머리"}
NAMECAT = [(r"hat|cap|helmet|crown|hood|beret|bonnet|tiara", "모자"), (r"glasses|goggle", "안경"), (r"glove", "장갑"), (r"mask", "가면"), (r"boot|shoe|flat|sandal|heel|sneaker|slipper", "신발"),
           (r"dress|gown|kimono", "드레스"), (r"pants|jeans|shorts|skirt|trouser", "하의"), (r"shirt|top|sweater|jacket|coat|blouse|tank|vest|hoodie", "상의"),
           (r"suit|uniform|overall|robe", "한 벌·정장"), (r"bra|panties|underwear|lingerie|bikini|swim|brief", "속옷"), (r"necklace|earring|ring|bracelet|jewel|chain", "장신구")]
SLUG = {"드레스": "dress", "상의": "top", "하의": "bottom", "신발": "shoes", "한 벌·정장": "suit", "속옷": "under", "모자": "hat", "안경": "glasses", "장갑": "gloves", "장신구": "jewel",
        "가면": "mask", "소품·장비": "equip", "몸 부위(뿔·꼬리·날개)": "body", "만화": "toon", "눈썹 모양": "brow", "속눈썹 모양": "lash", "머리": "hair", "기타": "etc"}
def cat_of(pack, kind, n):
    if kind == "hair": return "머리"
    for k, v in CAT.items():
        if pack.startswith(k) and k not in ("hair",): return v
    for rx, c in NAMECAT:
        if re.search(rx, n, re.I): return c
    return "기타"
items = {}; poses = {}; tz = []
for z in zips:
    pack = os.path.basename(z).split("_cc")[0].replace(".zip", ""); lic = "CC-BY" if re.search(r"cc-?by", z) else "CC0"
    with zipfile.ZipFile(z) as zf:
        names = zf.namelist()
        mark = f"{DATA}/.풀림_{os.path.basename(z)}"
        if "--다시" in a or not os.path.exists(mark): zf.extractall(DATA); open(mark, "w").close(); print("풂", z)
    if any(n.endswith(".target") for n in names) and pack != "makehuman_system_assets": tz.append(z)
    for n in names:
        m = re.match(r"(clothes|hair|eyebrows|eyelashes)/([^/]+)/([^/]+)\.mhclo$", n)
        if m:
            kind = "hair" if m[1] == "hair" else "clothes"; key = m[3]
            items[key] = {"key": key, "kind": kind, "cat": cat_of(pack if m[1] not in ("eyebrows", "eyelashes") else m[1] + "01", kind, key), "path": f"{DATA}/{n}", "pack": pack, "lic": lic}
        m = re.match(r"poses/(.+)\.(bvh|mhpose)$", n)
        if m: poses[os.path.basename(m[1])] = {"key": os.path.basename(m[1]), "path": f"{DATA}/{n}", "pack": pack, "lic": lic}
if "--풀기만" in a: print("묶음", len(zips), "물건", len(items), "포즈", len(poses)); sys.exit(0)
# ② 모양·재질
if tz: subprocess.run(["python3", "실사3D/커뮤니티모양_설치.py"] + tz, check=True, stdout=subprocess.DEVNULL)
subprocess.run(["python3", "실사3D/편집기_재질자료.py"], check=True, stdout=subprocess.DEVNULL)
# ③ 편집기에 없는 것만 뽑기
have = {x["key"] for k in ("hair", "clothes") for x in json.load(open(f"{ED}/m/1/{k}/list.json", encoding="utf-8"))}
new = [it for k, it in sorted(items.items()) if k not in have]
print("편집기에 이미", len(have), "새로", len(new), {c: sum(1 for i in new if i["cat"] == c) for c in sorted({i["cat"] for i in new})})
TMP = "models/편집기추가_tmp"; os.makedirs(TMP, exist_ok=True)
todo = [it for it in new if "--다시" in a or not os.path.exists(f"{TMP}/{it['kind']}/{it['key']}.json")]
for i in range(0, len(todo), 40):                                   # 블렌더 한 번에 40개씩 (메모리)
    part = todo[i:i + 40]; lf = f"{TMP}/_목록.json"
    json.dump([[it["kind"], it["key"], it["path"]] for it in part], open(lf, "w", encoding="utf-8"), ensure_ascii=False)
    subprocess.run([".bpy_venv/bin/python", "-I", "실사3D/모델편집기_자료.py", "--", "models/glb/여자아나운서1.blend", TMP, "--옷만", "_없음", "--기준몸", f"{ED}/m/1/ref", "--목록", lf],
                   env={**os.environ, "BLENDER_USER_RESOURCES": os.path.abspath("models/blender_user")}, check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print("뽑음", min(i + 40, len(todo)), "/", len(todo), flush=True)
def durl(p, q=80):
    im = Image.open(p); fmt = "PNG" if im.mode in ("RGBA", "LA", "P") else "JPEG"; b = io.BytesIO()
    (im if fmt == "PNG" else im.convert("RGB")).save(b, fmt, **({"optimize": True} if fmt == "PNG" else {"quality": q}))
    return f"data:image/{fmt.lower()};base64," + base64.b64encode(b.getvalue()).decode()
def thumb(it):
    t = os.path.splitext(it["path"])[0] + ".thumb"
    if not os.path.exists(t): return None
    try:
        im = Image.open(t).convert("RGB"); im.thumbnail((96, 96)); b = io.BytesIO(); im.save(b, "JPEG", quality=75); return "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode()
    except Exception: return None
for f in glob.glob(f"{XL}/*.js"): os.remove(f)
out = {"items": [], "poses": [], "bundles": {}}; old = json.load(open(LP, encoding="utf-8")) if os.path.exists(LP) else {"bundles": {}}
bufs = {}
def flush(c, force=False):
    b = bufs.get(c)
    if not b or (not force and b["size"] < 6e6): return
    n = f"{SLUG.get(c, 'etc')}_{b['n']}.js"; open(f"{XL}/{n}", "w").write("PAK(" + json.dumps(b["data"], ensure_ascii=False) + ")")
    for k in b["data"]: next(x for x in out["items"] if x["key"] == k)["b"] = n
    out["bundles"][n] = None; bufs[c] = {"n": b["n"] + 1, "data": {}, "size": 0}
for it in new:
    d = f"{TMP}/{it['kind']}"; jf = f"{d}/{it['key']}.json"
    if not os.path.exists(jf): print("  못 뽑힘", it["key"]); continue
    meta = json.load(open(jf, encoding="utf-8")); b64 = open(f"{d}/{it['key']}.b64.txt").read().strip()
    tex = durl(f"{d}/{meta['tex']}") if meta.get("tex") and os.path.exists(f"{d}/{meta['tex']}") else None
    c = it["cat"]; bufs.setdefault(c, {"n": 0, "data": {}, "size": 0}); rec = {"meta": meta, "b64": b64, "tex": tex}
    bufs[c]["data"][it["key"]] = rec; bufs[c]["size"] += len(b64) + len(tex or "")
    out["items"].append({"key": it["key"], "kind": it["kind"], "cat": c, "lic": it["lic"], "pack": it["pack"], "thumbUrl": thumb(it)}); flush(c)
for c in list(bufs): flush(c, True)
for k, p in sorted(poses.items()):
    t = os.path.splitext(p["path"])[0] + ".thumb"; th = None
    if os.path.exists(t):
        try:
            im = Image.open(t).convert("RGB"); im.thumbnail((96, 96)); b = io.BytesIO(); im.save(b, "JPEG", quality=75); th = "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode()
        except Exception: pass
    out["poses"].append({"key": k, "pack": p["pack"], "lic": p["lic"], "thumbUrl": th})
json.dump(out, open(LP, "w", encoding="utf-8"), ensure_ascii=False)
print("편집기 추가 물건", len(out["items"]), "포즈", len(out["poses"]), "묶음", len(out["bundles"]))
for f in sorted(glob.glob(f"{XL}/*.js")): print(" ", os.path.basename(f), os.path.getsize(f) // 1048576, "MB")
