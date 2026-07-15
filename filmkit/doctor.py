"""filmkit doctor — verify that everything needed to render a film is present."""
import importlib
import os
import shutil

FONTS = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
]
SILERO = os.path.expanduser(
    "~/.cache/torch/hub/snakers4_silero-models_master/src/silero/model/v4_ru.pt")
PIPER_DIR = os.environ.get("FILMKIT_PIPER", os.path.expanduser("~/.local/share/filmkit-piper"))
PIPER_BIN = os.path.join(PIPER_DIR, "piper", "piper")


def _mod(name):
    try:
        importlib.import_module(name)
        return True
    except Exception:
        return False


def check():
    """Return (ok, rows) where rows = [(name, present, hint)]."""
    rows = []

    def row(name, present, hint=""):
        rows.append((name, bool(present), hint))

    # core
    row("ffmpeg", shutil.which("ffmpeg"), "apt install ffmpeg")
    row("Pillow (PIL)", _mod("PIL"), "pip install Pillow")
    row("numpy", _mod("numpy"), "pip install numpy")
    row("soundfile", _mod("soundfile"), "pip install soundfile")
    # voices
    row("torch (Silero)", _mod("torch"), "pip install torch")
    row("Silero v4_ru model", os.path.exists(SILERO), "auto-downloads on first use")
    row("gTTS", _mod("gtts"), "pip install gtts  (needs internet)")
    row("Piper binary (EN Ryan)", os.path.exists(PIPER_BIN),
        "place the piper binary + .onnx in " + PIPER_DIR)
    # capture
    row("playwright", _mod("playwright"), "pip install playwright && playwright install chromium")
    # fonts
    row("fonts (DejaVu)", all(os.path.exists(f) for f in FONTS), "apt install fonts-dejavu")

    # voices need at least one TTS engine + ffmpeg + Pillow + numpy
    have = dict((n, p) for n, p, _ in rows)
    ok = have["ffmpeg"] and have["Pillow (PIL)"] and have["numpy"] and \
        (have["torch (Silero)"] or have["gTTS"])
    return ok, rows


def report():
    ok, rows = check()
    print("FilmKit doctor\n" + "=" * 48)
    for name, present, hint in rows:
        mark = "✓" if present else "✗"
        line = "  %s  %-22s" % (mark, name)
        if not present and hint:
            line += "  → " + hint
        print(line)
    print("=" * 48)
    print("READY ✅  можно снимать (есть ffmpeg + кадр + хотя бы один голос)"
          if ok else "NOT READY ❌  поставь недостающее выше")
    return ok


if __name__ == "__main__":
    import sys
    sys.exit(0 if report() else 1)
