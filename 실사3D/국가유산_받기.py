# -*- coding: utf-8 -*-
"""국가유산청 실측모델(공공데이터포털)을 이 서버에서 바로 받기 (사용자 2026-12-10 — 예전엔 사용자가 PC 에서 받아 올려 줬음)
사용: python3 실사3D/국가유산_받기.py <데이터번호> [<데이터번호> ...]   예) 15114670 (창덕궁 애련정)
      python3 실사3D/국가유산_받기.py 목록 [낱말]                    → '실측모델링' 검색 결과 번호·이름
결과: models/국가유산/<번호>_<이름>/ 에 zip 을 풀고(파일 이름 cp949 바로잡음), 저용량 OBJ 경로를 보여 줌
순서(다운로드 버튼이 하는 일): selectFileDataDownload.do(번호·uddi) → atchFileId → check-limit.json → fileDownload.do
라이선스: 페이지의 '이용허락범위'를 함께 적음 — 공공누리 제1유형(출처표시)이면 수익 영상 가능, 설명란 "무대: <이름> 실측모델 (국가유산청, 공공누리 제1유형)"
data.go.kr 은 프록시에서 가끔 끊김 → 몇 번 다시 시도함
"""
import sys, os, re, json, time, zipfile, html, subprocess, urllib.parse
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "models", "국가유산")
CJ = os.path.join("/tmp", "data_go_kr_쿠키.txt")
UA = ["-A", "Mozilla/5.0", "-c", CJ, "-b", CJ, "-H", "X-Requested-With: XMLHttpRequest"]

def curl(*args, tries=5):
    for k in range(tries):
        r = subprocess.run(["curl", "-sL", "--connect-timeout", "20", "--max-time", "1800" if "-o" in args else "60", *UA, *args], capture_output=True)
        if r.returncode == 0 and (r.stdout or "-o" in args): return r.stdout
        time.sleep(3 * (k + 1))
    raise SystemExit("받기 실패: " + " ".join(args[-1:]))

def page(no):
    s = curl(f"https://www.data.go.kr/data/{no}/fileData.do").decode("utf-8", "ignore")
    uddi = re.search(r"fn_fileDataDown\('\d+',\s*'([^']+)'", s).group(1)
    name = re.search(r"<title>(.*?)</title>", s, re.S); name = html.unescape(name.group(1)).split("|")[0].strip() if name else str(no)
    lic = re.search(r"공공저작물\s*:\s*[^<\"]{0,30}", s); lic = lic.group(0).strip() if lic else "확인 못 함"
    return uddi, name, lic

def get(no):
    uddi, name, lic = page(no)
    safe = re.sub(r"[^\w가-힣]+", "_", name.replace("국가유산청_", "")).strip("_")
    d = os.path.join(OUT, f"{no}_{safe}"); os.makedirs(d, exist_ok=True); z = os.path.join(d, "원본.zip")
    print(f"{no} {name} | {lic}", flush=True)
    if not (os.path.exists(z) and zipfile.is_zipfile(z)):
        j = json.loads(curl("-H", f"Referer: https://www.data.go.kr/data/{no}/fileData.do", "-X", "POST", "https://www.data.go.kr/tcs/dss/selectFileDataDownload.do", "--data",
                            urllib.parse.urlencode({"publicDataDetailPk": uddi, "publicDataPk": no, "atchFileId": "", "fileDetailSn": 1,
                                                    "publicDataTyCode": "PR0051", "url": "/tcs/dss/selectFileDataDownload.do"})))
        aid = re.search(r"FILE_\d+", json.dumps(j)).group(0)
        f = f"atchFileId={aid}&fileDetailSn=1"
        try: curl("-X", "POST", "https://www.data.go.kr/cmm/cmm/check-limit.json", "-d", f, tries=3)
        except SystemExit: print("  (check-limit 응답 없음 — 그냥 받아 봄)", flush=True)
        part = z + ".part"
        for k in range(10):     # 끊기면 이어 받기(-C -)
            subprocess.run(["curl", "-sL", "--connect-timeout", "20", "--max-time", "1800", "-C", "-", *UA, "-o", part,
                            f"https://www.data.go.kr/cmm/cmm/fileDownload.do?{f}&dataNm=data"])
            if os.path.exists(part) and zipfile.is_zipfile(part): os.replace(part, z); break
            print(f"  끊김 — 이어 받기 {k+1} ({os.path.getsize(part)/1e6 if os.path.exists(part) else 0:.0f}MB)", flush=True); time.sleep(5)
        else: raise SystemExit("받기 실패(10번): " + str(no))
    for i in zipfile.ZipFile(z).infolist():      # 압축 안 이름이 cp949 → 바로잡아 풂
        n = i.filename
        try: n = n.encode("cp437").decode("cp949")
        except Exception: pass
        p = os.path.join(d, n)
        if i.is_dir(): os.makedirs(p, exist_ok=True); continue
        os.makedirs(os.path.dirname(p), exist_ok=True)
        if not os.path.exists(p):
            with open(p, "wb") as w: w.write(zipfile.ZipFile(z).read(i))
    objs = [os.path.join(r, f) for r, _, fs in os.walk(d) for f in fs if f.lower().endswith((".obj", ".fbx"))]
    with open(os.path.join(d, "출처.txt"), "w") as w: w.write(f"{name}\n공공데이터포털 {no}\n{lic}\n")
    print(f"  → {d}  ({os.path.getsize(z)/1e6:.0f}MB)\n  OBJ: " + "\n       ".join(sorted(objs)), flush=True)

if sys.argv[1] == "목록":
    w = sys.argv[2] if len(sys.argv) > 2 else ""
    seen = {}
    for p in range(1, 9):
        s = curl("https://www.data.go.kr/tcs/dss/selectDataSetList.do?dType=FILE&keyword=" + urllib.parse.quote("실측모델링 " + w)
                 + f"&currentPage={p}&perPage=40&sort=updtDt").decode("utf-8", "ignore")
        got = re.findall(r'href="/data/(\d{8})/fileData\.do">(.*?)</a>', s, re.S)
        if not got: break
        for k, t in got: seen[k] = html.unescape(re.sub(r"<[^>]+>|\s+", " ", t)).strip()
        time.sleep(2)
    for k, t in sorted(seen.items(), key=lambda x: x[1]): print(k, t)
else:
    for no in sys.argv[1:]: get(no)
