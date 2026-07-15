"""filmkit music — simple melodic background beds (numpy synthesis), no samples."""
import numpy as np

SR = 44100

# mood -> chord roots (Hz), one bar each, looped
MOODS = {
    "calm":   [220.00, 174.61, 130.81, 196.00],   # Am  F   C   G
    "uplift": [261.63, 196.00, 220.00, 174.61],    # C   G   Am  F
}


def _tone(freq, dur, vol=0.2, partials=(1.0, 0.35, 0.15)):
    t = np.linspace(0, dur, int(SR * dur), False)
    w = sum(a * np.sin(2 * np.pi * freq * (i + 1) * t) for i, a in enumerate(partials))
    env = np.minimum(1.0, t / 0.03) * np.exp(-1.6 * t / dur)
    return vol * w * env


def make_music(duration, mood="calm", out_wav=None):
    roots = MOODS.get(mood, MOODS["calm"])
    bar = 2.0
    out = np.zeros(int(SR * (duration + bar)))
    pos = 0
    i = 0
    while pos < duration:
        root = roots[i % len(roots)]
        i += 1
        # soft pad: root + fifth + octave
        pad = (_tone(root, bar, 0.16) +
               _tone(root * 1.5, bar, 0.10) +
               _tone(root * 2, bar, 0.07))
        # gentle arpeggio on top
        arp = np.zeros(int(SR * bar))
        steps = [1.0, 1.5, 2.0, 1.5]
        sd = bar / len(steps)
        for k, mul in enumerate(steps):
            n = _tone(root * 2 * mul, sd, 0.06)
            s = int(SR * sd * k)
            arp[s:s + len(n)] += n
        seg = pad + arp
        a = int(SR * pos)
        out[a:a + len(seg)] += seg
        pos += bar
    out = out[:int(SR * duration)]
    # fade in/out + normalize
    f = int(SR * 1.0)
    out[:f] *= np.linspace(0, 1, f)
    out[-f:] *= np.linspace(1, 0, f)
    peak = np.max(np.abs(out)) or 1.0
    out = 0.5 * out / peak
    if out_wav:
        import soundfile as sf
        sf.write(out_wav, out, SR)
    return out_wav


if __name__ == "__main__":
    make_music(10, "calm", "/tmp/filmkit_music_test.wav")
    print("wrote /tmp/filmkit_music_test.wav")
