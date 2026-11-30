"""구슬픈 한이 느껴지는 남도풍 민요 연주곡(새로 지은 곡) — 아쟁 가락 + 장구 중모리 (사용자 2026-11-30 '구슬픈 한이 느껴지는 남도풍의 민요 연주곡')
남도 민요 가락(육자배기토리)의 버릇을 살림: 낮은 '미'는 크게 떨고(떠는 음, shake), '라'는 곧게(평으로 내는 음, plain), 높은 '도'는 끝에서 '시'로 꺾어 내림(꺾는 음, fall),
올라가는 음은 아래에서 밀어 올림(push). 아쟁 소리는 아쟁.py 의 '6_실측_낮고애절'(실제 산조를 잰 값), 장구는 공통.py 의 janggu.
중모리 장단(12박)은 흔히 가르치는 꼴을 줄여 옮김(덩·쿵·덕) — 정확한 장단 구음과는 조금 다를 수 있음

사용: python -X utf8 전통악기/남도한.py [결과.mp3] [--박 0.55] [--장구 0.35]
"""
import argparse
import importlib.util
import os
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import 공통 as K  # noqa: E402

SR = K.SR
K.JANGGU_RHYTHMS.setdefault("중모리", (0.55, 12, {0: "덩", 2: "쿵", 3: "덕", 4: "쿵", 6: "덕", 8: "쿵", 9: "덕", 10: "덕"}))
# 미 = 52(E3), 라 = 57, 시 = 59, 도 = 60, 레 = 62, 높은 미 = 64, 높은 라 = 69 — (음, 박, 버릇), None = 쉼(활을 바꿈)
JANGDAN = [
    [(57, 3, "plain"), (60, 2, "fall"), (59, 1, "plain"), (57, 4, "plain"), (52, 2, "shake")],          # 1 탄식하듯 시작
    [(52, 4, "shake"), (57, 2, "push"), (59, 1, "plain"), (60, 2, "fall"), (57, 3, "plain")],
    [(64, 4, "shake"), (60, 2, "fall"), (59, 1, "plain"), (57, 2, "plain"), (60, 1, "plain"), (57, 2, "plain")],
    [(52, 6, "shake"), (None, 2, ""), (57, 4, "plain")],                                                  # 4 낮은 미에 길게 머묾
    [(64, 3, "push"), (69, 3, "shake"), (64, 2, "shake"), (60, 2, "fall"), (57, 2, "plain")],            # 5 높이 솟아 울부짖듯
    [(60, 3, "fall"), (59, 1, "plain"), (57, 2, "plain"), (52, 4, "shake"), (None, 2, "")],
    [(57, 2, "push"), (60, 2, "fall"), (64, 4, "shake"), (62, 1, "plain"), (60, 1, "fall"), (57, 2, "plain")],
    [(57, 4, "plain"), (52, 8, "shake")],                                                                 # 8 낮은 미로 길게 가라앉아 맺음
]


def load_ajaeng():
    spec = importlib.util.spec_from_file_location("ajaeng", os.path.join(HERE, "아쟁.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def render(beat=0.55, jg_gain=0.35, seed=5):
    aj = load_ajaeng()
    p = dict(aj.PRESETS_REAL["6_실측_낮고애절"], glide=0.16, fade=(0.12, 0.6), depth=60, vib_start=0.18, fall_st=(1.0, 1.6), push_st=(0.9, 1.4))
    rng = np.random.default_rng(seed)
    bar = 12 * beat
    lead = bar                                                    # 첫 장단은 장구만
    total = lead + len(JANGDAN) * bar + 4.0
    buf = np.zeros((int(total * SR), 2), np.float32)
    jg = K.janggu_rhythm("중모리", 1 + len(JANGDAN), rng, end=True, unit=beat)
    k = min(len(jg), len(buf))
    buf[:k] += jg[:k] / (np.abs(jg).max() + 1e-6) * jg_gain
    t = lead
    for jd in JANGDAN:                                            # 장단마다 한 숨(쉼에서 끊음)
        phrase, t0 = [], t
        for m, d, role in jd + [(None, 0, "")]:
            if m is None:
                if phrase:
                    semis, amp = aj.phrase_contour(phrase, p, rng)
                    K.place(buf, aj.ajaeng_tone(semis, amp, p, rng), t0, 0.66, pan=0.1)
                t += d * beat
                phrase, t0 = [], t
                continue
            phrase.append((m, d * beat, role))
            t += d * beat
    return K.reverb(buf, rng, sec=2.6, wet=0.3)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out", nargs="?", default="남도한_아쟁장구.mp3")
    ap.add_argument("--박", type=float, default=0.55)
    ap.add_argument("--장구", type=float, default=0.35)
    a = ap.parse_args()
    x = render(a.박, a.장구)
    wp = a.out[:-4] + ".wav"
    K.write_wav(wp, x)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wp, "-b:a", "192k", a.out], check=True)
    os.remove(wp)
    print("OK", a.out, f"{len(x) / SR:.1f}초")
    return 0


if __name__ == "__main__":
    sys.exit(main())
