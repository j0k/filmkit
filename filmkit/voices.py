"""filmkit voices — registry of ready-made voices + a single synth() entry point.

Optional pronunciation fixes: set the FILMKIT_PRONOUNCE env var to a JSON map of
regex -> replacement, applied to every line before it is spoken. Handy for brand
names a TTS engine mangles, e.g. FILMKIT_PRONOUNCE='{"[Mм][Aa]8[Kk][Aa]":"Maska"}'.
"""
import json
import os
import re
import subprocess
import tempfile

# voice_id -> spec. engine ∈ {silero, gtts}
VOICES = {
    # Russian — Silero v4_ru (offline neural)
    "silero:xenia":  {"engine": "silero", "speaker": "xenia",  "lang": "ru", "desc": "RU жен., литературный (Питер/Берберова)"},
    "silero:baya":   {"engine": "silero", "speaker": "baya",   "lang": "ru", "desc": "RU жен., мягкий"},
    "silero:kseniya":{"engine": "silero", "speaker": "kseniya","lang": "ru", "desc": "RU жен., нейтральный"},
    "silero:aidar":  {"engine": "silero", "speaker": "aidar",  "lang": "ru", "desc": "RU муж."},
    "silero:eugene": {"engine": "silero", "speaker": "eugene", "lang": "ru", "desc": "RU муж., тёплый"},
    # English — Piper neural (offline), same voice as film.html?lang=en-ny
    "piper:en-ny":   {"engine": "piper", "model": "en_US-ryan-high.onnx", "lang": "en", "desc": "EN Ryan (New York) — Piper нейро"},
    # English / accents — gTTS (needs internet)
    "gtts:en-ny":    {"engine": "gtts", "lang": "en", "tld": "us",     "desc": "EN американский (NY стиль — текстом)"},
    "gtts:en-gb":    {"engine": "gtts", "lang": "en", "tld": "co.uk",  "desc": "EN британский"},
    "gtts:en-au":    {"engine": "gtts", "lang": "en", "tld": "com.au", "desc": "EN австралийский"},
    "gtts:zh-cn": {"engine": "gtts", "lang": "zh-CN", "tld": "com", "desc": "ZH китайский (материковый)"},
    "gtts:zh-tw": {"engine": "gtts", "lang": "zh-TW", "tld": "com", "desc": "ZH китайский (Тайвань)"},
    "gtts:ru":       {"engine": "gtts", "lang": "ru", "tld": "com",    "desc": "RU (онлайн, запасной)"},
}

_SIL = None


def list_voices():
    return VOICES


def _pronounce_map():
    raw = os.environ.get("FILMKIT_PRONOUNCE")
    if not raw:
        return {}
    try:
        return json.loads(raw)
    except Exception:
        return {}


def spoken(text, lang="ru"):
    """Apply optional pronunciation fixes (FILMKIT_PRONOUNCE) before synthesis."""
    for pat, rep in _pronounce_map().items():
        try:
            text = re.sub(pat, rep, text)
        except re.error:
            pass
    return text


def _silero(text, speaker, sr=48000):
    global _SIL
    import torch
    if _SIL is None:
        torch.set_num_threads(int(os.environ.get("FILMKIT_THREADS", "4")))
        _SIL, _ = torch.hub.load("snakers4/silero-models", "silero_tts",
                                 language="ru", speaker="v4_ru", verbose=False, trust_repo=True)
    # Silero caps ~1000 chars; split on sentence boundaries and concat
    import numpy as np
    parts, buf = [], ""
    for s in re.split(r"(?<=[.!?…])\s+", text.strip()):
        if len(buf) + len(s) > 800:
            parts.append(buf); buf = s
        else:
            buf = (buf + " " + s).strip()
    if buf:
        parts.append(buf)
    chunks = []
    for p in parts:
        try:
            chunks.append(_SIL.apply_tts(text=p, speaker=speaker, sample_rate=sr).numpy())
            chunks.append(np.zeros(int(sr * 0.25)))
        except Exception:
            pass
    return (np.concatenate(chunks) if chunks else np.zeros(sr)), sr


PIPER_DIR = os.environ.get("FILMKIT_PIPER", os.path.expanduser("~/.local/share/filmkit-piper"))


def _piper(text, model):
    import soundfile as sf
    binp = os.path.join(PIPER_DIR, "piper", "piper")
    out = tempfile.mktemp(suffix=".wav")
    env = dict(os.environ)
    env["LD_LIBRARY_PATH"] = os.path.join(PIPER_DIR, "piper") + ":" + env.get("LD_LIBRARY_PATH", "")
    subprocess.run([binp, "-m", os.path.join(PIPER_DIR, model), "-f", out],
                   input=text.encode("utf-8"), check=True, capture_output=True, env=env)
    a, sr = sf.read(out)
    return a, sr


def _gtts(text, lang, tld):
    from gtts import gTTS
    import soundfile as sf
    mp3 = tempfile.mktemp(suffix=".mp3")
    gTTS(text=text, lang=lang, tld=tld).save(mp3)
    wav = mp3[:-4] + ".wav"
    subprocess.run(["ffmpeg", "-y", "-i", mp3, "-ar", "48000", wav],
                   check=True, capture_output=True)
    a, sr = sf.read(wav)
    return a, sr


def synth(text, voice, out_wav):
    """Render `text` with `voice` to out_wav (48k mono). Returns duration in seconds."""
    import soundfile as sf
    spec = VOICES.get(voice)
    if not spec:
        raise ValueError("unknown voice %r (see: python -m filmkit voices)" % voice)
    text = spoken(text, spec.get("lang", "ru"))
    if spec["engine"] == "silero":
        a, sr = _silero(text, spec["speaker"])
    elif spec["engine"] == "piper":
        a, sr = _piper(text, spec["model"])
    else:
        a, sr = _gtts(text, spec["lang"], spec.get("tld", "com"))
    if getattr(a, "ndim", 1) > 1:
        a = a.mean(axis=1)
    sf.write(out_wav, a, sr)
    return len(a) / float(sr)


if __name__ == "__main__":
    print("FilmKit voices:")
    for vid, s in VOICES.items():
        print("  %-16s %s" % (vid, s["desc"]))
