# -*- coding: utf-8 -*-
"""쇼츠 스크롤 영상 메이커용 격리 Supertonic 3 음성 합성 워커.

JSON-lines stdio: ready message, then request -> response. Used only with localhost
private subprocess; nothing sent to an external API after model assets are installed.
"""
import argparse
import contextlib
import json
import os
from pathlib import Path
import sys
import traceback

os.environ.setdefault("OMP_NUM_THREADS", "2")

# Subprocess pipes on Korean Windows can default to cp949 despite the parent
# writing UTF-8 JSON. Always decode the wire protocol as UTF-8; never allow
# 'surrogateescape' bytes to leak into the Supertonic Unicode tokenizer.
if hasattr(sys.stdin, "reconfigure"):
    sys.stdin.reconfigure(encoding="utf-8", errors="strict")
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="strict")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")


def reply(ok, **data):
    sys.stdout.write(json.dumps({"ok": bool(ok), **data}, ensure_ascii=False) + "\n")
    sys.stdout.flush()


_F6 = {}


# 목소리 색깔을 입히는 성우: 코드 → (바탕 Supertonic 성우, 입힐 목소리). F6_목소리.py 와 같은 표 (사용자 결정 2026-11-15)
#   tgt = KSS(비상업용만) · zeroth_<번호> = Zeroth-Korean 사람 번호(CC BY 4.0, 상업 사용 가능·출처 표시) · None = 바탕 그대로
MIX_VOICES = {
    "F7": ("F1", "tgt"), "M7": ("M1", "tgt"),        # KSS(비상업용만). 예전 이름 F6 → F7 (사용자 결정 2026-11-15)
    "M6": ("M1", None),
    "F8": ("M1", "tgt"),   # 사용자 결정 2026-12-04: F8 = 남자 바탕 M1 + KSS 음색(예전 샘플 2번 'M7 낮게', 톤은 남자 톤 -1.5) — KSS 라 비상업용만
    "F9": ("F1", "mix_F1_193_20"), "F10": ("F1", "mix_F1_211_30"),   # 사용자 결정 2026-11-17: F7(KSS)과 닮은 음색 — F1 에 Zeroth 211·193번 색깔을 20·30% 섞음 (F6_목소리색깔.json). 예전 105·121·147번
    "M8": ("M1", "zeroth_104"), "M9": ("M1", "zeroth_149"), "M10": ("M1", "zeroth_118"),
}
KSS_VOICES = MIX_VOICES        # 예전 이름


def _f6conf():
    try:
        return json.load(open(Path(__file__).with_name("models") / "openvoice" / "F6.json", encoding="utf-8"))
    except Exception:
        return {}


def f6_base(voice="F7"):
    """바탕 성우 (F6.json 의 "<코드>" 가 있으면 그것, 옛 형식 {"base"} 는 F6)"""
    d = _f6conf()
    return d.get(voice) or (d.get("base") if voice == "F7" else None) or MIX_VOICES[voice][0]


def voice_tgt(voice):
    if voice == "M6" and _f6conf().get("M6_kss"):
        return "tgt"
    return _f6conf().get(voice + "_tgt") or MIX_VOICES[voice][1]


def kss_on(voice):
    """목소리 색깔을 입히는지 (M6 = 원래 M1 그대로)"""
    return voice_tgt(voice) is not None


def f6_convert(src, out, voice="F7"):
    """F6 = 바탕 성우 소리 → OpenVoice 로 목소리 색깔을 KSS 쪽으로 (F6_목소리.py 를 .sd_venv 에서 띄움)"""
    p = _F6.get("proc")
    if p is None or p.poll() is not None:
        import subprocess
        here = Path(__file__).resolve().parent
        py = here / ".sd_venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        if not py.exists():
            raise RuntimeError("F6 은 .sd_venv(torch) 가 있어야 함 — F6_목소리.py 설명 참고")
        p = subprocess.Popen([str(py), "-X", "utf8", "-u", str(here / "F6_목소리.py"), "--worker"],
                             stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                             encoding="utf-8", bufsize=1)
        r = json.loads(p.stdout.readline())
        if not r.get("ok"):
            raise RuntimeError("목소리 색깔 준비 실패: " + str(r))
        _F6["proc"] = p
    p.stdin.write(json.dumps({"src": str(src), "out": str(out), "base": f6_base(voice), "tgt": voice_tgt(voice)}, ensure_ascii=False) + "\n")
    p.stdin.flush()
    r = json.loads(p.stdout.readline())
    if not r.get("ok"):
        raise RuntimeError("목소리 색깔 바꾸기 실패: " + str(r.get("error")))


def main():
    arg = argparse.ArgumentParser()
    arg.add_argument("--model-dir", type=Path, required=True)
    args = arg.parse_args()
    model_dir = args.model_dir.resolve()
    if not (model_dir / 'onnx').is_dir() or not (model_dir / 'voice_styles').is_dir():
        reply(False, error=f"모델 폴더 없음: {model_dir}")
        return 2
    try:
        # Third-party SDK may log; keep stdout strictly JSON.
        with contextlib.redirect_stdout(sys.stderr):
            from supertonic import TTS
            tts = TTS(model="supertonic-3", model_dir=model_dir,
                      auto_download=False, intra_op_num_threads=2, inter_op_num_threads=2)
        reply(True, status="ready")
    except Exception as ex:
        traceback.print_exc(file=sys.stderr)
        reply(False, error=f"초기화 실패: {type(ex).__name__}: {ex}")
        return 2

    for line in sys.stdin:
        try:
            req = json.loads(line)
            text = str(req.get("text", "")).strip()
            if any(0xD800 <= ord(ch) <= 0xDFFF for ch in text):
                raise ValueError("잘못된 문자 인코딩이 포함되어 있습니다. UTF-8 통신 설정을 확인하세요.")
            voice = str(req.get("voice", "M1"))
            if voice not in {f"M{i}" for i in range(1,6)} | {f"F{i}" for i in range(1,6)} | set(MIX_VOICES):
                raise ValueError("잘못된 성우 ID: " + voice)
            if not text:
                raise ValueError("빈 나레이션")
            path = Path(req["out"]).resolve()
            path.parent.mkdir(parents=True, exist_ok=True)
            with contextlib.redirect_stdout(sys.stderr):
                is_f6 = voice in KSS_VOICES
                style = tts.get_voice_style(voice_name=f6_base(voice) if is_f6 else voice)
                audio, duration = tts.synthesize(text=text, voice_style=style,
                                                 lang=str(req.get("lang", "ko")),
                                                 speed=max(.70, min(2.0, float(req.get("speed", 1.0)))),
                                                 total_steps=max(2, min(12, int(req.get("steps", 5)))),
                                                 verbose=False)
                if is_f6 and kss_on(voice):
                    raw = path.with_name(path.stem + "_f6base.wav")
                    tts.save_audio(audio, str(raw))
                    f6_convert(raw, path, voice)
                    raw.unlink(missing_ok=True)
                else:
                    tts.save_audio(audio, str(path))
            reply(True, status="generated", file=str(path))
        except Exception as ex:
            traceback.print_exc(file=sys.stderr)
            reply(False, error=f"{type(ex).__name__}: {ex}")
    return 0


if __name__ == '__main__':
    sys.exit(main())
