# FilmKit 🎬

**🌐 English · [Русский](README_RU.md)**

**Turn screenshots into narrated, cursor-animated explainer videos — no video editor, no code.**

FilmKit takes a folder of screenshots and a single `film.json` describing the scenes,
then renders a finished MP4: a friendly voice reads each scene while an animated mouse
cursor points, clicks, and highlights the exact spots you name. Titles and subtitles are
burned in. Offline neural voices for Russian and English, plus online voices for many
accents and Chinese.

Built to produce product tours, admin guides, and course lessons at scale — the same
`film.json` re-renders in any voice, so one script becomes a multilingual set of films.

```
screenshots/*.png  +  film.json  ──filmkit build──►  film.mp4
                                                      (voice + cursor + captions + music)
```

---

## Why FilmKit

- **Declarative.** Describe *what* to show and say; FilmKit handles TTS, animation, timing, encoding.
- **Active cursor.** The mouse actually moves between the elements you name — point, click, highlight, type.
- **Multilingual by re-render.** Swap the `voice` field and rebuild — same scenes, new language. RU / EN / 中文 out of the box.
- **Offline-capable voices.** Silero (RU) and Piper (EN, Ryan) run locally; gTTS covers extra accents online.
- **Self-contained.** Pure Python + ffmpeg. Music is synthesized (no samples), captions are drawn, no external services required for the offline voices.

---

## Install

FilmKit is pure Python and shells out to `ffmpeg`.

```bash
# system
sudo apt install ffmpeg fonts-dejavu-core          # ffmpeg + Latin/Cyrillic font
# (optional) CJK captions:  sudo apt install fonts-noto-cjk

# python deps
pip install -r requirements.txt
```

Then check everything is in place:

```bash
python -m filmkit doctor
```

`doctor` reports what's present and what's optional (ffmpeg, Pillow, numpy, soundfile,
torch for Silero, gTTS, Piper, Playwright for capture, fonts).

### Voice engines (install what you need)

| Engine | Covers | Setup |
|---|---|---|
| **Silero** | Russian, offline neural | `pip install torch`; the `v4_ru` model auto-downloads on first use |
| **Piper** | English (Ryan), offline neural | download the `piper` binary + `en_US-ryan-high.onnx` into `~/.local/share/filmkit-piper/` (override with `FILMKIT_PIPER`) |
| **gTTS** | EN accents, Chinese, RU fallback | `pip install gtts` — needs internet |

---

## Quick start

```bash
# 1. scaffold a workspace (creates assets/, voice/, out/, film.json)
python -m filmkit new films/tour "Product tour"

# 2. drop screenshots into films/tour/assets/
#    and describe the scenes in films/tour/film.json

# 3. render
python -m filmkit build films/tour                 # -> films/tour/out/<output>.mp4
python -m filmkit build films/tour --publish web/tour.mp4   # also copy the result out
```

List the available voices any time:

```bash
python -m filmkit voices
```

---

## `film.json`

```json
{
  "title": "Product tour",
  "voice": "silero:xenia",
  "music": "calm",
  "fps": 30,
  "captions": true,
  "output": "tour.mp4",
  "scenes": [
    {
      "shot": "dashboard.png",
      "title": "Your dashboard",
      "text": "This is your dashboard. Everything starts here.",
      "actions": [
        { "type": "point",     "at": [640, 80, 0, 0], "dur": 1.6 },
        { "type": "click",     "at": [220, 480, 0, 0] },
        { "type": "highlight", "at": [180, 300, 300, 56] }
      ]
    },
    {
      "shot": "settings.png",
      "title": "Settings",
      "text": "Change a value and press Save.",
      "actions": [
        { "type": "type",  "at": [400, 220, 260, 40], "text": "hello@site.com" },
        { "type": "click", "at": [120, 560, 140, 44] }
      ]
    }
  ]
}
```

### Top-level fields

| Field | Meaning |
|---|---|
| `title` | Film title (metadata). |
| `voice` | Voice id from the registry — see **Voices**. |
| `music` | Background bed mood: `calm` or `uplift`. |
| `fps` | Frames per second (default 30). |
| `captions` | `true` burns the scene `title` at the top and `text` as a subtitle at the bottom. |
| `output` | Output filename, written into the workspace `out/`. |
| `scenes` | Ordered list of scenes. |

### Scene fields

| Field | Meaning |
|---|---|
| `shot` | Screenshot filename from `assets/`. |
| `title` | Optional on-screen title (with `captions: true`). |
| `text` | Narration for this scene. **Scene length = narration length + a short tail**, so you never set durations by hand. |
| `actions` | Cursor/animation actions played in order over the scene (see below). |
| `pan` | Instead of `actions`: `[from_frac, to_frac]` to slowly pan a tall screenshot vertically (e.g. `[0.0, 1.0]`). |
| `cursor` | Legacy shorthand: `[x,y,w,h]` = a single click at that button. |

### Actions — the animated cursor

Every action carries `at: [x, y, w, h]` in **screenshot pixel coordinates** (a point is
`[x, y, 0, 0]`). The cursor travels from wherever it was to each action in turn, so
listing several actions makes the mouse visibly active. `dur` (seconds) is optional.

| `type` | What it does |
|---|---|
| `click` | Cursor glides to the target center and plays a click ripple. |
| `point` | Cursor moves in and hovers, tracing a soft pointing ring — no click. |
| `highlight` | Draws a persistent amber box around `[x,y,w,h]` (great for "look here"). |
| `type` | Draws text being typed into the field at `[x,y,w,h]` (use `text`, `password: true` to mask). |
| `count` | A labelled card whose number animates through `values` (e.g. `85 → 88 → 105.5`), with optional `label`/`suffix`. |
| `flash` | A confirmation badge pops near the top. |

If the actions finish before the narration ends, the last frame is held — the cursor
waits with you.

---

## Voices

Run `python -m filmkit voices` for the live list. Highlights:

| Voice id | Language | Notes |
|---|---|---|
| **`silero:xenia`** | RU 🇷🇺 | **Female, literary — the "Берберова" voice.** Offline neural (Silero v4_ru). |
| `silero:baya` | RU | Female, soft. Offline. |
| `silero:kseniya` | RU | Female, neutral. Offline. |
| `silero:aidar` | RU | Male. Offline. |
| `silero:eugene` | RU | Male, warm — a good "lecturer" voice. Offline. |
| **`piper:en-ny`** | EN 🇺🇸 | **Ryan (New York) — offline neural Piper.** The most natural English voice; noticeably livelier than gTTS. |
| `gtts:en-ny` | EN | American, online (gTTS). |
| `gtts:en-gb` | EN 🇬🇧 | British, online. |
| `gtts:en-au` | EN 🇦🇺 | Australian, online. |
| `gtts:zh-cn` | 中文 🇨🇳 | Mandarin (mainland), online. |
| `gtts:zh-tw` | 中文 | Mandarin (Taiwan), online. |
| `gtts:ru` | RU | Online fallback. |

Silero and Piper run fully offline once their models are present; gTTS voices need
internet and produce identical audio for the same text (so timings are stable).

To add a voice, add one row to `VOICES` in `filmkit/voices.py`.

---

## Captions & fonts (incl. CJK)

With `captions: true`, the scene title is drawn at the top and the narration at the bottom.
The default font is **DejaVu Sans** (Latin + Cyrillic). Chinese/Japanese/Korean glyphs are
**not** in DejaVu — for CJK captions point FilmKit at a CJK font:

```bash
export FILMKIT_FONT_B=/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc
export FILMKIT_FONT_R=/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc
export FILMKIT_FONT_INDEX=0
python -m filmkit build films/tour_zh
```

Noto Sans CJK also covers Latin, so mixed captions (e.g. `App、Home`) render correctly.

---

## Capturing screenshots (optional)

`filmkit.capture.screenshot()` uses Playwright to grab a page screenshot **and** return the
bounding box of an element — so you get the button coordinates for your `actions` in the
same call:

```python
from filmkit.capture import screenshot

bbox = screenshot(
    "https://example.com/project/42",
    "films/tour/assets/project.png",
    login=("https://example.com/login", "user@x", "pass"),  # optional
    scroll_to="#section",                                    # optional
    bbox_sel="button.invest",                                # element to locate
)
# bbox -> [x, y, w, h] you can drop straight into an action's "at"
```

Install: `pip install playwright && playwright install chromium`.

---

## Environment variables

| Variable | Effect |
|---|---|
| `FILMKIT_PIPER` | Directory holding the `piper` binary and `.onnx` models (default `~/.local/share/filmkit-piper`). |
| `FILMKIT_FONT_B` / `FILMKIT_FONT_R` | Caption font override (bold / regular) — e.g. Noto Sans CJK for Chinese. |
| `FILMKIT_FONT_INDEX` | Face index inside a `.ttc` collection font. |
| `FILMKIT_PRONOUNCE` | JSON map of `regex → replacement` applied before TTS (fix brand names, e.g. `{"[Mм][Aa]8[Kk][Aa]":"Maska"}`). |
| `FILMKIT_THREADS` | CPU threads for Silero (default 4). |

---

## How it works (pipeline)

For each scene, `filmkit.build.build()` does:

1. **Synthesize** the narration (`voices.synth`) → a 48 kHz wav; its length sets the scene duration (`length + 0.7 s` tail).
2. **Render** the scene video (`cursor.render_scene_video`) — composites the screenshot, burns captions, animates the cursor through the actions, holds the last frame to fill the duration.
3. **Mux** the narration onto the scene.

Then it **concatenates** all scenes and mixes a synthesized **music bed** (`music.make_music`)
underneath at low volume. Because scene duration is deterministic from the narration, you can
compute exact chapter timestamps by summing `narration_length + 0.7` per scene.

---

## Module reference

| Module | Key functions |
|---|---|
| `filmkit.__main__` | CLI: `doctor`, `voices`, `new <path> [title]`, `build <path> [--publish <file>]`. |
| `filmkit.build` | `build(path, publish_to=None) -> (final_path, total_seconds)`. |
| `filmkit.voices` | `VOICES` registry; `synth(text, voice, out_wav) -> seconds`; `list_voices()`; `spoken()`. |
| `filmkit.cursor` | `render_scene_video(...)` — the cursor/caption/animation engine. |
| `filmkit.music` | `make_music(duration, mood, out_wav)` — melodic bed via numpy (no samples). |
| `filmkit.capture` | `screenshot(url, out, ...)` — Playwright screenshot + element bbox. |
| `filmkit.workspace` | `new_workspace(path, title)`, `load(path)`. |
| `filmkit.doctor` | `check()`, `report()` — environment diagnostics. |

---

## License

MIT — see [LICENSE](LICENSE).
