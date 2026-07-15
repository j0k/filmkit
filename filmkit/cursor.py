"""filmkit cursor/frame engine — composes a screenshot on 1920x1080 and plays a
sequence of actions over the scene, then holds the final frame to fill duration.

Actions (scene["actions"], each {"type": ..., "at": [x,y,w,h], ...}):
  click  — cursor moves to button center + click ripple
  type   — cursor to field, text appears char-by-char (password=True → bullets)
  count  — a labelled card whose number animates through values (e.g. 85→88→105.5)
  flash  — a confirmation badge pops near the top
Legacy: scene["cursor"]=[x,y,w,h] is treated as a single click.
"""
import math
import os
import subprocess

from PIL import Image, ImageDraw, ImageFont

W, H = 1920, 1080
BG = (14, 14, 16)
BRAND = (38, 125, 183)
BRAND_L = (120, 180, 230)
TXT = (238, 242, 246)
FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FR = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
# Переопределение шрифта под нелатинские алфавиты (например CJK) через env.
_FONT_B = os.getenv("FILMKIT_FONT_B") or FB
_FONT_R = os.getenv("FILMKIT_FONT_R") or FR
_FONT_IDX = int(os.getenv("FILMKIT_FONT_INDEX", "0"))


def _font(size, bold=True):
    path = _FONT_B if bold else _FONT_R
    idx = _FONT_IDX if path not in (FB, FR) else 0
    return ImageFont.truetype(path, max(8, int(size)), index=idx)


def cursor_img():
    c = Image.new("RGBA", (44, 56), (0, 0, 0, 0))
    d = ImageDraw.Draw(c)
    pts = [(2, 2), (2, 40), (12, 30), (19, 46), (26, 43), (19, 27), (33, 27)]
    d.polygon(pts, fill=(255, 255, 255), outline=(20, 20, 20))
    d.line(pts + [pts[0]], fill=(20, 20, 20), width=2)
    return c


CURSOR = cursor_img()


TOP_BAND = 74   # title strip (captions mode)
BOT_BAND = 152  # subtitle strip (captions mode)


def _wrap(d, text, font, maxw):
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if d.textlength(t, font=font) <= maxw:
            cur = t
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def _draw_caption(img, title, caption):
    """Topic title at the top, narration subtitle at the bottom (lesson mode)."""
    d = ImageDraw.Draw(img)
    if title:
        tf = _font(34, True)
        d.text(((W - d.textlength(title, font=tf)) / 2, 20), title, font=tf, fill=BRAND_L)
    if caption:
        cf = _font(29, False)
        lines = _wrap(d, caption, cf, W - 220)[:3]
        y = H - BOT_BAND + 22
        for ln in lines:
            d.text(((W - d.textlength(ln, font=cf)) / 2, y), ln, font=cf, fill=TXT)
            y += 40


def _place(shot_path, captions=False):
    im = Image.open(shot_path).convert("RGB")
    if captions:
        avail = H - TOP_BAND - BOT_BAND
        scale = avail / im.height
        im = im.resize((int(im.width * scale), avail))
        oy = TOP_BAND
    else:
        scale = H / im.height
        im = im.resize((int(im.width * scale), H))
        oy = 0
    canvas = Image.new("RGB", (W, H), BG)
    ox = (W - im.width) // 2
    canvas.paste(im, (ox, oy))
    return canvas, ox, oy, scale


def _ease(t):
    return t * t * (3 - 2 * t)


def _fmt(val, floaty):
    return ("%.1f" % val) if floaty else ("%d" % round(val))


def _hilite(fr, x0, y0, x1, y1, alpha):
    """Composite an amber highlight box (translucent fill + outline) onto fr."""
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(ov).rounded_rectangle([x0 - 7, y0 - 7, x1 + 7, y1 + 7], radius=10,
                                         fill=(255, 210, 70, 38), outline=(255, 210, 70, alpha), width=4)
    return Image.alpha_composite(fr.convert("RGBA"), ov).convert("RGB")


def _render_pan(shot_path, scene, duration, out_mp4, work_dir, fps, start):
    """Scroll a tall full-page screenshot vertically (browsing/search)."""
    pan = scene["pan"]  # [from_frac, to_frac] of scrollable height
    im = Image.open(shot_path).convert("RGB")
    scale = W / im.width
    im = im.resize((W, int(im.height * scale)))
    maxoff = max(1, im.height - H)
    n = max(1, int(duration * fps))
    cx = start[0]
    for k in range(n):
        p = _ease(k / max(1, n - 1))
        off = int(maxoff * (pan[0] + (pan[1] - pan[0]) * p))
        canvas = Image.new("RGB", (W, H), BG)
        canvas.paste(im, (0, -off))
        cy = int(H * (0.45 + 0.08 * (k % 40) / 40.0))  # gentle drift
        canvas.paste(CURSOR, (cx - 2, cy - 2), CURSOR)
        canvas.save(os.path.join(work_dir, "f%05d.png" % k))
    subprocess.run(["ffmpeg", "-y", "-framerate", str(fps), "-i", os.path.join(work_dir, "f%05d.png"),
                    "-vf", "format=yuv420p", "-c:v", "libx264", out_mp4], check=True, capture_output=True)
    return n / float(fps), (cx, int(H * 0.49))


def render_scene_video(shot_path, scene, duration, out_mp4, work_dir, fps=30, start=None, captions=False):
    os.makedirs(work_dir, exist_ok=True)
    if start is None:
        start = (W // 2, int(H * 0.5))
    if scene.get("pan"):
        return _render_pan(shot_path, scene, duration, out_mp4, work_dir, fps, start)
    base, ox, oy, sc = _place(shot_path, captions)
    if captions:
        _draw_caption(base, scene.get("title", ""), scene.get("text", ""))
    actions = scene.get("actions")
    if not actions and scene.get("cursor"):
        actions = [{"type": "click", "at": scene["cursor"]}]

    if not actions:
        still = os.path.join(work_dir, "still.png")
        img = base.copy()
        img.paste(CURSOR, (start[0] - 2, start[1] - 2), CURSOR)
        img.save(still)
        subprocess.run(["ffmpeg", "-y", "-loop", "1", "-i", still, "-t", "%.3f" % duration,
                        "-r", str(fps), "-vf", "format=yuv420p", "-c:v", "libx264", out_mp4],
                       check=True, capture_output=True)
        return duration, start

    def rect(b):
        return (ox + int(b[0] * sc), oy + int(b[1] * sc),
                ox + int((b[0] + b[2]) * sc), oy + int(b[1] * sc) + int(b[3] * sc))

    def center(b):
        x0, y0, x1, y1 = rect(b)
        return (x0 + x1) // 2, (y0 + y1) // 2

    def adur(a):
        t = a["type"]
        if t == "type":
            base = 0.5 + 0.055 * len(a.get("text", "")) + 0.5
        elif t == "count":
            base = 2.4
        elif t == "flash":
            base = 1.4
        elif t == "point":
            base = 2.2
        else:
            base = 2.4
        return a.get("dur", base)

    def draw_card(d, b, label, value):
        x0, y0, x1, y1 = rect(b)
        d.rounded_rectangle([x0, y0, x1, y1], radius=int(14 * sc), fill=(255, 255, 255),
                            outline=BRAND, width=max(2, int(2 * sc)))
        if label:
            lf = _font((y1 - y0) * 0.22, False)
            d.text((x0 + int(18 * sc), y0 + int(12 * sc)), label, font=lf, fill=(120, 130, 140))
        vf = _font((y1 - y0) * 0.42, True)
        d.text((x0 + int(18 * sc), y1 - int((y1 - y0) * 0.5)), value, font=vf, fill=BRAND)

    def draw_field(d, b, shown, password):
        x0, y0, x1, y1 = rect(b)
        d.rectangle([x0, y0, x1, y1], fill=(255, 255, 255))
        txt = ("●" * len(shown)) if password else shown
        ff = _font((y1 - y0) * 0.42, False)
        ty = (y0 + y1) // 2 - int((y1 - y0) * 0.24)
        d.text((x0 + int(14 * sc), ty), txt, font=ff, fill=(24, 24, 28))
        return x0 + int(14 * sc) + d.textlength(txt, font=ff), ty, (y1 - y0)

    durs = [adur(a) for a in actions]
    cur = [start[0], start[1]]
    persistent = []
    fi = 0
    for ai, a in enumerate(actions):
        start = tuple(cur)
        n = max(1, int(durs[ai] * fps))
        floaty = any(isinstance(v, float) for v in a.get("values", []))
        for k in range(n):
            p = k / max(1, n - 1)
            fr = base.copy()
            d = ImageDraw.Draw(fr)
            for cb in persistent:
                cb(fr)
            t = a["type"]
            if t == "click":
                tx, ty = center(a["at"])
                mv = 0.6
                if p <= mv:
                    e = _ease(p / mv)
                    cur[0], cur[1] = int(start[0] + (tx - start[0]) * e), int(start[1] + (ty - start[1]) * e)
                else:
                    cur[0], cur[1] = tx, ty
                    kk = (p - mv) / (1 - mv)
                    rad = int(10 + 46 * kk)
                    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                    ImageDraw.Draw(ov).ellipse([tx - rad, ty - rad, tx + rad, ty + rad],
                                               outline=BRAND + (int(180 * (1 - kk)),), width=5)
                    fr = Image.alpha_composite(fr.convert("RGBA"), ov).convert("RGB")
                    d = ImageDraw.Draw(fr)
            elif t == "type":
                x0, y0, x1, y1 = rect(a["at"])
                tx, ty = x0 + int(14 * sc), (y0 + y1) // 2
                mv = 0.22
                if p <= mv:
                    e = _ease(p / mv)
                    cur[0], cur[1] = int(start[0] + (tx - start[0]) * e), int(start[1] + (ty - start[1]) * e)
                else:
                    cur[0], cur[1] = tx, ty
                txt = a.get("text", "")
                frac = 0.0 if p <= mv else min(1.0, (p - mv) / (0.82 - mv))
                shown = txt[:int(len(txt) * frac)]
                cx, cyt, fh = draw_field(d, a["at"], shown, a.get("password"))
                if int(p * fps) % 16 < 9:
                    d.line([(cx + 2, cyt + int(2 * sc)), (cx + 2, cyt + fh * 0.5)], fill=(40, 40, 50), width=2)
            elif t == "count":
                vals = a.get("values", [0, 1])
                seg = 1.0 / max(1, len(vals) - 1)
                idx = min(len(vals) - 2, int(p / seg)) if len(vals) > 1 else 0
                loc = _ease(min(1.0, (p - idx * seg) / seg)) if len(vals) > 1 else 1.0
                val = vals[idx] + (vals[idx + 1] - vals[idx]) * loc if len(vals) > 1 else vals[0]
                draw_card(d, a["at"], a.get("label", ""), _fmt(val, floaty) + a.get("suffix", ""))
                cx, cy = center(a["at"])
                cur[0], cur[1] = cx + int(a["at"][2] * sc * 0.5) + 24, cy
            elif t == "flash":
                txt = a.get("text", "✓ подтверждено")
                ff = _font(34, True)
                tw = d.textlength(txt, font=ff)
                bx, by = (W - tw) // 2 - 26, int(H * 0.12)
                al = _ease(min(1.0, p * 3))
                ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                od = ImageDraw.Draw(ov)
                od.rounded_rectangle([bx, by, bx + tw + 52, by + 64], radius=16,
                                     fill=BRAND + (int(235 * al),))
                od.text((bx + 26, by + 14), txt, font=ff, fill=(255, 255, 255, int(255 * al)))
                fr = Image.alpha_composite(fr.convert("RGBA"), ov).convert("RGB")
                d = ImageDraw.Draw(fr)
            elif t == "highlight":
                tx, ty = center(a["at"])
                mv = 0.45
                if p <= mv:
                    e = _ease(p / mv)
                    cur[0] = int(start[0] + (tx - start[0]) * e)
                    cur[1] = int(start[1] + (ty - start[1]) * e)
                else:
                    cur[0], cur[1] = tx, ty
                x0, y0, x1, y1 = rect(a["at"])
                pulse = abs(((p * 2.0) % 1.0) - 0.5) * 2.0
                fr = _hilite(fr, x0, y0, x1, y1, int(120 + 120 * pulse))
            elif t == "point":
                # курсор подъезжает к цели и «водит» указывая — мягкое кольцо, без клика
                tx, ty = center(a["at"])
                mv = 0.4
                if p <= mv:
                    e = _ease(p / mv)
                    cur[0] = int(start[0] + (tx - start[0]) * e)
                    cur[1] = int(start[1] + (ty - start[1]) * e)
                    rad = int(20 * sc)
                    alpha = int(150 * (p / mv))
                else:
                    kk = (p - mv) / (1 - mv)
                    ang = kk * 2 * math.pi * 1.4
                    rx = int(a["at"][2] * sc * 0.30) + int(12 * sc)
                    ry = int(a["at"][3] * sc * 0.30) + int(8 * sc)
                    cur[0] = int(tx + math.cos(ang) * rx)
                    cur[1] = int(ty + math.sin(ang) * ry)
                    rad = int((18 + 6 * (abs(((kk * 2) % 1.0) - 0.5) * 2.0)) * sc)
                    alpha = 150
                ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                ImageDraw.Draw(ov).ellipse([tx - rad, ty - rad, tx + rad, ty + rad],
                                           outline=(255, 210, 70, alpha), width=max(2, int(3 * sc)))
                fr = Image.alpha_composite(fr.convert("RGBA"), ov).convert("RGB")
                d = ImageDraw.Draw(fr)
            fr.paste(CURSOR, (cur[0] - 2, cur[1] - 2), CURSOR)
            fr.save(os.path.join(work_dir, "f%05d.png" % fi))
            fi += 1

        # persist completed action's end-state
        t = a["type"]
        if t == "type":
            persistent.append(lambda fr, a=a: draw_field(ImageDraw.Draw(fr), a["at"], a.get("text", ""), a.get("password")))
        elif t == "count":
            vals = a.get("values", [0])
            persistent.append(lambda fr, a=a, v=vals, fl=floaty: draw_card(
                ImageDraw.Draw(fr), a["at"], a.get("label", ""), _fmt(v[-1], fl) + a.get("suffix", "")))
        elif t == "highlight":
            bb = rect(a["at"])
            persistent.append(lambda fr, bb=bb: ImageDraw.Draw(fr).rounded_rectangle(
                [bb[0] - 7, bb[1] - 7, bb[2] + 7, bb[3] + 7], radius=10, outline=(255, 210, 70), width=4))

    motion = os.path.join(work_dir, "motion.mp4")
    subprocess.run(["ffmpeg", "-y", "-framerate", str(fps), "-i", os.path.join(work_dir, "f%05d.png"),
                    "-vf", "format=yuv420p", "-c:v", "libx264", motion], check=True, capture_output=True)
    anim = sum(durs)
    rem = max(0.0, duration - anim)
    if rem > 0.05:
        subprocess.run(["ffmpeg", "-y", "-i", motion,
                        "-vf", "tpad=stop_mode=clone:stop_duration=%.3f" % rem,
                        "-c:v", "libx264", out_mp4], check=True, capture_output=True)
    else:
        os.replace(motion, out_mp4)
    return max(anim, duration), (cur[0], cur[1])
