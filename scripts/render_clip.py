#!/usr/bin/env python3
"""
Universal HD 1080x1920 30fps Vertical Clip Renderer for /motio (all 10 base styles).

Key features:
  - Strict HD output: Lanczos scaling, subtle unsharp on cropped panes, libx264 High@4.2 CRF 17.
  - Universal watermark: optional (omit or null for non-campaign clips, or pass verified campaign WM PNG).
  - Flexible hook mode: "broll" (silent greyscale moving B-roll), "freeze" (greyscale frame 0), or "none".
  - Optional genuine TikTok TTS voiceover (exact 1:1 with on-screen hook).
  - Timed visual pop-ups / meme cutaways ("popups"):
      - mode "card": floating rounded HD picture-in-picture card with crisp border & shadow
      - mode "cutaway": full-frame visual gag overlay inside the video area
      - optional per-popup SFX (e.g. "pop.mp3")
  - Optional 1 subtle mid-clip SFX + optional abrupt "GET OU—" meme outro.

Usage:
  python render_clip.py --config batch_config.json
"""
import argparse
import json
import os
import re
import shutil
import subprocess
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

SKILL_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT_TT = os.path.join(SKILL_ROOT, "resources", "fonts", "TikTokSans-VF.ttf")
FONT_ANTON = os.path.join(SKILL_ROOT, "resources", "fonts", "Anton-Regular.ttf")
FONT_MONT_BLACK = os.path.join(SKILL_ROOT, "resources", "fonts", "Montserrat-Black.ttf")
FONT_MONT_EXBOLD = os.path.join(SKILL_ROOT, "resources", "fonts", "Montserrat-ExtraBold.ttf")
FONT_MONT_BOLD = os.path.join(SKILL_ROOT, "resources", "fonts", "Montserrat-Bold.ttf")
FONT_JAKARTA_EXBOLD = os.path.join(SKILL_ROOT, "resources", "fonts", "PlusJakartaSans-ExtraBold.ttf")
FONT_JAKARTA_BOLD = os.path.join(SKILL_ROOT, "resources", "fonts", "PlusJakartaSans-Bold.ttf")
FONT_POPPINS_BOLD = os.path.join(SKILL_ROOT, "resources", "fonts", "Poppins-Bold.ttf")
DEFAULT_SFX_DIR = os.path.join(SKILL_ROOT, "resources", "sfx")
DEFAULT_MEME_DIR = os.path.join(SKILL_ROOT, "resources", "memes")

W, H = 1080, 1920
YELLOW = (255, 224, 30)
RED = (214, 36, 36)
INK = (17, 17, 19)

DEFAULT_HIGHLIGHTS = {
    "million", "billion", "deal", "crazy", "insane", "scam", "real", "fake",
    "win", "lose", "banned", "blocked", "free", "legend", "mythic", "epic",
    "100", "juta", "bintang", "keblokir", "balikin", "asli", "kalah", "menang",
    "gila", "parah", "bocor", "sumpah", "cuan", "gratis",
}


def tt(size: int, weight: int = 700, width: int = 100):
    f = ImageFont.truetype(FONT_TT, size)
    try:
        # TikTokSans-VF axes order: [Optical size (12..36), Width (75..150), Weight (300..900), Slant (-6..0)]
        f.set_variation_by_axes([36, max(75, min(150, width)), max(300, min(900, weight)), 0])
    except Exception:
        pass
    return f


def anton(size: int):
    return ImageFont.truetype(FONT_ANTON, size)


def mont(size: int, weight: int = 900):
    p = FONT_MONT_BLACK if weight >= 900 else (FONT_MONT_EXBOLD if weight >= 800 else FONT_MONT_BOLD)
    return ImageFont.truetype(p if os.path.exists(p) else FONT_TT, size)


def jakarta(size: int, weight: int = 800):
    p = FONT_JAKARTA_EXBOLD if weight >= 800 else FONT_JAKARTA_BOLD
    return ImageFont.truetype(p if os.path.exists(p) else FONT_TT, size)


def poppins(size: int):
    return ImageFont.truetype(FONT_POPPINS_BOLD if os.path.exists(FONT_POPPINS_BOLD) else FONT_TT, size)


def draw_centered_caption(
    img: Image.Image,
    lines,
    font,
    y_center: int,
    line_mult: float = 1.28,
    stroke_w: int = 5,
    shadow_blur: int = 8,
    shadow_alpha: int = 165,
    shadow_offset=(0, 3),
) -> Image.Image:
    """Render centered 1-2 line white caption with crisp outline and/or soft drop shadow."""
    if not lines:
        return img
    tmp_d = ImageDraw.Draw(img)
    line_gap = int(font.size * line_mult)
    asc, desc = font.getmetrics()
    total_h = (len(lines) - 1) * line_gap + (asc + desc)
    y0 = int(y_center - total_h / 2)

    if shadow_alpha > 0 and shadow_blur > 0:
        sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        sd = ImageDraw.Draw(sh)
        cy = y0
        ox, oy = shadow_offset
        for ln in lines:
            tw = text_w(tmp_d, ln, font)
            lx = (W - tw) // 2
            sd.text(
                (lx + ox, cy + oy),
                ln,
                font=font,
                fill=(0, 0, 0, shadow_alpha),
                stroke_width=stroke_w,
                stroke_fill=(0, 0, 0, shadow_alpha),
            )
            cy += line_gap
        sh = sh.filter(ImageFilter.GaussianBlur(shadow_blur))
        img = Image.alpha_composite(img, sh)

    fg = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    fd = ImageDraw.Draw(fg)
    cy = y0
    for ln in lines:
        tw = text_w(tmp_d, ln, font)
        lx = (W - tw) // 2
        if stroke_w > 0:
            fd.text((lx, cy), ln, font=font, fill=(255, 255, 255, 255), stroke_width=stroke_w, stroke_fill=(0, 0, 0, 255))
        else:
            fd.text((lx, cy), ln, font=font, fill=(255, 255, 255, 255))
        cy += line_gap
    return Image.alpha_composite(img, fg)


def text_w(draw: ImageDraw.ImageDraw, text: str, font) -> int:
    bb = draw.textbbox((0, 0), text, font=font)
    return bb[2] - bb[0]


def probe_video_info(path: str):
    j = json.loads(subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", path]
    ).decode())
    vs = [s for s in j["streams"] if s["codec_type"] == "video"][0]
    return {
        "duration": float(j["format"]["duration"]),
        "width": int(vs["width"]),
        "height": int(vs["height"]),
    }


def probe_dur(path: str) -> float:
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", path]
    ).decode().strip()
    return float(out)


def draw_grad_band(img: Image.Image, y0: int, y1: int, a0: int, a1: int, rgb=(0, 0, 0)) -> Image.Image:
    h = max(1, y1 - y0)
    g = Image.new("RGBA", (W, h), (0, 0, 0, 0))
    px = g.load()
    for y in range(h):
        a = int(a0 + (a1 - a0) * (y / max(1, h - 1)))
        for x in range(W):
            px[x, y] = (*rgb, a)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ov.paste(g, (0, y0))
    return Image.alpha_composite(img, ov)


def load_wm(wm_path, opacity: float = 0.48):
    if not wm_path or not os.path.exists(wm_path):
        return None
    wm = Image.open(wm_path).convert("RGBA")
    if wm.size != (W, H):
        wm = wm.resize((W, H), Image.LANCZOS)
    op = max(0.15, min(1.0, float(opacity)))
    if op < 0.999:
        r, g, b, a = wm.split()
        a = a.point(lambda v: int(round(v * op)))
        wm = Image.merge("RGBA", (r, g, b, a))
    return wm


def paste_wm_top(img: Image.Image, wm_full, y_center: int = 355, scale: float = 0.68) -> Image.Image:
    if wm_full is None:
        return img
    bbox = wm_full.getbbox()
    if not bbox:
        return img
    crop = wm_full.crop(bbox)
    nw = max(1, int(crop.width * scale))
    nh = max(1, int(crop.height * scale))
    w_s = crop.resize((nw, nh), Image.LANCZOS)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ov.paste(w_s, ((W - nw) // 2, y_center - nh // 2))
    return Image.alpha_composite(img, ov)


def apply_wm_default(img: Image.Image, wm_full, scale: float = 0.68) -> Image.Image:
    """Place watermark discreetly scaled around its exact original Safe Zone center (never top/bottom edge, never covered)."""
    if wm_full is None:
        return img
    sc = max(0.35, min(1.0, float(scale)))
    if sc >= 0.999:
        return Image.alpha_composite(img, wm_full)
    bbox = wm_full.getbbox()
    if not bbox:
        return img
    cx = (bbox[0] + bbox[2]) // 2
    cy = (bbox[1] + bbox[3]) // 2
    crop = wm_full.crop(bbox)
    nw = max(1, int(round(crop.width * sc)))
    nh = max(1, int(round(crop.height * sc)))
    w_s = crop.resize((nw, nh), Image.LANCZOS)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ov.paste(w_s, (cx - nw // 2, cy - nh // 2))
    return Image.alpha_composite(img, ov)


def draw_native_boxes(img: Image.Image, lines, font, y: int):
    d = ImageDraw.Draw(img)
    asc, desc = font.getmetrics()
    lh = asc + desc
    px, py = int(lh * 0.30), int(lh * 0.10)
    r = int(lh * 0.25)
    cy = y
    for ln in lines:
        tw = text_w(d, ln, font)
        lx = (W - tw) // 2
        d.rounded_rectangle([lx - px, cy - py, lx + tw + px, cy + lh + py], radius=r, fill=(255, 255, 255, 252))
        d.text((lx, cy), ln, font=font, fill=INK)
        cy += lh + py * 2 - 2


def build_popup_png(popup: dict, out_png: str) -> str:
    """Render a crisp HD visual pop-up card or cutaway meme overlay onto a 1080x1920 RGBA canvas."""
    mode = popup.get("mode", "card")  # "card" | "cutaway"
    src = Image.open(popup["image"]).convert("RGBA")
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))

    if mode == "cutaway":
        # Centered HD visual cutaway inside safe video band (Y: 560..1180)
        box_w, box_h = int(popup.get("w", 960)), int(popup.get("h", 560))
        y_top = int(popup.get("y", 590))
        radius = 28
    else:
        # Floating picture-in-picture meme/reference card (upper-middle safe zone)
        box_w, box_h = int(popup.get("w", 640)), int(popup.get("h", 400))
        y_top = int(popup.get("y", 620))
        radius = 24

    fitted = ImageOps.fit(src, (box_w, box_h), method=Image.LANCZOS)
    mask = Image.new("L", (box_w, box_h), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, box_w - 1, box_h - 1], radius=radius, fill=255)
    rounded = Image.new("RGBA", (box_w, box_h), (0, 0, 0, 0))
    rounded.paste(fitted, (0, 0), mask)

    x_left = int(popup.get("x", (W - box_w) // 2))
    # Soft drop shadow + clean white border
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle(
        [x_left - 6, y_top + 10, x_left + box_w + 6, y_top + box_h + 18],
        radius=radius + 4, fill=(0, 0, 0, 155)
    )
    shadow = shadow.filter(ImageFilter.GaussianBlur(14))
    canvas = Image.alpha_composite(canvas, shadow)

    border = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(border).rounded_rectangle(
        [x_left - 6, y_top - 6, x_left + box_w + 6, y_top + box_h + 6],
        radius=radius + 4, fill=(255, 255, 255, 250)
    )
    canvas = Image.alpha_composite(canvas, border)

    pic_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    pic_layer.paste(rounded, (x_left, y_top))
    canvas = Image.alpha_composite(canvas, pic_layer)

    cap = popup.get("caption")
    if cap:
        d = ImageDraw.Draw(canvas)
        fc = tt(32, 800)
        tw = text_w(d, cap, fc)
        px, py = 20, 8
        lx = (W - tw) // 2
        ly = y_top + box_h - 24
        d.rounded_rectangle([lx - px, ly - py, lx + tw + px, ly + 42 + py], radius=12, fill=(17, 17, 19, 235))
        d.text((lx, ly), cap, font=fc, fill=(255, 255, 255))

    canvas.save(out_png)
    return out_png


def extract_segment(raw_mp4: str, start_s: float, dur_s: float, out_p: str, audio: bool = True):
    """Extract lossless-grade intermediate segment (CRF 15) to avoid generation blur."""
    cmd = [
        "ffmpeg", "-y", "-loglevel", "warning",
        "-ss", f"{start_s:.2f}", "-t", f"{dur_s:.2f}", "-i", raw_mp4,
        "-r", "30", "-c:v", "libx264", "-preset", "veryfast", "-crf", "15", "-pix_fmt", "yuv420p",
    ]
    if audio:
        cmd += ["-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2"]
    else:
        cmd += ["-an"]
    cmd.append(out_p)
    subprocess.run(cmd, check=True)
    return out_p


def detect_getout_trim(path: str, cut_len: float = 0.56):
    out = subprocess.run(
        ["ffmpeg", "-i", path, "-af", "silencedetect=noise=-30dB:d=0.05", "-f", "null", "-"],
        capture_output=True, text=True,
    ).stderr
    onset = 0.0
    for ln in out.splitlines():
        m = re.search(r"silence_end:\s*([0-9.]+)", ln)
        if m and float(m.group(1)) < 0.8:
            onset = float(m.group(1))
            break
    return onset, cut_len


def sanitize_sub_word(w: str) -> str:
    """Strip lebay punctuation (!, .., ..., ?!, trailing periods/commas) while keeping clean '?'."""
    w = str(w).strip()
    if not w or re.match(r"^\[.*\]$", w):
        return ""
    has_q = "?" in w and "!" not in w
    w = re.sub(r"[!.,;:\"\u201c\u201d\u2026]+", "", w).strip()
    w = re.sub(r"\?+", "?" if has_q else "", w).strip()
    return w


def shift_subtitles(phrases, scene_s: float, scene_e: float, hook_dur: float, relative_to_scene: bool = False):
    """Shift word-level karaoke phrases (or legacy string-list phrases) cleanly onto [hook_dur, hook_dur+scene_dur]."""
    out = []
    scene_len = max(0.0, scene_e - scene_s)
    for p in phrases:
        raw_words = p.get("words", [])
        if raw_words and isinstance(raw_words[0], dict):
            shifted_w = []
            for tok in raw_words:
                w_txt = sanitize_sub_word(tok.get("w", ""))
                if not w_txt:
                    continue
                ws = float(tok["s"]) if relative_to_scene else float(tok["s"]) - scene_s
                we = float(tok["e"]) if relative_to_scene else float(tok["e"]) - scene_s
                if we <= 0.0 or ws >= scene_len:
                    continue
                shifted_w.append({
                    "s": round(max(0.0, ws) + hook_dur, 3),
                    "e": round(min(scene_len, we) + hook_dur, 3),
                    "w": w_txt,
                })
            if shifted_w:
                out.append({"start": shifted_w[0]["s"], "end": shifted_w[-1]["e"], "words": shifted_w})
        else:
            ov_s = max(0.0, p["start"]) if relative_to_scene else max(p["start"], scene_s) - scene_s
            ov_e = min(scene_len, p["end"]) if relative_to_scene else min(p["end"], scene_e) - scene_s
            clean_ws = [sanitize_sub_word(w) for w in raw_words]
            clean_ws = [w for w in clean_ws if w]
            if ov_e - ov_s >= 0.14 and clean_ws:
                step = (ov_e - ov_s) / len(clean_ws)
                shifted_w = [
                    {
                        "s": round(hook_dur + ov_s + i * step, 3),
                        "e": round(hook_dur + ov_s + (i + 1) * step, 3),
                        "w": w,
                    }
                    for i, w in enumerate(clean_ws)
                ]
                out.append({"start": shifted_w[0]["s"], "end": shifted_w[-1]["e"], "words": shifted_w})
    return out


def build_subtitle_track(work_dir: str, clip_id: str, phrases, total_dur: float, y_pos: int, font_size: int = 60, stroke: int = 9, highlight_words=None, style_mode: str = "montserrat_caps"):
    """Render dynamic word-by-word active yellow karaoke subtitles synced tightly to spoken word timings."""
    sub_dir = os.path.join(work_dir, f"{clip_id}_subs")
    if os.path.exists(sub_dir):
        shutil.rmtree(sub_dir)
    os.makedirs(sub_dir)

    band_h = 220
    blank_path = os.path.join(sub_dir, "blank.png")
    Image.new("RGBA", (W, band_h), (0, 0, 0, 0)).save(blank_path)

    use_caps = style_mode == "montserrat_caps"
    if style_mode == "editorial_sentence":
        font_fn = lambda sz: jakarta(sz, 800)
    elif style_mode == "tiktok_classic":
        font_fn = lambda sz: tt(sz, 600)
    elif style_mode == "poppins_clean":
        font_fn = lambda sz: poppins(sz)
    else:
        font_fn = lambda sz: mont(sz, 900)
    font = font_fn(font_size)
    entries = []
    cur_t = 0.0
    frame_idx = 0

    for p in phrases:
        words_raw = p.get("words", [])
        if not words_raw or not isinstance(words_raw[0], dict):
            continue
        texts = [t["w"].upper() if use_caps else t["w"] for t in words_raw]
        # Measure phrase once so word positions stay rock-steady while yellow highlight jumps word-by-word
        tmp_d = ImageDraw.Draw(Image.new("RGBA", (W, band_h), (0, 0, 0, 0)))
        f_use = font
        sp = text_w(tmp_d, " ", f_use)
        ws = [text_w(tmp_d, w, f_use) for w in texts]
        tot = sum(ws) + sp * (len(texts) - 1)
        if tot > W - 120:
            f_use = font_fn(max(34, int(font_size * (W - 120) / tot)))
            sp = text_w(tmp_d, " ", f_use)
            ws = [text_w(tmp_d, w, f_use) for w in texts]
            tot = sum(ws) + sp * (len(texts) - 1)

        x0 = (W - tot) // 2
        ty = (band_h - f_use.size) // 2
        sw = max(2, stroke) if style_mode in ("tiktok_classic", "poppins_clean") else max(8, stroke)

        for wi, tok in enumerate(words_raw):
            st = max(cur_t, tok["s"])
            if wi + 1 < len(words_raw):
                et = min(total_dur, max(tok["e"], words_raw[wi + 1]["s"]))
            else:
                et = min(total_dur, tok["e"] + 0.08)
            if et - st < 0.05:
                continue
            if st - cur_t > 0.04:
                entries.append((blank_path, st - cur_t))

            im = Image.new("RGBA", (W, band_h), (0, 0, 0, 0))
            d = ImageDraw.Draw(im)
            x = x0
            for j, w in enumerate(texts):
                col = YELLOW if j == wi else (255, 255, 255)
                d.text((x, ty), w, font=f_use, fill=col, stroke_width=sw, stroke_fill=(0, 0, 0))
                x += ws[j] + sp

            png_path = os.path.join(sub_dir, f"k_{frame_idx:04d}.png")
            im.save(png_path)
            entries.append((png_path, et - st))
            cur_t = et
            frame_idx += 1

    if total_dur - cur_t > 0.03:
        entries.append((blank_path, total_dur - cur_t))
    if not entries:
        entries.append((blank_path, total_dur))

    concat_txt = os.path.join(sub_dir, "subs.txt")
    with open(concat_txt, "w", encoding="utf-8") as f:
        for path, dur in entries:
            esc = path.replace("\\", "/")
            f.write(f"file '{esc}'\n")
            f.write(f"duration {dur:.3f}\n")
        esc = entries[-1][0].replace("\\", "/")
        f.write(f"file '{esc}'\n")
    return concat_txt, y_pos - (band_h - font_size) // 2


def build_overlays(cfg: dict, wm_full, static_png: str, hook_png: str, wm_scale: float = 0.68):
    style = cfg["style"]
    ov_static = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ov_hook = None
    hook_lines = cfg.get("hook_lines", [])
    hide_hook = bool(cfg.get("hide_hook_after", style == "01_story_card"))
    has_game_cam = bool(cfg.get("game_crop") or cfg.get("cam_crop")) and style != "02_letterbox"

    if style == "01_story_card":
        if has_game_cam:
            # Safe-Zone lifted stack: Game at Y=275..883, Cam at Y=889..1469, WM cleanly in official Safe Zone below cam (Y~1480..1590)
            ov_static = draw_grad_band(ov_static, 0, 275, 175, 40, (10, 11, 14))
            ov_static = draw_grad_band(ov_static, 1450, H, 0, 230, (10, 11, 14))
            ImageDraw.Draw(ov_static).rectangle([0, 883, W, 889], fill=(12, 13, 16, 255))
            ov_static = apply_wm_default(ov_static, wm_full, scale=wm_scale)
        else:
            ov_static = draw_grad_band(ov_static, 0, 490, 255, 255, (12, 13, 16))
            ov_static = draw_grad_band(ov_static, 490, 610, 255, 0, (12, 13, 16))
            ov_static = draw_grad_band(ov_static, 1080, 1230, 0, 255, (12, 13, 16))
            ov_static = draw_grad_band(ov_static, 1230, H, 255, 255, (12, 13, 16))
            ov_static = apply_wm_default(ov_static, wm_full, scale=wm_scale)

        ov_hook = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov_hook)
        lines_use = hook_lines[:3]
        n_lines = max(1, len(lines_use))
        line_h = 62
        pad_top, pad_bot = 56, 38
        card_h = pad_top + n_lines * line_h + pad_bot
        cx0, cx1 = (80, W - 80) if has_game_cam else (84, W - 110)
        cy0 = 965 if has_game_cam else 1135
        cy1 = cy0 + card_h
        d.rounded_rectangle([cx0, cy0, cx1, cy1], radius=24, fill=(252, 252, 252, 255))
        tab_txt = cfg.get("tab_label", "LIVE STREAM").upper()
        ftab = mont(26, 800)
        d.rounded_rectangle([cx0 + 24, cy0 - 28, cx0 + 24 + text_w(d, tab_txt, ftab) + 36, cy0 + 26], radius=10, fill=INK)
        d.text((cx0 + 42, cy0 - 17), tab_txt, font=ftab, fill=(255, 255, 255))
        fc = mont(40, 900)
        ccx = (cx0 + cx1) // 2
        red_terms = set(t.upper() for t in cfg.get("accent_words", []))
        row_y = cy0 + pad_top
        for line in lines_use:
            segs = []
            for tok in line.upper().split():
                col = RED if re.sub(r"[^A-Z0-9\.]", "", tok) in red_terms else INK
                segs.append((tok + " ", col))
            if segs:
                segs[-1] = (segs[-1][0].rstrip(), segs[-1][1])
            tot = sum(text_w(d, t, fc) for t, _ in segs)
            f_row = fc
            if tot > (cx1 - cx0 - 64):
                f_row = mont(max(26, int(40 * (cx1 - cx0 - 64) / tot)), 900)
                tot = sum(text_w(d, t, f_row) for t, _ in segs)
            x = ccx - tot // 2
            for t, col in segs:
                d.text((x, row_y), t, font=f_row, fill=col)
                x += text_w(d, t, f_row)
            row_y += line_h

    elif style == "02_letterbox":
        ov_static = draw_grad_band(ov_static, 0, 620, 215, 0, (0, 0, 0))
        ov_static = draw_grad_band(ov_static, 1340, H, 0, 200, (0, 0, 0))
        d = ImageDraw.Draw(ov_static)
        kicker = cfg.get("kicker", "")
        if kicker:
            d.text((70, 238), kicker, font=tt(34, 750), fill=(248, 248, 248), stroke_width=4, stroke_fill=(0, 0, 0))
        fa = anton(84)
        for ln in hook_lines[:2]:
            while text_w(d, ln.upper(), fa) > W - 140 and fa.size > 44:
                fa = anton(fa.size - 2)
        yellow_terms = set(t.upper() for t in cfg.get("accent_words", []))
        ry = 314
        for ln in hook_lines[:2]:
            x = 68
            for tok in ln.upper().split():
                clean = re.sub(r"[^A-Z0-9\?!]", "", tok)
                col = YELLOW if clean in yellow_terms else (255, 255, 255)
                d.text((x, ry), tok + " ", font=fa, fill=col, stroke_width=5, stroke_fill=(0, 0, 0))
                x += text_w(d, tok + " ", fa)
            ry += int(fa.size * 1.24)
        ov_static = apply_wm_default(ov_static, wm_full, scale=wm_scale)

    elif style == "03_split_game_cam":
        ov_static = draw_grad_band(ov_static, 1380, H, 0, 210, (0, 0, 0))
        d = ImageDraw.Draw(ov_static)
        seam_y = 808 if has_game_cam else 896
        d.rectangle([0, seam_y, W, seam_y + 8], fill=(0, 0, 0, 255))
        if hook_lines:
            if hide_hook:
                ov_hook = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                draw_native_boxes(ov_hook, hook_lines, tt(52, 750), 235 if has_game_cam else 220)
            else:
                draw_native_boxes(ov_static, hook_lines, tt(54, 700), 220)
        ov_static = apply_wm_default(ov_static, wm_full, scale=wm_scale)

    elif style == "04_header_band":
        # Outlined centered white-with-thick-black-stroke header on pure white band
        d = ImageDraw.Draw(ov_static)
        band_h = 470 if has_game_cam else 548
        d.rectangle([0, 0, W, band_h], fill=(255, 255, 255, 255))
        lines_h4 = hook_lines[:3]
        f_h4 = jakarta(56 if has_game_cam else 58, 700)
        for ln in lines_h4:
            while text_w(d, ln, f_h4) > W - 120 and f_h4.size > 34:
                f_h4 = jakarta(f_h4.size - 2, 700)
        line_gap = int(f_h4.size * 1.38)
        block_h = line_gap * len(lines_h4)
        y_cur = max(170, (band_h - block_h) // 2 + 45)
        for ln in lines_h4:
            tw = text_w(d, ln, f_h4)
            d.text(((W - tw) // 2, y_cur), ln, font=f_h4, fill=(255, 255, 255), stroke_width=8, stroke_fill=(0, 0, 0))
            y_cur += line_gap
        if has_game_cam:
            d.rectangle([0, 1078, W, 1084], fill=(0, 0, 0, 255))
        ov_static = draw_grad_band(ov_static, 1360, H, 0, 215, (0, 0, 0))
        ov_static = apply_wm_default(ov_static, wm_full, scale=wm_scale)

    elif style == "05_native_tiktok":
        if has_game_cam:
            ImageDraw.Draw(ov_static).rectangle([0, 848, W, 854], fill=(0, 0, 0, 255))
        ov_static = draw_grad_band(ov_static, 1360, H, 0, 215, (0, 0, 0))
        if hook_lines:
            if hide_hook:
                ov_hook = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                draw_native_boxes(ov_hook, hook_lines, mont(48, 800), 275 if has_game_cam else 240)
            else:
                draw_native_boxes(ov_static, hook_lines, mont(50, 800), 240)
        ov_static = apply_wm_default(ov_static, wm_full, scale=wm_scale)

    elif style == "06_classic_meme":
        # Editorial bold-black centered white header + cinematic 16:9 middle window + subtitle below video
        d = ImageDraw.Draw(ov_static)
        band_h = 430 if has_game_cam else 415
        d.rectangle([0, 0, W, band_h], fill=(250, 250, 250, 255))
        lines_h6 = hook_lines[:2]
        fmeme = jakarta(54 if has_game_cam else 56, 800)
        for ln in lines_h6:
            while text_w(d, ln, fmeme) > W - 120 and fmeme.size > 34:
                fmeme = jakarta(fmeme.size - 2, 800)
        line_gap = int(fmeme.size * 1.35)
        block_h = line_gap * len(lines_h6)
        my = max(165, (band_h - block_h) // 2 + 28)
        for ln in lines_h6:
            tw = text_w(d, ln, fmeme)
            d.text(((W - tw) // 2, my), ln, font=fmeme, fill=INK)
            my += line_gap
        if has_game_cam:
            d.rectangle([0, 1044, W, 1050], fill=(0, 0, 0, 255))
        ov_static = draw_grad_band(ov_static, 1360, H, 0, 215, (0, 0, 0))
        ov_static = apply_wm_default(ov_static, wm_full, scale=wm_scale)

    elif style == "07_deadpan_quote":
        if has_game_cam:
            ImageDraw.Draw(ov_static).rectangle([0, 993, W, 999], fill=(0, 0, 0, 255))
        ov_static = draw_grad_band(ov_static, 1380, H, 0, 210, (0, 0, 0))
        if hook_lines:
            quote = hook_lines[0]
            target_im = Image.new("RGBA", (W, H), (0, 0, 0, 0)) if hide_hook else ov_static
            dq = ImageDraw.Draw(target_im)
            fq = tt(50 if has_game_cam else 52, 850)
            while text_w(dq, quote, fq) > W - 130 and fq.size > 32:
                fq = tt(fq.size - 2, 850)
            tw = text_w(dq, quote, fq)
            dq.text(((W - tw) // 2, 950 if has_game_cam else 895), quote, font=fq, fill=(255, 255, 255), stroke_width=7, stroke_fill=(0, 0, 0))
            if hide_hook:
                ov_hook = target_im
        ov_static = apply_wm_default(ov_static, wm_full, scale=wm_scale)

    elif style == "08_square_quote":
        # 1:1 square video (Y: 380..1460) in pure black 9:16 + TikTok Sans Bold outlined center quote
        if hook_lines:
            lines_08 = hook_lines[:2]
            target_im = Image.new("RGBA", (W, H), (0, 0, 0, 0)) if hide_hook else ov_static
            d08 = ImageDraw.Draw(target_im)
            f08 = tt(48, 600)
            for ln in lines_08:
                while text_w(d08, ln, f08) > W - 120 and f08.size > 30:
                    f08 = tt(f08.size - 2, 600)
            target_im = draw_centered_caption(
                target_im, lines_08, f08, y_center=int(cfg.get("caption_y", 1045)),
                line_mult=1.22, stroke_w=2, shadow_blur=3, shadow_alpha=95, shadow_offset=(0, 2),
            )
            if hide_hook:
                ov_hook = target_im
            else:
                ov_static = target_im
        ov_static = apply_wm_default(ov_static, wm_full, scale=wm_scale)

    elif style == "09_cinema_letterbox":
        # Uncropped 16:9 video (Y: 656..1264) in pure black 9:16 + TikTok Sans Bold lower-in-frame caption
        if hook_lines:
            lines_09 = hook_lines[:2]
            target_im = Image.new("RGBA", (W, H), (0, 0, 0, 0)) if hide_hook else ov_static
            d09 = ImageDraw.Draw(target_im)
            f09 = tt(46, 600)
            for ln in lines_09:
                while text_w(d09, ln, f09) > W - 130 and f09.size > 28:
                    f09 = tt(f09.size - 2, 600)
            target_im = draw_centered_caption(
                target_im, lines_09, f09, y_center=int(cfg.get("caption_y", 1135)),
                line_mult=1.22, stroke_w=2, shadow_blur=3, shadow_alpha=95, shadow_offset=(0, 2),
            )
            if hide_hook:
                ov_hook = target_im
            else:
                ov_static = target_im
        ov_static = apply_wm_default(ov_static, wm_full, scale=wm_scale)

    elif style == "10_fullbleed_caption":
        # Full-bleed 9:16 vertical + clean geometric Poppins Bold lower-mid caption with soft dark shadow
        ov_static = draw_grad_band(ov_static, 1360, H, 0, 185, (0, 0, 0))
        if hook_lines:
            lines_10 = hook_lines[:2]
            target_im = Image.new("RGBA", (W, H), (0, 0, 0, 0)) if hide_hook else ov_static
            d10 = ImageDraw.Draw(target_im)
            f10 = poppins(50)
            for ln in lines_10:
                while text_w(d10, ln, f10) > W - 140 and f10.size > 30:
                    f10 = poppins(f10.size - 2)
            target_im = draw_centered_caption(
                target_im, lines_10, f10, y_center=int(cfg.get("caption_y", 1235)),
                line_mult=1.26, stroke_w=1, shadow_blur=10, shadow_alpha=220, shadow_offset=(0, 4),
            )
            if hide_hook:
                ov_hook = target_im
            else:
                ov_static = target_im
        ov_static = apply_wm_default(ov_static, wm_full, scale=wm_scale)

    else:
        raise ValueError(f"Unsupported style: {style}")

    ov_static.save(static_png)
    if ov_hook is not None:
        ov_hook.save(hook_png)
    return ov_hook is not None


def render_single(cfg: dict, defaults: dict):
    cid = cfg["id"]
    out_dir = defaults["out_dir"]
    work_dir = defaults["work_dir"]
    sfx_dir = defaults.get("sfx_dir", DEFAULT_SFX_DIR)
    os.makedirs(out_dir, exist_ok=True)
    os.makedirs(work_dir, exist_ok=True)

    # Warn if raw source is sub-HD (< 720p)
    src_info = probe_video_info(cfg["raw"])
    if src_info["height"] < 720:
        print(f"WARNING [{cid}]: source video is {src_info['width']}x{src_info['height']} (<720p) — re-download >=1080p for crisp HD output!")

    wm_path = cfg.get("watermark_png") if "watermark_png" in cfg else defaults.get("watermark_png")
    wm_opacity = float(cfg.get("wm_opacity", defaults.get("wm_opacity", 0.48)))
    wm_scale = float(cfg.get("wm_scale", defaults.get("wm_scale", 0.68)))
    wm_full = load_wm(wm_path, opacity=wm_opacity)

    scene_s, scene_e = cfg["scene"]
    scene_mp4 = extract_segment(cfg["raw"], scene_s, scene_e - scene_s, os.path.join(work_dir, f"{cid}_scene.mp4"), audio=True)
    scene_dur = probe_dur(scene_mp4)

    hook_mode = cfg.get("hook_mode", defaults.get("hook_mode", "broll"))  # "broll" | "freeze" | "none"
    hook_mp3 = cfg.get("hook_mp3")
    hook_speed = float(cfg.get("hook_speed", 1.18))
    if hook_mode != "none" and hook_mp3 and os.path.exists(hook_mp3):
        hook_dur = round(probe_dur(hook_mp3) / hook_speed + 0.12, 2)
    elif hook_mode != "none":
        hook_dur = float(cfg.get("hook_dur", 3.0))
    else:
        hook_dur = 0.0

    use_getout = cfg.get("use_getout", defaults.get("use_getout", True))
    outro_pad = 0.45 if use_getout else 0.0
    total_dur = round(hook_dur + scene_dur + outro_pad, 2)
    out_mp4 = os.path.join(out_dir, cfg["out_name"])

    broll_mp4 = None
    if hook_mode == "broll" and hook_dur > 0:
        broll_s = float(cfg.get("broll_start", 0.0))
        broll_mp4 = extract_segment(cfg["raw"], broll_s, hook_dur + 0.15, os.path.join(work_dir, f"{cid}_broll.mp4"), audio=False)

    static_png = os.path.join(work_dir, f"{cid}_static.png")
    hook_png = os.path.join(work_dir, f"{cid}_hook.png")
    has_hook_png = build_overlays(cfg, wm_full, static_png, hook_png, wm_scale=wm_scale)

    # Prepare contextual visual pop-ups / authentic reaction memes (supports resources/memes/ shorthand)
    popups_prepared = []
    for pidx, pop in enumerate(cfg.get("popups", [])):
        img_ref = pop.get("image")
        if img_ref and not os.path.exists(img_ref):
            cand_meme = os.path.join(DEFAULT_MEME_DIR, img_ref)
            if os.path.exists(cand_meme):
                pop = dict(pop, image=cand_meme)
                img_ref = cand_meme
        if img_ref and os.path.exists(img_ref):
            pop_png = build_popup_png(pop, os.path.join(work_dir, f"{cid}_popup_{pidx}.png"))
            t_start = round(hook_dur + float(pop["scene_t"]), 2)
            t_end = round(min(total_dur, t_start + float(pop.get("duration", 2.2))), 2)
            pop_sfx = pop.get("sfx")
            pop_sfx_path = None
            if pop_sfx:
                cand = pop_sfx if os.path.isabs(pop_sfx) else os.path.join(sfx_dir, pop_sfx)
                if os.path.exists(cand):
                    pop_sfx_path = cand
            popups_prepared.append({"png": pop_png, "t0": t_start, "t1": t_end, "sfx": pop_sfx_path, "sfx_vol": float(pop.get("sfx_vol", 0.45))})

    # Subtitles
    subs_raw = []
    if cfg.get("subtitles_json") and os.path.exists(cfg["subtitles_json"]):
        loaded = json.load(open(cfg["subtitles_json"], encoding="utf-8"))
        subs_raw = loaded[cid] if isinstance(loaded, dict) and cid in loaded else loaded
    shifted_subs = shift_subtitles(subs_raw, scene_s, scene_e, hook_dur, relative_to_scene=cfg.get("subs_relative", False))
    has_game_cam = bool(cfg.get("game_crop") or cfg.get("cam_crop")) and cfg["style"] != "02_letterbox"
    if has_game_cam:
        sub_y_default = {
            "01_story_card": 848,
            "03_split_game_cam": 772,
            "04_header_band": 1042,
            "05_native_tiktok": 815,
            "06_classic_meme": 1028,
            "07_deadpan_quote": 958,
        }.get(cfg["style"], 1000)
    else:
        sub_y_default = {
            "01_story_card": 1170,
            "02_letterbox": 1295,
            "03_split_game_cam": 856,
            "06_classic_meme": 1225,
            "08_square_quote": 1290,
            "09_cinema_letterbox": 1315,
            "10_fullbleed_caption": 1365,
        }.get(cfg["style"], 1255)
    sub_style = {
        "06_classic_meme": "editorial_sentence",
        "08_square_quote": "tiktok_classic",
        "09_cinema_letterbox": "tiktok_classic",
        "10_fullbleed_caption": "poppins_clean",
    }.get(cfg["style"], "montserrat_caps")
    sub_default_size = 50 if sub_style in ("tiktok_classic", "poppins_clean") else (56 if sub_style == "editorial_sentence" else 60)
    sub_default_stroke = 2 if sub_style == "tiktok_classic" else (3 if sub_style == "poppins_clean" else (8 if sub_style == "editorial_sentence" else 9))
    sub_concat, sub_y = build_subtitle_track(
        work_dir, cid, shifted_subs, total_dur,
        y_pos=int(cfg.get("sub_y", sub_y_default)),
        font_size=int(cfg.get("sub_size", sub_default_size)),
        stroke=int(cfg.get("sub_stroke", sub_default_stroke)),
        highlight_words=cfg.get("highlight_words"),
        style_mode=sub_style,
    )

    # Dynamic FFmpeg input list
    cmd = ["ffmpeg", "-y", "-loglevel", "warning"]
    in_idx = 0
    broll_idx = None
    if broll_mp4:
        cmd += ["-i", broll_mp4]
        broll_idx = in_idx; in_idx += 1
    cmd += ["-i", scene_mp4]
    scene_idx = in_idx; in_idx += 1
    cmd += ["-i", static_png]
    static_idx = in_idx; in_idx += 1
    cmd += ["-f", "concat", "-safe", "0", "-i", sub_concat]
    sub_idx = in_idx; in_idx += 1

    hook_a_idx = None
    if hook_mp3 and hook_dur > 0 and os.path.exists(hook_mp3):
        cmd += ["-i", hook_mp3]
        hook_a_idx = in_idx; in_idx += 1

    # Multi-beat comedic sound design: sfx_events list + backward-compatible mid_sfx
    sfx_events_raw = list(cfg.get("sfx_events", []))
    if cfg.get("mid_sfx"):
        sfx_events_raw.append(cfg["mid_sfx"])
    sfx_inputs = []
    for ev in sfx_events_raw:
        fn, t_spec, vol, trim_s = ev
        sfx_p = fn if os.path.isabs(fn) else os.path.join(sfx_dir, fn)
        if os.path.exists(sfx_p):
            cmd += ["-i", sfx_p]
            abs_t = max(0.0, hook_dur - 0.10) if t_spec == "hook_end" else round(hook_dur + float(t_spec), 2)
            sfx_inputs.append({"idx": in_idx, "t": abs_t, "vol": float(vol), "trim": trim_s})
            in_idx += 1

    getout_idx = None
    getout_path = os.path.join(sfx_dir, "get_out.mp3")
    if use_getout and os.path.exists(getout_path):
        cmd += ["-i", getout_path]
        getout_idx = in_idx; in_idx += 1

    hook_png_idx = None
    if has_hook_png:
        cmd += ["-i", hook_png]
        hook_png_idx = in_idx; in_idx += 1

    for pop in popups_prepared:
        cmd += ["-i", pop["png"]]
        pop["v_idx"] = in_idx; in_idx += 1
        if pop["sfx"]:
            cmd += ["-i", pop["sfx"]]
            pop["a_idx"] = in_idx; in_idx += 1
        else:
            pop["a_idx"] = None

    # Audio filter graph
    hook_ms = int(round(hook_dur * 1000))
    a_parts = [
        f"[{scene_idx}:a]aresample=48000,aformat=channel_layouts=stereo,loudnorm=I=-15:TP=-1.5:LRA=11,"
        f"adelay={hook_ms}|{hook_ms},apad=whole_dur={total_dur:.2f}[main_a]"
    ]
    mix_labels = ["[main_a]"]
    if hook_a_idx is not None:
        a_parts.append(
            f"[{hook_a_idx}:a]aresample=48000,aformat=channel_layouts=stereo,atempo={hook_speed:.2f},"
            f"adelay=30|30,volume=1.35[hook_a]"
        )
        mix_labels.append("[hook_a]")
    for si, sev in enumerate(sfx_inputs):
        sfx_ms = int(round(sev["t"] * 1000))
        trim_s = sev["trim"]
        trim_f = f",atrim=0:{float(trim_s):.2f},afade=t=out:st={max(0.0, float(trim_s)-0.12):.2f}:d=0.12" if trim_s else ""
        lbl = f"[sfx_{si}]"
        a_parts.append(
            f"[{sev['idx']}:a]aresample=48000,aformat=channel_layouts=stereo{trim_f},"
            f"adelay={sfx_ms}|{sfx_ms},volume={sev['vol']:.2f}{lbl}"
        )
        mix_labels.append(lbl)
    for pidx, pop in enumerate(popups_prepared):
        if pop["a_idx"] is not None:
            p_ms = int(round(pop["t0"] * 1000))
            lbl = f"[pop_a_{pidx}]"
            a_parts.append(
                f"[{pop['a_idx']}:a]aresample=48000,aformat=channel_layouts=stereo,"
                f"adelay={p_ms}|{p_ms},volume={pop['sfx_vol']:.2f}{lbl}"
            )
            mix_labels.append(lbl)
    if getout_idx is not None:
        onset, cut_len = detect_getout_trim(getout_path)
        start_ms = int(round((total_dur - cut_len) * 1000))
        a_parts.append(
            f"[{getout_idx}:a]aresample=48000,aformat=channel_layouts=stereo,"
            f"atrim=start={onset:.2f}:end={onset + cut_len:.2f},asetpts=PTS-STARTPTS,"
            f"adelay={start_ms}|{start_ms},volume=0.82[end_sfx]"
        )
        mix_labels.append("[end_sfx]")

    if len(mix_labels) == 1:
        audio_fc = ";".join(a_parts) + ";[main_a]alimiter=limit=0.95[aout]"
    else:
        audio_fc = ";".join(a_parts) + f";{''.join(mix_labels)}amix=inputs={len(mix_labels)}:duration=first:dropout_transition=0:normalize=0,alimiter=limit=0.95[aout]"

    # Video pre-chain (broll | freeze | none)
    d_str = f"{total_dur:.2f}"
    if broll_idx is not None:
        v_pre = (
            f"[{broll_idx}:v]fps=30,trim=0:{hook_dur:.2f},setpts=PTS-STARTPTS,hue=s=0,setsar=1,format=yuv420p[vbroll];"
            f"[{scene_idx}:v]fps=30,tpad=stop_duration={outro_pad:.2f}:stop_mode=clone,setpts=PTS-STARTPTS,setsar=1,format=yuv420p[vscene];"
            f"[vbroll][vscene]concat=n=2:v=1:a=0,setpts=PTS-STARTPTS[vraw];"
        )
    elif hook_mode == "freeze" and hook_dur > 0:
        v_pre = (
            f"[{scene_idx}:v]fps=30,tpad=start_duration={hook_dur:.2f}:start_mode=clone:"
            f"stop_duration={outro_pad:.2f}:stop_mode=clone,setpts=PTS-STARTPTS,"
            f"hue=s=0:enable='lt(t,{hook_dur:.2f})'[vraw];"
        )
    else:
        v_pre = (
            f"[{scene_idx}:v]fps=30,tpad=stop_duration={outro_pad:.2f}:stop_mode=clone,setpts=PTS-STARTPTS[vraw];"
        )

    # HD Lanczos scaling + full uncropped 16:9 gameplay + crisp facecam + solid/blur background
    st = cfg["style"]
    cx = float(cfg.get("crop_x", 0.45))
    cy = float(cfg.get("crop_y", 0.45))
    bg_mode = str(cfg.get("bg_mode", defaults.get("bg_mode", "solid"))).lower()  # "solid" | "blur"
    blur_sigma = float(cfg.get("bg_blur_sigma", defaults.get("bg_blur_sigma", 6.0)))
    blur_dim = float(cfg.get("bg_blur_dim", defaults.get("bg_blur_dim", 0.26)))
    blur_sat = float(cfg.get("bg_blur_sat", defaults.get("bg_blur_sat", 1.45)))
    sharp = "unsharp=3:3:0.35:3:3:0.0"

    def blur_bg_filter(src_lbl: str, bg_crop: str = "") -> str:
        # Fast silky vibrant ambient blur from active frame region + subtle dark tint for contrast
        cf = f"crop={bg_crop}," if bg_crop else "crop=iw:ih*0.76:0:ih*0.06,"
        return (
            f"[{src_lbl}]{cf}scale=180:320:force_original_aspect_ratio=increase,crop=180:320,"
            f"gblur=sigma={blur_sigma:.1f},scale=1080:1920:flags=bilinear,"
            f"eq=saturation={blur_sat:.2f}:contrast=1.08,"
            f"drawbox=x=0:y=0:w=1080:h=1920:color=black@{blur_dim:.2f}:t=fill[bg];"
        )

    def stack_uncropped_game_cam(bg_col: str, gy: int, gh: int, cy_pos: int, ch: int):
        gc = cfg.get("game_crop", "iw:ih:0:0")
        cc = cfg.get("cam_crop")
        if bg_mode == "blur":
            if cc:
                return (
                    v_pre + "[vraw]split=3[vbg][va][vb];" + blur_bg_filter("vbg") +
                    f"[va]crop={gc},scale=1080:{gh}:force_original_aspect_ratio=decrease:flags=lanczos[vgame];"
                    f"[vb]crop={cc},scale=1080:{ch}:force_original_aspect_ratio=increase:flags=lanczos,"
                    f"crop=1080:{ch}:(iw-1080)*0.45:(ih-{ch})*0.35,{sharp}[vcam];"
                    f"[bg][vgame]overlay=(W-w)/2:{gy}+{gh}-h:eof_action=repeat[vtmp];"
                    f"[vtmp][vcam]overlay=0:{cy_pos}:eof_action=repeat[vcomp]"
                )
            return (
                v_pre + "[vraw]split=2[vbg][va];" + blur_bg_filter("vbg") +
                f"[va]crop={gc},scale=1080:{gh}:force_original_aspect_ratio=decrease:flags=lanczos[vgame];"
                f"[bg][vgame]overlay=(W-w)/2:{gy}+({gh}-h)/2:eof_action=repeat[vcomp]"
            )
        if cc:
            return (
                v_pre + f"color=c={bg_col}:s=1080x1920:r=30:d={d_str}[bg];"
                "[vraw]split=2[va][vb];"
                f"[va]crop={gc},scale=1080:{gh}:force_original_aspect_ratio=decrease:flags=lanczos[vgame];"
                f"[vb]crop={cc},scale=1080:{ch}:force_original_aspect_ratio=increase:flags=lanczos,"
                f"crop=1080:{ch}:(iw-1080)*0.45:(ih-{ch})*0.35,{sharp}[vcam];"
                f"[bg][vgame]overlay=(W-w)/2:{gy}+{gh}-h:eof_action=repeat[vtmp];"
                f"[vtmp][vcam]overlay=0:{cy_pos}:eof_action=repeat[vcomp]"
            )
        return (
            v_pre + f"color=c={bg_col}:s=1080x1920:r=30:d={d_str}[bg];"
            f"[vraw]crop={gc},scale=1080:{gh}:force_original_aspect_ratio=decrease:flags=lanczos,"
            f"pad=1080:{gh}:(ow-iw)/2:(oh-ih)/2:color={bg_col}[vgame];"
            f"[bg][vgame]overlay=0:{gy}:eof_action=repeat[vcomp]"
        )

    if st == "01_story_card":
        if has_game_cam:
            v_base = stack_uncropped_game_cam("#0C0D10", gy=275, gh=608, cy_pos=889, ch=580)
        elif bg_mode == "blur":
            v_base = (
                v_pre + "[vraw]split=2[vbg][va];" + blur_bg_filter("vbg") +
                "[va]crop=iw*0.94:ih*0.725:iw*0.03:ih*0.275,"
                "scale=1080:740:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:740:(iw-1080)/2:(ih-740)*0.42[v1];"
                "[bg][v1]overlay=0:490:eof_action=repeat[vcomp]"
            )
        else:
            v_base = (
                v_pre + f"color=c=#0C0D10:s=1080x1920:r=30:d={d_str}[bg];"
                "[vraw]crop=iw*0.94:ih*0.725:iw*0.03:ih*0.275,"
                "scale=1080:740:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:740:(iw-1080)/2:(ih-740)*0.42[v1];"
                "[bg][v1]overlay=0:490:eof_action=repeat[vcomp]"
            )
    elif st == "02_letterbox":
        gc02 = cfg.get("game_crop")
        if gc02 or cfg.get("keep_full_frame", True):
            c_f = f"crop={gc02}," if gc02 else ""
            if bg_mode == "blur":
                v_base = (
                    v_pre + "[vraw]split=2[vbg][va];" + blur_bg_filter("vbg") +
                    f"[va]{c_f}scale=1080:608:force_original_aspect_ratio=decrease:flags=lanczos[v1];"
                    "[bg][v1]overlay=(W-w)/2:650+(608-h)/2:eof_action=repeat[vcomp]"
                )
            else:
                v_base = (
                    v_pre + f"color=c=black:s=1080x1920:r=30:d={d_str}[bg];"
                    f"[vraw]{c_f}scale=1080:608:force_original_aspect_ratio=decrease:flags=lanczos,"
                    "pad=1080:608:(ow-iw)/2:(oh-ih)/2:color=black[v1];"
                    "[bg][v1]overlay=0:650:eof_action=repeat[vcomp]"
                )
        else:
            v_base = (
                v_pre + f"color=c=black:s=1080x1920:r=30:d={d_str}[bg];"
                "[vraw]crop=iw*0.94:ih*0.725:iw*0.03:ih*0.275,"
                "scale=1080:608:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:608:(iw-1080)/2:(ih-608)*0.42[v1];"
                "[bg][v1]overlay=0:650:eof_action=repeat[vcomp]"
            )
    elif st == "03_split_game_cam":
        if has_game_cam:
            v_base = stack_uncropped_game_cam("#0B0C10", gy=200, gh=608, cy_pos=814, ch=850)
        else:
            top_crop = cfg.get("top_crop", "iw*0.48:ih*0.45:iw*0.27:ih*0.17")
            bot_crop = cfg.get("bot_crop", "iw*0.30:ih*0.30:iw*0.012:ih*0.68")
            v_base = (
                v_pre + f"color=c=black:s=1080x1920:r=30:d={d_str}[bg];"
                "[vraw]split=2[va][vb];"
                f"[va]crop={top_crop},scale=1080:896:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:896,{sharp}[vtop];"
                f"[vb]crop={bot_crop},scale=1080:1016:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1016:(iw-1080)*0.45:(ih-1016)*0.35,{sharp}[vbot];"
                "[bg][vtop]overlay=0:0:eof_action=repeat[vtmp];[vtmp][vbot]overlay=0:904:eof_action=repeat[vcomp]"
            )
    elif st == "04_header_band":
        if has_game_cam:
            v_base = stack_uncropped_game_cam("#0B0C10", gy=470, gh=608, cy_pos=1084, ch=580)
        else:
            v_base = (
                v_pre + f"color=c=white:s=1080x1920:r=30:d={d_str}[bg];"
                f"[vraw]scale=1080:1372:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1372:(iw-1080)*{cx:.2f}:(ih-1372)*{cy:.2f},{sharp}[v1];"
                "[bg][v1]overlay=0:548:eof_action=repeat[vcomp]"
            )
    elif st == "05_native_tiktok":
        if has_game_cam:
            v_base = stack_uncropped_game_cam("#0B0C10", gy=240, gh=608, cy_pos=854, ch=810)
        else:
            v_base = (
                v_pre + f"color=c=black:s=1080x1920:r=30:d={d_str}[bg];"
                f"[vraw]scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1920:(iw-1080)*{cx:.2f}:(ih-1920)*{cy:.2f},{sharp}[v1];"
                "[bg][v1]overlay=0:0:eof_action=repeat[vcomp]"
            )
    elif st == "06_classic_meme":
        if has_game_cam:
            v_base = stack_uncropped_game_cam("#0B0C10", gy=436, gh=608, cy_pos=1050, ch=580)
        else:
            # Editorial layout: white header band on top, uncropped 16:9 video centered below it over blurred/dark ambient backdrop
            v_base = (
                v_pre + "[vraw]split=2[vbg][va];" + blur_bg_filter("vbg") +
                "[va]scale=1080:690:force_original_aspect_ratio=increase:flags=lanczos,"
                f"crop=1080:690:(iw-1080)*{cx:.2f}:(ih-690)*{cy:.2f},{sharp}[v1];"
                "[bg][v1]overlay=0:485:eof_action=repeat[vcomp]"
            )
    elif st == "07_deadpan_quote":
        if has_game_cam:
            v_base = stack_uncropped_game_cam("#0B0C10", gy=385, gh=608, cy_pos=999, ch=665)
        else:
            cam_crop = cfg.get("cam_crop", "iw*0.28:ih*0.30:iw*0.012:ih*0.68")
            v_base = (
                v_pre + f"color=c=black:s=1080x1920:r=30:d={d_str}[bg];"
                "[vraw]split=2[va][vb];"
                f"[va]scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1920:(iw-1080)*{cx:.2f}:(ih-1920)*{cy:.2f},{sharp}[vmain];"
                f"[vb]crop={cam_crop},scale=380:340:force_original_aspect_ratio=increase:flags=lanczos,crop=380:340,{sharp}[vcam];"
                "[bg][vmain]overlay=0:0:eof_action=repeat[vtmp];[vtmp][vcam]overlay=590:1245:eof_action=repeat[vcomp]"
            )
    elif st == "08_square_quote":
        v_base = (
            v_pre + f"color=c=black:s=1080x1920:r=30:d={d_str}[bg];"
            f"[vraw]scale=1080:1080:force_original_aspect_ratio=increase:flags=lanczos,"
            f"crop=1080:1080:(iw-1080)*{cx:.2f}:(ih-1080)*{cy:.2f},{sharp}[v1];"
            "[bg][v1]overlay=0:380:eof_action=repeat[vcomp]"
        )
    elif st == "09_cinema_letterbox":
        v_base = (
            v_pre + f"color=c=black:s=1080x1920:r=30:d={d_str}[bg];"
            "[vraw]scale=1080:608:force_original_aspect_ratio=decrease:flags=lanczos,"
            "pad=1080:608:(ow-iw)/2:(oh-ih)/2:color=black[v1];"
            "[bg][v1]overlay=0:656:eof_action=repeat[vcomp]"
        )
    elif st == "10_fullbleed_caption":
        v_base = (
            v_pre + f"color=c=black:s=1080x1920:r=30:d={d_str}[bg];"
            f"[vraw]scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,"
            f"crop=1080:1920:(iw-1080)*{cx:.2f}:(ih-1920)*{cy:.2f},{sharp}[v1];"
            "[bg][v1]overlay=0:0:eof_action=repeat[vcomp]"
        )

    # Layer order: video -> timed popups -> static overlay (headers + WM always on top!) -> hook card (Style 01) -> subtitles
    cur_v = "[vcomp]"
    v_chain = v_base
    for pidx, pop in enumerate(popups_prepared):
        nxt = f"[vpop{pidx}]"
        v_chain += f";{cur_v}[{pop['v_idx']}:v]overlay=0:0:eof_action=repeat:enable='between(t,{pop['t0']:.2f},{pop['t1']:.2f})'{nxt}"
        cur_v = nxt

    v_chain += f";{cur_v}[{static_idx}:v]overlay=0:0:eof_action=repeat[vstat];[{sub_idx}:v]fps=30[vsub]"
    if hook_png_idx is not None and hook_dur > 0:
        v_chain += (
            f";[vstat][{hook_png_idx}:v]overlay=0:0:eof_action=repeat:enable='between(t,0,{hook_dur:.2f})'[vhook]"
            f";[vhook][vsub]overlay=0:{sub_y}:eof_action=pass,format=yuv420p[vout]"
        )
    else:
        v_chain += f";[vstat][vsub]overlay=0:{sub_y}:eof_action=pass,format=yuv420p[vout]"

    cmd += [
        "-filter_complex", v_chain + ";" + audio_fc,
        "-map", "[vout]", "-map", "[aout]",
        "-t", f"{total_dur:.2f}",
        "-c:v", "libx264", "-preset", "fast", "-crf", "17",
        "-profile:v", "high", "-level", "4.2", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
        "-movflags", "+faststart",
        out_mp4,
    ]
    print(f">>> RENDER {cid} ({st}, HD CRF 17, bg={bg_mode}, game_cam={'yes' if has_game_cam else 'no'}, sfx={len(sfx_inputs)}, hook={hook_mode} {hook_dur:.2f}s, popups={len(popups_prepared)}, wm={'yes' if wm_full else 'none'} -> {total_dur:.2f}s)")
    subprocess.run(cmd, check=True)
    print(f"    OK: {out_mp4} ({os.path.getsize(out_mp4)//1024} KB)")


def main():
    ap = argparse.ArgumentParser(description="Render HD 1080x1920 vertical clips from JSON config.")
    ap.add_argument("--config", required=True, help="Path to batch JSON config.")
    args = ap.parse_args()
    data = json.load(open(args.config, encoding="utf-8"))
    defaults = data["defaults"]
    for clip_cfg in data["clips"]:
        render_single(clip_cfg, defaults)


if __name__ == "__main__":
    main()
