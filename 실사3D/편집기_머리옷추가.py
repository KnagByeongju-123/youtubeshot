"""사용자가 올린 MakeHuman 머리·옷 파일을 모든 모델이 쓰는 목록에 정식으로 넣기
(사용자 2026-12-11 '의상이나 머리스타일은 오프라인파일 업로드가능하게, 한 종류의 머리스타일의 경우 파일이 여러개임')

  한 폴더에 한 가지(또는 여러 가지) 머리·옷의 파일을 원래 이름으로 넣고:
    .mhclo(몸에 붙는 자리) · .obj(모양) · .mhmat(재질) · 그림(.png/.jpg) · .thumb(미리보기)
  python -X utf8 실사3D/편집기_머리옷추가.py <폴더> [--종류 머리|옷] [--목록만]
  → ① MPFB 자료 폴더 models/blender_user/.../mpfb/data/<hair|clothes>/<이름>/ 에 복사 (3D 모델 '갱신'·모델값_적용 에서 바로 씀, 깃에는 git add -f)
    ② 편집기 자료 실사3D/모델편집기/m/1/<hair|clothes>/<이름>.* (기준 몸에 맞춰, 모델편집기_자료.py --기준몸) + list.json 에 추가
  Claude 대화에 올린 그림은 이름이 image.png 로 바뀌므로, 먼저 .mhmat 에 적힌 이름(diffuseTexture·normalmapTexture …)으로 바꿔 둠.
  편집기의 '내 파일 올리기'는 그 브라우저에만 저장 — 이 프로그램은 모든 사람·모든 모델이 쓰게 정식 목록에 넣는 것."""
import sys, os, re, json, shutil, subprocess, glob
a = sys.argv[1:]
def opt(k, d=None): return a[a.index(k) + 1] if k in a else d
src = os.path.abspath(a[0]); HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
MR = os.path.abspath(opt("--저장소", ROOT))   # models/·.bpy_venv 가 있는 곳(얇게 받은 작업 폴더에서 돌릴 때)
RES = os.path.join(MR, "models", "blender_user"); DATA = os.path.join(RES, "extensions", ".user", "user_default", "mpfb", "data")
ED = os.path.join(ROOT, "실사3D", "모델편집기", "m", "1"); BL = os.path.join(MR, "models", "glb", "여자아나운서1.blend")
files = {f.lower(): os.path.join(src, f) for f in os.listdir(src)}
done = []
for mh in sorted(glob.glob(os.path.join(src, "*.mhclo"))):
    t = open(mh, encoding="utf-8", errors="replace").read(); stem = os.path.splitext(os.path.basename(mh))[0]
    f = lambda k: (re.search(r"^\s*" + k + r"\s+(.+?)\s*$", t, re.M) or [None, None])[1]
    kind = {"머리": "hair", "옷": "clothes"}.get(opt("--종류"), "hair" if re.search(r"^\s*tag\s+hair\s*$", t, re.M | re.I) or "hair" in stem.lower() else "clothes")
    need = [f("obj_file"), f("material")]
    mt = files.get((f("material") or "").lower())
    if mt: need += re.findall(r"^\s*\w+Texture\s+(.+?)\s*$", open(mt, encoding="utf-8", errors="replace").read(), re.M)
    miss = [n for n in need if n and os.path.basename(n).lower() not in files]
    if miss: print("빠진 파일", stem, miss, "— 이름을 .mhmat/.mhclo 에 적힌 대로 맞춰 주세요"); continue
    dst = os.path.join(DATA, kind, stem); os.makedirs(dst, exist_ok=True)
    for n in [os.path.basename(mh)] + [os.path.basename(x) for x in need if x] + [stem + ".thumb"]:
        p = files.get(n.lower())
        if p: shutil.copy(p, os.path.join(dst, n))
    print("MPFB 자료에 넣음", kind, stem, "→", dst); done.append((kind, stem))
if not done: sys.exit("넣은 것이 없습니다")
if "--목록만" not in a:
    tmp = os.path.join("/tmp", "편집기추가_" + str(os.getpid()))
    for kind in ("hair", "clothes"):
        names = [s for k, s in done if k == kind]
        if not names: continue
        subprocess.run([os.path.join(MR, ".bpy_venv", "bin", "python"), "-I", "-u", os.path.join(HERE, "모델편집기_자료.py"), "--", BL, os.path.join(tmp, "x"),
                        "--머리만" if kind == "hair" else "--옷만", ",".join(names), "--기준몸", os.path.join(ED, "ref")], check=True, cwd=MR,
                       env={**os.environ, "BLENDER_USER_RESOURCES": RES})
        L = json.load(open(os.path.join(ED, kind, "list.json"), encoding="utf-8"))
        for n in names:
            for p in glob.glob(os.path.join(tmp, "x", kind, n + "*")): shutil.copy(p, os.path.join(ED, kind))
            if os.path.exists(os.path.join(ED, kind, n + ".json")):
                L = [x for x in L if x["key"] != n] + [{"key": n, "thumb": n + "_t.jpg" if os.path.exists(os.path.join(ED, kind, n + "_t.jpg")) else None}]
                print("편집기 목록에 넣음", kind, n)
        L.sort(key=lambda x: x["key"]); json.dump(L, open(os.path.join(ED, kind, "list.json"), "w", encoding="utf-8"), ensure_ascii=False)
    shutil.rmtree(tmp, ignore_errors=True)
print("끝 — 깃: git add -f", " ".join(os.path.relpath(os.path.join(DATA, k, s), MR) for k, s in done), "+ 실사3D/모델편집기/m/1/<hair|clothes>/<이름>.* ; 아티팩트에도 그 파일과 list.json 을 올림")
