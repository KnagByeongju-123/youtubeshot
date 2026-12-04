# -*- coding: utf-8 -*-
"""인기곡 패턴 재기 (사용자 2026-12-04 '인기 음악 패턴을 활용 가능한 오픈소스')
   자료: McGill Billboard 화음 자료 2.0(빌보드 Hot 100 곡 890곡의 화음·구간, CC0 — 인용: Burgoyne·Wild·Fujinaga, ISMIR 2011)
   받기: curl -L -o c.tgz "https://www.dropbox.com/s/2lvny9ves8kns4o/billboard-2.0-salami_chords.tar.gz?dl=1"; mkdir d; tar xzf c.tgz -C d
   사용: python3 실사3D/인기곡패턴_분석.py   (그 폴더에서, d/ 아래 salami_chords.txt 를 읽음)
   잼: 단조·장조 곡에 흔한 4마디 화음 진행(로마 숫자), 빠르기, 첫 후렴 시각, 후렴 횟수"""
import glob, re, collections, statistics as st
N = {"C":0,"C#":1,"Db":1,"D":2,"D#":3,"Eb":3,"E":4,"Fb":4,"F":5,"E#":5,"F#":6,"Gb":6,"G":7,"G#":8,"Ab":8,"A":9,"A#":10,"Bb":10,"B":11,"Cb":11,"B#":0}
RN = ["i","bII","II","bIII","III","IV","#IV","V","bVI","VI","bVII","VII"]
def rn(ch, ton):
    if ch in ("N","X","&pause","*") or ":" not in ch: return None
    r, q = ch.split(":",1); r = r.split("/")[0]
    if r not in N: return None
    iv = (N[r]-ton) % 12; mi = q.startswith("min") or q.startswith("hdim") or q.startswith("dim")
    s = RN[iv]; s = s.lower() if mi else s.upper().replace("B","b")
    return s
loops = {"단조": collections.Counter(), "장조": collections.Counter()}; first_ch=[]; bpms=[]; intro=[]; nch=[]; modes=collections.Counter(); hookrep=[]
for f in glob.glob("d/**/salami_chords.txt", recursive=True):
    L = open(f, encoding="utf-8", errors="ignore").read().splitlines()
    ton = None; met = "4/4"
    for l in L:
        if l.startswith("# tonic:"): ton = N.get(l.split(":")[1].strip())
        if l.startswith("# metre:"): met = l.split(":")[1].strip()
    if ton is None: continue
    rows = []
    for l in L:
        if l.startswith("#") or not l.strip(): continue
        p = l.split("\t");
        try: t = float(p[0])
        except: continue
        rows.append((t, p[1]))
    bars = []; sec = None; chorus_t = None; nchor = 0
    for i, (t, s) in enumerate(rows):
        m_ = re.search(r",\s*([a-z\-_ ]+),", "," + s)
        for lab in re.findall(r"(?:^|, )(intro|verse|chorus|pre-chorus|bridge|outro|refrain|solo|instrumental)", s):
            sec = lab
            if lab in ("chorus","refrain"):
                nchor += 1
                if chorus_t is None: chorus_t = t
        segs = re.findall(r"\|([^|]+)", s.split("|",1)[0] and "|" + s.split("|",1)[1] if "|" in s else "")
        bb = [x.strip() for x in re.findall(r"\|\s*([^|]*?)\s*(?=\|)", s)]
        if bb and i + 1 < len(rows) and met == "4/4":
            dt = (rows[i+1][0] - t) / len(bb)
            if 1.0 < dt < 4.5: bpms.append(240 / dt)
        for b in bb:
            c = b.split()[0] if b.split() else "N"; bars.append(rn(c, ton))
    if not bars: continue
    tonic_q = collections.Counter(b for b in bars if b in ("i","I"))
    mode = "단조" if tonic_q["i"] > tonic_q["I"] else "장조"; modes[mode] += 1
    if chorus_t is not None: first_ch.append(chorus_t); nch.append(nchor)
    seq = [b for b in bars if b]
    for k in range(len(seq) - 3):
        w = tuple(seq[k:k+4])
        if len(set(w)) >= 3: loops[mode][w] += 1
print("곡 수", sum(modes.values()), dict(modes))
print("빠르기(4/4) 중간값 %.0f, 가운데 절반 %.0f~%.0f" % (st.median(bpms), *st.quantiles(bpms, n=4)[0::2]))
print("첫 후렴 시작(초) 중간값 %.0f, 가운데 절반 %.0f~%.0f, 후렴 있는 곡 %d" % (st.median(first_ch), *st.quantiles(first_ch, n=4)[0::2], len(first_ch)))
print("후렴 반복 횟수 중간값", st.median(nch))
for md in ("단조", "장조"):
    print(md, "가장 흔한 4마디 화음 진행(서로 다른 화음 3개 이상):")
    for w, c in loops[md].most_common(12): print("   ", "-".join(w), c)
