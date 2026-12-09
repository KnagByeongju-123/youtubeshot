"""건반 코드 연주법 (사용자 2026-12-09 '코드 연주법을 익혀야 할 건데') — 블렌더 없이 쓰는 순수 계산. 오르간자세.py 가 불러 씀
   실제 건반 연주자가 하는 방식대로:
   · 코드 이름 → 구성음: C · Cm · C7 · Cmaj7 · Cm7 · Cdim · Caug · Csus4 · Csus2 · C6 · Cadd9 · C/E(자리바꿈 베이스)
   · 오른손 = 가까운 자리(한 옥타브 안) 3~4음. 자리바꿈(기본·1전위·2전위) 중 **앞 코드에서 손이 가장 덜 움직이는 것**을 고름(보이스 리딩), 오른손 음역 --오른범위 E3~C5 안
   · 손가락 번호(1 = 엄지 … 5 = 새끼, 피아노 교본 표준):
       오른손 3음: 기본 위치 1-3-5 · 1전위(3도 위가 4도) 1-2-5 · 2전위(아래가 4도) 1-3-5
       오른손 4음(7th): 1-2-3-5, 왼손 3음: 5-3-1 · 1전위 5-3-1 · 2전위 5-2-1, 왼손 4음: 5-3-2-1
       왼손 베이스 패턴: 근음+5도(5-1) · 근음 옥타브(5-1) · 근음만(5)
   · 왼손 베이스는 C2~C3(--왼범위), 오른손과 겹치지 않게
   · 반주 꼴: 막음(block, 박마다 세 음 함께) · 분산(arpeggio 1-3-5-3) · 오르간 지속(한 마디 내내 누르고, 다음 코드로 바뀌기 직전에 손을 뗌)
   python -X utf8 실사3D/건반_코드.py C Am F G7     → 코드마다 오른손·왼손 음과 손가락"""
import sys, re
NAMES = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
QUAL = {"": (0, 4, 7), "m": (0, 3, 7), "7": (0, 4, 7, 10), "maj7": (0, 4, 7, 11), "M7": (0, 4, 7, 11), "m7": (0, 3, 7, 10),
        "dim": (0, 3, 6), "aug": (0, 4, 8), "sus4": (0, 5, 7), "sus2": (0, 2, 7), "6": (0, 4, 7, 9), "m6": (0, 3, 7, 9), "add9": (0, 4, 7, 14),
        "dim7": (0, 3, 6, 9), "m7b5": (0, 3, 6, 10)}
def pc(s):
    acc = {"#": 1, "b": -1}.get(s[1:2], 0); return (NAMES[s[0]] + acc) % 12
def midi(s):
    acc = {"#": 1, "b": -1}.get(s[1:2], 0); return 12 * (int(s[2 if acc else 1:]) + 1) + NAMES[s[0]] + acc
def name(m):
    return ["C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B"][m % 12] + str(m // 12 - 1)
def parse(sym):
    """'Am7/G' → (근음 pc, 구성 간격들, 베이스 pc)"""
    m_ = re.match(r"^([A-G][#b]?)([^/]*)(?:/([A-G][#b]?))?$", sym.strip())
    if not m_: raise ValueError(f"코드 이름을 못 읽음: {sym}")
    root, q, bass = m_.groups(); q = q or ""
    if q not in QUAL: raise ValueError(f"모르는 코드 꼴: {q} (쓸 수 있는 것: {', '.join(k or '장3화음' for k in QUAL)})")
    return pc(root), QUAL[q], pc(bass) if bass else pc(root)
def voicings(sym, lo, hi):
    """오른손 가까운 자리: 모든 자리바꿈 × 옥타브 중 lo~hi 안 (9도 있는 add9 는 한 옥타브 안으로 접음)"""
    r, iv, _ = parse(sym); pcs = sorted({(r + i) % 12 for i in iv}, key=lambda p: (p - r) % 12)
    out = []
    for inv in range(len(pcs)):
        order = pcs[inv:] + pcs[:inv]
        for base in range(lo - 12, hi + 1):
            if base % 12 != order[0]: continue
            ns = [base]
            for p in order[1:]:
                n = ns[-1] + 1
                while n % 12 != p: n += 1
                ns.append(n)
            if ns[0] >= lo and ns[-1] <= hi and ns[-1] - ns[0] <= 12: out.append((inv, ns))
    return out
def rh_fingers(ns):
    if len(ns) >= 4: return [1, 2, 3, 5][:len(ns)] if len(ns) == 4 else [1, 2, 3, 4, 5][:len(ns)]
    a, b = ns[1] - ns[0], ns[2] - ns[1]
    return [1, 2, 5] if b >= 5 else [1, 3, 5]                     # 위가 4도 이상 벌어지면(1전위) 1-2-5
def lh_fingers(ns):
    if len(ns) == 1: return [5]
    if len(ns) == 2: return [5, 1]
    if len(ns) >= 4: return [5, 3, 2, 1][:len(ns)]
    a, b = ns[1] - ns[0], ns[2] - ns[1]
    return [5, 2, 1] if a >= 5 else [5, 3, 1]                     # 아래가 4도 이상(2전위)이면 5-2-1
def bass(sym, lo, hi, pattern="근음5도"):
    r, _, bp = parse(sym)
    b = next(n for n in range(lo, hi + 1) if n % 12 == bp)
    if pattern == "근음": return [b]
    if bp != r: return [b, b + 12]                                # 자리바꿈 베이스(C/E): 베이스 음 옥타브(5도가 코드 밖일 수 있음)
    if pattern == "옥타브": return [b, b + 12]
    return [b, b + 7]
def plan(chords, rlo="E3", rhi="C5", llo="C2", lhi="B2", pattern="근음5도"):
    """코드 줄 → 코드마다 {'코드','오른손':[(음,손가락)],'왼손':[(음,손가락)]} — 오른손은 앞 코드와 음 차이 합이 가장 작은 자리바꿈"""
    rlo, rhi, llo, lhi = (midi(x) if isinstance(x, str) else x for x in (rlo, rhi, llo, lhi))
    res, prev = [], None
    for sym in chords:
        vs = voicings(sym, rlo, rhi)
        if not vs: raise ValueError(f"{sym}: 오른손 음역 안에 자리가 없음")
        if prev is None:
            mid = (rlo + rhi) / 2; inv, ns = min(vs, key=lambda v: abs(sum(v[1]) / len(v[1]) - mid))
        else:
            def move(v):
                a_, b_ = sorted(prev), sorted(v[1]); n = min(len(a_), len(b_))
                return sum(abs(x - y) for x, y in zip(a_[:n], b_[:n])) + abs(len(a_) - len(b_)) * 3
            inv, ns = min(vs, key=move)
        bs = bass(sym, llo, lhi, pattern)
        res.append({"코드": sym, "자리바꿈": inv, "오른손": list(zip(ns, rh_fingers(ns))), "왼손": list(zip(bs, lh_fingers(bs)))})
        prev = ns
    return res
if __name__ == "__main__":
    ch = sys.argv[1:] or ["C", "Am", "F", "G7"]
    for p in plan(ch):
        print(f"{p['코드']:6s} 자리바꿈 {p['자리바꿈']}  오른손 " + " ".join(f"{name(n)}({f})" for n, f in p["오른손"]) +
              "   왼손 " + " ".join(f"{name(n)}({f})" for n, f in p["왼손"]))
