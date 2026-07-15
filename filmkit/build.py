"""filmkit build — render a film workspace into an mp4.

Pipeline per scene: synth voice -> render scene video (cursor/still) -> mux voice.
Then concat scenes + mix a music bed underneath.
"""
import os
import subprocess

from . import cursor, music, voices

PAD_TAIL = 0.7     # seconds of video after the narration ends
VOICE_DELAY = 0.3  # seconds before narration starts in each scene


def _run(args):
    subprocess.run(args, check=True, capture_output=True)


def build(ws, publish_to=None, progress=print):
    import json
    man = json.load(open(os.path.join(ws, "film.json")))
    assets = os.path.join(ws, "assets")
    vdir = os.path.join(ws, "voice")
    out = os.path.join(ws, "out")
    work = os.path.join(ws, "_work")
    for d in (vdir, out, work):
        os.makedirs(d, exist_ok=True)
    fps = man.get("fps", 30)
    voice = man["voice"]

    clips = []
    total = 0.0
    import soundfile as _sf
    last_cursor = None
    vd = int(VOICE_DELAY * 1000)
    for i, sc in enumerate(man["scenes"]):
        wav = os.path.join(vdir, "s%02d.wav" % i)
        vlen = voices.synth(sc["text"], voice, wav)
        # optional demo sound effect played right after the narration (#225)
        sfx_path, sfx_len = None, 0.0
        if sc.get("sfx"):
            cand = os.path.join(assets, sc["sfx"])
            if os.path.exists(cand):
                try:
                    info = _sf.info(cand)
                    sfx_len = info.frames / float(info.samplerate)
                    sfx_path = cand
                except Exception:
                    sfx_path = None
        dur = vlen + PAD_TAIL + ((0.35 + sfx_len) if sfx_path else 0.0)
        shot = os.path.join(assets, sc["shot"])
        scene_v = os.path.join(work, "scene%02d.mp4" % i)
        actual, last_cursor = cursor.render_scene_video(
            shot, sc, dur, scene_v, os.path.join(work, "s%02d" % i), fps,
            start=last_cursor, captions=man.get("captions", False))
        dur = actual or dur
        clip = os.path.join(work, "clip%02d.mp4" % i)
        if sfx_path:
            sd = int((VOICE_DELAY + vlen + 0.35) * 1000)
            _run(["ffmpeg", "-y", "-i", scene_v, "-i", wav, "-i", sfx_path,
                  "-filter_complex",
                  "[1]adelay=%d|%d[n];[2]adelay=%d|%d[s];[n][s]amix=inputs=2:normalize=0[a]" % (vd, vd, sd, sd),
                  "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-ar", "48000", clip])
        else:
            _run(["ffmpeg", "-y", "-i", scene_v, "-i", wav,
                  "-af", "adelay=%d|%d" % (vd, vd),
                  "-c:v", "copy", "-c:a", "aac", "-ar", "48000", clip])
        clips.append(clip)
        total += dur
        progress("  scene %02d/%d  %4.1fs  %s" % (i + 1, len(man["scenes"]), dur, sc["shot"]))

    lst = os.path.join(work, "list.txt")
    open(lst, "w").write("".join("file '%s'\n" % os.path.abspath(c) for c in clips))
    concat = os.path.join(work, "concat.mp4")
    _run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", concat])

    mwav = os.path.join(work, "music.wav")
    music.make_music(total + 1.0, man.get("music", "calm"), mwav)
    final = os.path.join(out, man.get("output", "film.mp4"))
    _run(["ffmpeg", "-y", "-i", concat, "-i", mwav,
          "-filter_complex",
          "[1:a]volume=0.16[m];[0:a][m]amix=inputs=2:duration=first:dropout_transition=0[a]",
          "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", final])
    if publish_to:
        import shutil
        shutil.copy(final, publish_to)
        progress("published -> %s" % publish_to)
    progress("DONE %s  (%.1fs, %d scenes)" % (final, total, len(man["scenes"])))
    return final, total
