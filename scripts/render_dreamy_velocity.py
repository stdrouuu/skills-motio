#!/usr/bin/env python3
"""
Motio Edit Style 01 — Soft Dreamy Velocity Renderer (1080x1920 @ 60fps, H.264 CRF 17).

Features:
- Temporally-smoothed bidirectional OpenCV DIS Optical Flow + 3-tap RSMB shutter motion blur
- C2 velvet raised-cosine velocity curve (gentle 1.18x entry -> 0.30x liquid slow-mo -> 1.02x exit)
- Expressive alternating Zoom-In / Zoom-Out camera S-curve + smooth directional pan/tilt + radial zoom blur
- Radial water-ripple warp + continuous fractional HDR hexagonal camera lens blur (linear light space)
- Dark exposure dip -> filmic highlight-knee bright flash on beat cuts
- Optional tilted Polaroid scrapbook beat accents (warm archival paper + torn translucent washi tape)
- Optional mid-beat monochrome B&W + 1.10x snap zoom pop
- Soft Dreamy Pro-Mist / Orton color grading (lifted blacks, cool pastel shadows, warm pearl skin)
- Optional universal watermark PNG overlay (null/omitted for clean video; 1080x1920 PNG for campaigns)
"""

import argparse
import json
import math
import os
import subprocess
import time

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H = 1080, 1920
FPS = 60

_GRID_X, _GRID_Y = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
_CX, _CY = W * 0.5, H * 0.5
_DX_C = _GRID_X - _CX
_DY_C = _GRID_Y - _CY
_RAD = np.sqrt(_DX_C * _DX_C + _DY_C * _DY_C).astype(np.float32)
_UX = (_DX_C / (_RAD + 1.0)).astype(np.float32)
_UY = (_DY_C / (_RAD + 1.0)).astype(np.float32)
_RIPPLE_ENVELOPE = (np.exp(-_RAD / 950.0) * np.clip(_RAD / 160.0, 0.0, 1.0)).astype(np.float32)

_DIS = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
_SRGB_TO_LIN = ((np.arange(256, dtype=np.float32) / 255.0) ** 2.4).astype(np.float32)
_BOKEH_KERNELS = {}


def get_hex_bokeh_kernel(radius):
    r = max(1, int(round(radius)))
    if r in _BOKEH_KERNELS:
        return _BOKEH_KERNELS[r]
    yy, xx = np.mgrid[-r : r + 1, -r : r + 1].astype(np.float32)
    ax, ay = np.abs(xx), np.abs(yy)
    hex_d = np.maximum(ay, ax * 0.8660254 + ay * 0.5)
    disk = np.clip((r + 0.5 - hex_d) * 1.4, 0.0, 1.0)
    rim = np.clip(1.0 - np.abs(hex_d - (r * 0.82)) / max(1.0, r * 0.28), 0.0, 1.0)
    kernel = disk * (0.85 + 0.25 * rim)
    s = float(kernel.sum())
    if s > 0:
        kernel /= s
    _BOKEH_KERNELS[r] = kernel.astype(np.float32)
    return _BOKEH_KERNELS[r]


def camera_lens_blur_u8(frame_u8, radius):
    if radius < 0.6:
        return frame_u8
    down = 3
    sw, sh = W // down, H // down
    rf = max(0.0, radius / float(down))
    if rf < 0.22:
        return frame_u8
    small = cv2.resize(frame_u8, (sw, sh), interpolation=cv2.INTER_AREA)
    lin = _SRGB_TO_LIN[small]
    r0 = int(math.floor(rf))
    r1 = r0 + 1
    frac = rf - r0
    b0 = lin if r0 == 0 else cv2.filter2D(lin, -1, get_hex_bokeh_kernel(r0), borderType=cv2.BORDER_REPLICATE)
    if frac > 0.02:
        b1 = cv2.filter2D(lin, -1, get_hex_bokeh_kernel(r1), borderType=cv2.BORDER_REPLICATE)
        blurred_lin = b0 * (1.0 - frac) + b1 * frac
    else:
        blurred_lin = b0
    if rf >= 1.4:
        blurred_lin = cv2.GaussianBlur(blurred_lin, (3, 3), 0.55)
    out_srgb = np.clip(blurred_lin, 0.0, 1.0) ** (1.0 / 2.4)
    out_u8 = np.clip(out_srgb * 255.0 + 0.5, 0, 255).astype(np.uint8)
    return cv2.resize(out_u8, (W, H), interpolation=cv2.INTER_LINEAR)


def apply_ripple_u8(frame_u8, amp_px, phase):
    if amp_px < 0.8:
        return frame_u8
    wave = (amp_px * np.sin(_RAD * 0.020 - phase) * _RIPPLE_ENVELOPE).astype(np.float32)
    map_x = (_GRID_X + _UX * wave).astype(np.float32)
    map_y = (_GRID_Y + _UY * wave).astype(np.float32)
    return cv2.remap(frame_u8, map_x, map_y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)


def apply_scrapbook_frame_u8(frame_u8, bg_u8, progress, tilt_deg=4.5, tape_flip=False):
    bg_small = cv2.resize(bg_u8, (W // 8, H // 8), interpolation=cv2.INTER_AREA)
    bg_blur = cv2.GaussianBlur(bg_small, (0, 0), sigmaX=4.2, sigmaY=4.2)
    bg = cv2.resize(bg_blur, (W, H), interpolation=cv2.INTER_LINEAR)
    bg = cv2.convertScaleAbs(bg, alpha=0.76, beta=12)

    ease = 1.0 - (1.0 - min(1.0, progress * 2.2)) ** 3.0
    card_sc = 0.86 + 0.06 * ease
    ang = tilt_deg * (0.75 + 0.25 * math.sin(progress * math.pi))

    pw, ph = 770, 1020
    pad_x, pad_top, pad_bot = 38, 42, 138
    cw, ch = pw + pad_x * 2, ph + pad_top + pad_bot

    src_crop = frame_u8[110:1550, 30:1050, :]
    photo = cv2.resize(src_crop, (pw, ph), interpolation=cv2.INTER_AREA)

    card = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    draw = ImageDraw.Draw(card)
    draw.rounded_rectangle([0, 0, cw - 1, ch - 1], radius=10, fill=(250, 247, 243, 255), outline=(232, 226, 220, 255), width=2)
    card.paste(Image.fromarray(photo), (pad_x, pad_top))

    tape_w, tape_h = 210, 56
    tape = Image.new("RGBA", (tape_w, tape_h), (242, 232, 225, 175))
    td = ImageDraw.Draw(tape)
    for y in range(0, tape_h, 6):
        td.polygon([(0, y), (7, y + 3), (0, y + 6)], fill=(0, 0, 0, 0))
        td.polygon([(tape_w, y), (tape_w - 7, y + 3), (tape_w, y + 6)], fill=(0, 0, 0, 0))
    tape_rot = tape.rotate(-14 if not tape_flip else 14, expand=True, resample=Image.BICUBIC)

    canvas = Image.fromarray(bg).convert("RGBA")
    sc_w, sc_h = int(cw * card_sc), int(ch * card_sc)
    card_s = card.resize((sc_w, sc_h), Image.BILINEAR)
    sh_box = Image.new("RGBA", (sc_w + 60, sc_h + 60), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh_box)
    sd.rounded_rectangle([30, 30, sc_w + 30, sc_h + 30], radius=12, fill=(10, 8, 16, 125))
    sh_box = sh_box.filter(ImageFilter.GaussianBlur(radius=18))
    sh_rot = sh_box.rotate(ang, expand=True, resample=Image.BICUBIC)
    card_rot = card_s.rotate(ang, expand=True, resample=Image.BICUBIC)

    cx_pos = (W - card_rot.width) // 2
    cy_pos = 760 - card_rot.height // 2
    sx_pos = (W - sh_rot.width) // 2 + 10
    sy_pos = 760 - sh_rot.height // 2 + 16

    canvas.alpha_composite(sh_rot, (sx_pos, sy_pos))
    canvas.alpha_composite(card_rot, (cx_pos, cy_pos))

    tx = (W - tape_rot.width) // 2 + (-150 if not tape_flip else 150)
    ty = cy_pos + 10
    canvas.alpha_composite(tape_rot, (max(0, tx), max(0, ty)))
    return np.asarray(canvas.convert("RGB"), dtype=np.uint8)


def load_watermark(wm_path):
    if not wm_path:
        return None
    im = Image.open(wm_path).convert("RGBA")
    if im.size != (W, H):
        # Support either full-canvas 1080x1920 campaign PNG or standalone logo PNG placed cleanly in bottom Safe Zone
        if im.width >= 900 and im.height >= 1600:
            im = im.resize((W, H), Image.LANCZOS)
        else:
            canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            max_w = 320
            scale = min(1.0, max_w / float(im.width))
            nw, nh = int(im.width * scale), int(im.height * scale)
            im_s = im.resize((nw, nh), Image.LANCZOS)
            canvas.alpha_composite(im_s, ((W - nw) // 2, 1520 - nh // 2))
            im = canvas
    arr = np.asarray(im, dtype=np.float32) / 255.0
    alpha = arr[:, :, 3]
    rows = np.where(alpha.max(axis=1) > 0.004)[0]
    if len(rows) == 0:
        return None
    y0, y1 = int(rows[0]), int(rows[-1]) + 1
    return y0, y1, (arr[y0:y1, :, :3] * 255.0).astype(np.float32), alpha[y0:y1, :, None]


def make_vignette_u8(strength=0.13):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    nx = (xx - W * 0.5) / (W * 0.5)
    ny = (yy - H * 0.5) / (H * 0.5)
    r2 = np.clip((nx * nx + ny * ny) * 0.5, 0.0, 1.0)
    mask = np.clip((1.0 - strength * (r2 ** 1.35)) * 255.0, 0, 255).astype(np.uint8)
    return cv2.merge([mask, mask, mask])


def build_dreamy_lut(cfg, exp_delta=0.0):
    x = np.linspace(0.0, 1.0, 256, dtype=np.float32)
    contrast = cfg.get("contrast", 0.965)
    black_lift = cfg.get("black_lift", 0.030)
    t_sh = cfg.get("tint_shadow", (-0.010, 0.008, 0.026))
    t_hi = cfg.get("tint_highlight", (0.016, 0.005, 0.010))

    mid = np.clip((x - 0.5) * contrast + 0.5 + cfg.get("exposure", 0.025), 0.0, 1.0)
    if exp_delta < 0:
        gain = max(0.45, 1.0 + exp_delta * 1.15)
        base = np.clip(mid * gain, 0.0, 1.0)
    else:
        k = 1.0 + exp_delta * 1.85
        base = 1.0 - (1.0 - mid) ** k

    base = base * (1.0 - black_lift) + black_lift
    sh_w = np.clip(1.0 - base * 1.35, 0.0, 1.0)
    hi_w = np.clip((base - 0.45) * 1.6, 0.0, 1.0)

    lut = np.zeros((256, 1, 3), dtype=np.uint8)
    for c in range(3):
        ch = np.clip(base + sh_w * t_sh[c] + hi_w * t_hi[c], 0.0, 1.0)
        lut[:, 0, c] = np.round(ch * 255.0).astype(np.uint8)
    return lut


def screen_blend_u8(base_u8, overlay_u8, strength):
    if strength < 0.005:
        return base_u8
    ov = cv2.convertScaleAbs(overlay_u8, alpha=strength, beta=0)
    inv_a = cv2.bitwise_not(base_u8)
    inv_b = cv2.bitwise_not(ov)
    prod = cv2.multiply(inv_a, inv_b, scale=1.0 / 255.0)
    return cv2.bitwise_not(prod)


def apply_dreamy_grading_u8(frame_u8, cfg, base_lut, vig_u8, intro_desat=0.0, bw_amt=0.0, exp_delta=0.0):
    lut = build_dreamy_lut(cfg, exp_delta=exp_delta) if abs(exp_delta) > 0.008 else base_lut
    f = cv2.LUT(frame_u8, lut)

    base_sat = cfg.get("saturation", 1.05)
    flash_desat = max(0.0, exp_delta) * 0.34
    sat = base_sat * (1.0 - 0.46 * intro_desat) * (1.0 - bw_amt) * (1.0 - flash_desat)
    if abs(sat - 1.0) > 0.015:
        gray = cv2.cvtColor(f, cv2.COLOR_RGB2GRAY)
        gray3 = cv2.cvtColor(gray, cv2.COLOR_GRAY2RGB)
        f = gray3 if sat <= 0.01 else cv2.addWeighted(f, sat, gray3, 1.0 - sat, 0.0)

    glow_str = cfg.get("glow_strength", 0.23) + max(0.0, exp_delta) * 0.24 + bw_amt * 0.06
    soft_bloom = cfg.get("soft_bloom", 0.085)
    small = cv2.resize(f, (W // 8, H // 8), interpolation=cv2.INTER_AREA)
    hi_mask = cv2.convertScaleAbs(cv2.subtract(small, 132), alpha=1.85, beta=0)
    glow_s = cv2.GaussianBlur(hi_mask, (0, 0), sigmaX=3.2, sigmaY=3.2)
    orton_s = cv2.GaussianBlur(small, (0, 0), sigmaX=2.2, sigmaY=2.2)
    glow = cv2.resize(glow_s, (W, H), interpolation=cv2.INTER_LINEAR)
    orton = cv2.resize(orton_s, (W, H), interpolation=cv2.INTER_LINEAR)

    f = cv2.addWeighted(f, 1.0 - soft_bloom, orton, soft_bloom, 0.0)
    f = screen_blend_u8(f, glow, glow_str)
    f = cv2.multiply(f, vig_u8, scale=1.0 / 255.0)
    return f


def build_velvet_velocity_lut(mode="velvet_beat", n_steps=1001):
    us = np.linspace(0.0, 1.0, n_steps, dtype=np.float64)
    v = np.zeros_like(us)
    if mode == "intro_slow":
        for i, u in enumerate(us):
            v[i] = 0.44 + 0.36 * (0.5 - 0.5 * math.cos(math.pi * max(0.0, (u - 0.72) / 0.28)))
    elif mode == "quick_bounce":
        v_min, v_in, v_out = 0.44, 1.10, 1.02
        for i, u in enumerate(us):
            if u < 0.50:
                v[i] = v_min + (v_in - v_min) * (0.5 + 0.5 * math.cos(math.pi * (u / 0.50)))
            else:
                v[i] = v_min + (v_out - v_min) * (0.5 - 0.5 * math.cos(math.pi * ((u - 0.50) / 0.50)))
    else:
        v_min, v_in, v_out = 0.30, 1.18, 1.02
        for i, u in enumerate(us):
            if u < 0.50:
                v[i] = v_min + (v_in - v_min) * (0.5 + 0.5 * math.cos(math.pi * (u / 0.50)))
            else:
                v[i] = v_min + (v_out - v_min) * (0.5 - 0.5 * math.cos(math.pi * ((u - 0.50) / 0.50)))
    cum = np.cumsum(v)
    cum = (cum - cum[0]) / max(1e-9, (cum[-1] - cum[0]))
    avg_v = float(np.mean(v))
    return cum.astype(np.float32), (v / avg_v).astype(np.float32)


_VEL_LUTS = {m: build_velvet_velocity_lut(m) for m in ("velvet_beat", "quick_bounce", "intro_slow")}


def sample_velocity_curve(u, mode="velvet_beat"):
    p_lut, sp_lut = _VEL_LUTS.get(mode, _VEL_LUTS["velvet_beat"])
    u = max(0.0, min(1.0, u))
    fidx = u * (len(p_lut) - 1)
    i0 = int(math.floor(fidx))
    i1 = min(len(p_lut) - 1, i0 + 1)
    fr = fidx - i0
    return float(p_lut[i0] * (1.0 - fr) + p_lut[i1] * fr), float(sp_lut[i0] * (1.0 - fr) + sp_lut[i1] * fr)


def expressive_camera_curve(u):
    u = max(0.0, min(1.0, u))
    return 0.34 * (1.0 - (1.0 - u) ** 2.8) + 0.34 * u + 0.32 * (u ** 2.8)


def probe_video(path):
    out = subprocess.check_output([
        "ffprobe", "-v", "error", "-select_streams", "v:0",
        "-show_entries", "stream=width,height,r_frame_rate,duration",
        "-of", "csv=p=0", path
    ], text=True).strip().split(",")
    w, h = int(out[0]), int(out[1])
    num, den = map(float, out[2].split("/"))
    return w, h, num / den, float(out[3])


class VelvetOpticalFlowClip:
    """HD 1080x1920 clip with temporally-smoothed bidirectional DIS optical flow."""

    def __init__(self, frames_u8):
        self.frames = frames_u8
        self.n = frames_u8.shape[0]
        self.last_i0 = -1
        self.last_flow = None
        self.prev_pair_flow = None
        self.fw, self.fh = 450, 800
        self.sx = W / float(self.fw)
        self.sy = H / float(self.fh)

    def _get_pair_flow(self, i0):
        if i0 == self.last_i0:
            return self.last_flow
        prev_i0 = self.last_i0
        self.last_i0 = i0
        f0 = self.frames[i0]
        f1 = self.frames[i0 + 1]
        diff = float(np.mean(np.abs(f0[::12, ::12].astype(np.int16) - f1[::12, ::12].astype(np.int16))))
        if diff > 28.0:
            self.last_flow = None
            self.prev_pair_flow = None
            return None
        g0 = cv2.cvtColor(cv2.resize(f0, (self.fw, self.fh), interpolation=cv2.INTER_AREA), cv2.COLOR_RGB2GRAY)
        g1 = cv2.cvtColor(cv2.resize(f1, (self.fw, self.fh), interpolation=cv2.INTER_AREA), cv2.COLOR_RGB2GRAY)
        fl_fwd = cv2.GaussianBlur(_DIS.calc(g0, g1, None), (7, 7), 1.5)
        fl_bwd = cv2.GaussianBlur(_DIS.calc(g1, g0, None), (7, 7), 1.5)
        if self.prev_pair_flow is not None and i0 == prev_i0 + 1:
            pf, pb = self.prev_pair_flow
            fl_fwd = fl_fwd * 0.80 + pf * 0.20
            fl_bwd = fl_bwd * 0.80 + pb * 0.20
        self.prev_pair_flow = (fl_fwd.copy(), fl_bwd.copy())
        fl_fwd_full = cv2.resize(fl_fwd, (W, H), interpolation=cv2.INTER_LINEAR)
        fl_fwd_full[:, :, 0] *= self.sx
        fl_fwd_full[:, :, 1] *= self.sy
        fl_bwd_full = cv2.resize(fl_bwd, (W, H), interpolation=cv2.INTER_LINEAR)
        fl_bwd_full[:, :, 0] *= self.sx
        fl_bwd_full[:, :, 1] *= self.sy
        self.last_flow = (fl_fwd_full, fl_bwd_full)
        return self.last_flow

    def sample_u8(self, p):
        idx = max(0.0, min(float(self.n - 1), p * (self.n - 1)))
        i0 = int(math.floor(idx))
        i1 = min(self.n - 1, i0 + 1)
        frac = idx - i0
        if i0 == i1 or frac < 0.02:
            return self.frames[i0]
        if frac > 0.98:
            return self.frames[i1]
        flows = self._get_pair_flow(i0)
        if flows is None:
            return self.frames[i0] if frac < 0.5 else self.frames[i1]
        fl_fwd, fl_bwd = flows
        map0_x = _GRID_X - fl_fwd[:, :, 0] * frac
        map0_y = _GRID_Y - fl_fwd[:, :, 1] * frac
        w0 = cv2.remap(self.frames[i0], map0_x, map0_y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        map1_x = _GRID_X - fl_bwd[:, :, 0] * (1.0 - frac)
        map1_y = _GRID_Y - fl_bwd[:, :, 1] * (1.0 - frac)
        w1 = cv2.remap(self.frames[i1], map1_x, map1_y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        return cv2.addWeighted(w0, 1.0 - frac, w1, frac, 0.0)


def extract_clip_frames(src_path, src_start, src_span, framing="full", x_bias=0.0, y_bias=0.16, zoom=1.40):
    sw, sh, sfps, sdur = probe_video(src_path)
    src_start = max(0.0, min(src_start, max(0.0, sdur - src_span - 0.1)))
    pad_dur = min(src_span + 0.08, sdur - src_start)

    if framing == "framed_dream":
        cw, ch = 1040, 586
        y_off = 440
        fc = (
            f"[0:v]split=2[bg][fg];"
            f"[bg]scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,"
            f"crop={W}:{H},gblur=sigma=28,eq=brightness=-0.12:saturation=0.88[bgb];"
            f"[fg]scale={cw}:{ch}:force_original_aspect_ratio=decrease:flags=lanczos,"
            f"unsharp=3:3:0.30:3:3:0.0[fgc];"
            f"[bgb][fgc]overlay=(W-w)/2:{y_off}"
        )
        vf_args = ["-filter_complex", fc]
    else:
        eff_zoom = max(1.0, float(zoom))
        if sw / sh > W / H:
            ch = int(sh / eff_zoom)
            cw = min(sw, int(ch * W / H))
            cx_center = (sw - cw) * 0.5 + x_bias * (sw - cw) * 0.5
            cx = int(max(0, min(sw - cw, cx_center)))
            cy = int(max(0, min(sh - ch, (sh - ch) * y_bias)))
        else:
            cw = int(sw / eff_zoom)
            ch = int(cw * H / W)
            if ch > sh:
                ch = sh
                cw = int(ch * W / H)
            cx_center = (sw - cw) * 0.5 + x_bias * (sw - cw) * 0.5
            cx = int(max(0, min(sw - cw, cx_center)))
            cy = int(max(0, min(sh - ch, (sh - ch) * y_bias)))
        vf = f"crop={cw}:{ch}:{cx}:{cy},scale={W}:{H}:flags=lanczos,unsharp=3:3:0.26:3:3:0.0"
        vf_args = ["-vf", vf]

    cmd = [
        "ffmpeg", "-v", "error",
        "-ss", f"{src_start:.3f}", "-t", f"{pad_dur:.3f}",
        "-i", src_path,
        *vf_args,
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-"
    ]
    raw = subprocess.check_output(cmd)
    n_frames = len(raw) // (W * H * 3)
    if n_frames < 2:
        raise RuntimeError(f"Empty clip from {src_path} @ {src_start}")
    arr = np.frombuffer(raw[: n_frames * W * H * 3], dtype=np.uint8).reshape((n_frames, H, W, 3)).copy()
    return VelvetOpticalFlowClip(arr)


def transform_camera_u8(frame_u8, scale=1.0, dx=0.0, dy=0.0, rot_deg=0.0, zoom_blur=0.0):
    def _warp(sc, ddx=dx, ddy=dy):
        if abs(sc - 1.0) < 0.0012 and abs(ddx) < 0.3 and abs(ddy) < 0.3 and abs(rot_deg) < 0.02:
            return frame_u8
        M = cv2.getRotationMatrix2D((_CX, _CY), rot_deg, sc)
        M[0, 2] += ddx
        M[1, 2] += ddy
        return cv2.warpAffine(frame_u8, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)

    base = _warp(scale)
    if zoom_blur > 0.0035:
        a = _warp(scale * (1.0 - zoom_blur))
        b = _warp(scale * (1.0 + zoom_blur))
        ab = cv2.addWeighted(a, 0.5, b, 0.5, 0.0)
        return cv2.addWeighted(base, 0.54, ab, 0.46, 0.0)
    return base


def render_edit(edit_cfg, out_dir, default_wm_data, vig_u8):
    t_start = time.time()
    name = edit_cfg["name"]
    out_mp4 = os.path.join(out_dir, f"{name}.mp4")
    audio_path = edit_cfg["audio"]
    audio_start = float(edit_cfg.get("audio_start", 0.0))
    total_dur = float(edit_cfg["duration"])
    intro_end = float(edit_cfg.get("intro_end", 2.50))
    end_fade_start = float(edit_cfg.get("end_fade_start", total_dur - 0.52))
    grading = edit_cfg.get("grading", {})
    base_lut = build_dreamy_lut(grading, exp_delta=0.0)
    segments = edit_cfg["segments"]

    wm_data = load_watermark(edit_cfg["watermark_png"]) if "watermark_png" in edit_cfg else default_wm_data

    print(f"\n>>> RENDERING [01_soft_dreamy_velocity] {name} ({total_dur:.2f}s @ {FPS}fps, {len(segments)} cuts) <<<", flush=True)

    tmp_aud = os.path.join(out_dir, f"_tmp_{name}_aud.wav")
    subprocess.run([
        "ffmpeg", "-y", "-v", "error",
        "-ss", f"{audio_start:.3f}", "-t", f"{total_dur:.3f}",
        "-i", audio_path,
        "-af", "loudnorm=I=-14.5:TP=-1.8:LRA=9,alimiter=limit=-1.2dB:attack=5:release=50,afade=t=in:st=0:d=0.08",
        "-ac", "2", "-ar", "44100", tmp_aud
    ], check=True)

    enc_cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
        "-i", "pipe:0",
        "-i", tmp_aud,
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "libx264", "-profile:v", "high", "-level", "4.2",
        "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k",
        "-movflags", "+faststart", "-shortest",
        out_mp4
    ]
    proc = subprocess.Popen(enc_cmd, stdin=subprocess.PIPE)

    n_total_frames = int(round(total_dur * FPS))
    seg_idx = 0
    cur_clip = extract_clip_frames(
        segments[0]["src"], float(segments[0]["src_start"]), float(segments[0]["src_span"]),
        framing=segments[0].get("framing", "full"),
        x_bias=float(segments[0].get("x_bias", 0.0)),
        y_bias=float(segments[0].get("y_bias", 0.16)),
        zoom=float(segments[0].get("zoom", 1.40))
    )
    prev_scale = 1.0

    for fi in range(n_total_frames):
        t = fi / float(FPS)
        cut_happened = False
        while seg_idx < len(segments) - 1 and t >= float(segments[seg_idx]["out_end"]):
            seg_idx += 1
            cut_happened = True
            sn = segments[seg_idx]
            cur_clip = extract_clip_frames(
                sn["src"], float(sn["src_start"]), float(sn["src_span"]),
                framing=sn.get("framing", "full"),
                x_bias=float(sn.get("x_bias", 0.0)),
                y_bias=float(sn.get("y_bias", 0.16)),
                zoom=float(sn.get("zoom", 1.40))
            )

        seg = segments[seg_idx]
        s0, s1 = float(seg["out_start"]), float(seg["out_end"])
        s_dur = max(0.05, s1 - s0)
        t_in = max(0.0, t - s0)
        t_left = max(0.0, s1 - t)
        u = min(1.0, t_in / s_dur)

        vel_mode = seg.get("velocity", "velvet_beat")
        p, rel_sp = sample_velocity_curve(u, vel_mode)
        frame = cur_clip.sample_u8(p)
        dp = (0.32 / (s_dur * FPS)) * rel_sp
        if dp > 0.0025:
            f_m = cur_clip.sample_u8(max(0.0, p - dp))
            f_p = cur_clip.sample_u8(min(1.0, p + dp))
            sh_w = min(0.36, 0.14 + max(0.0, rel_sp - 0.7) * 0.22)
            sh_avg = cv2.addWeighted(f_m, 0.5, f_p, 0.5, 0.0)
            frame = cv2.addWeighted(frame, 1.0 - sh_w, sh_avg, sh_w, 0.0)

        cam_dir = seg.get("cam", "hold")
        g = expressive_camera_curve(u)
        pan_dir = 1.0 if (seg_idx % 2 == 0) else -1.0
        if cam_dir == "in":
            sc_a = float(seg.get("sc_start", 0.94))
            sc_b = float(seg.get("sc_end", 1.24))
            scale = sc_a + (sc_b - sc_a) * g
            dx = pan_dir * (26.0 * (g - 0.5))
            dy = -16.0 * (g - 0.5)
            rot = pan_dir * (1.45 * (g - 0.5))
        elif cam_dir == "out":
            sc_a = float(seg.get("sc_start", 1.25))
            sc_b = float(seg.get("sc_end", 0.94))
            scale = sc_a + (sc_b - sc_a) * g
            dx = -pan_dir * (26.0 * (g - 0.5))
            dy = 16.0 * (g - 0.5)
            rot = -pan_dir * (1.45 * (g - 0.5))
        else:
            scale = 1.00 + 0.09 * (u ** 1.35) + (0.09 * ((1.0 - min(1.0, t_left / 0.22)) ** 2.1) if t_left < 0.22 else 0.0)
            dx = 8.0 * math.sin(t * 1.4)
            dy = 5.0 * math.cos(t * 1.1)
            rot = 0.45 * math.sin(t * 1.2)

        dx += 5.0 * math.sin(t * 2.2 + seg_idx)
        dy += 4.0 * math.cos(t * 1.9 + seg_idx * 0.7)

        ds = 0.0 if cut_happened else abs(scale - prev_scale)
        prev_scale = scale
        zoom_blur = min(0.028, ds * 1.35) if ds > 0.0035 else 0.0

        exp_delta = 0.0
        blur_r = 0.0
        ripple_amp = 0.0
        ripple_phase = t * 18.0
        is_drop_zone = t >= intro_end - 0.02
        is_scrapbook = bool(seg.get("scrapbook", False))

        if seg_idx > 0 and is_drop_zone:
            in_dur = min(0.24, s_dur * 0.50)
            in_peak_blur = float(seg.get("blur_in", 22.0))
            in_peak_rip = float(seg.get("ripple_in", 24.0))
            if t_in < in_dur:
                k_b = (0.5 + 0.5 * math.cos(math.pi * (t_in / in_dur))) ** 1.25
                blur_r = max(blur_r, in_peak_blur * k_b)
                ripple_amp = max(ripple_amp, in_peak_rip * (k_b ** 1.15))
            exp_delta += float(seg.get("flash_in", 0.34)) * math.exp(-t_in * 10.0)

        if seg_idx < len(segments) - 1 and float(segments[seg_idx + 1]["out_start"]) < end_fade_start + 0.05:
            out_dur = min(0.20, s_dur * 0.44)
            out_peak_blur = float(seg.get("blur_out", 24.0))
            out_peak_rip = float(seg.get("ripple_out", 20.0))
            if t_left < out_dur:
                k_o = (0.5 + 0.5 * math.cos(math.pi * (t_left / out_dur))) ** 1.35
                blur_r = max(blur_r, out_peak_blur * k_o)
                ripple_amp = max(ripple_amp, out_peak_rip * (k_o ** 1.15))
                exp_delta -= float(seg.get("dip_out", 0.32)) * k_o

        bw_amt = 0.0
        bw_pop = seg.get("bw_pop")
        if bw_pop and bw_pop[0] <= t_in <= bw_pop[1]:
            bw_amt = 1.0
            scale *= 1.10
            exp_delta += 0.07 * math.exp(-(t_in - bw_pop[0]) * 14.0)

        if is_scrapbook:
            tilt = float(seg.get("scrapbook_tilt", 4.8))
            tflip = bool(seg.get("scrapbook_flip", False))
            frame = apply_scrapbook_frame_u8(frame, frame, u, tilt_deg=tilt, tape_flip=tflip)
            frame = transform_camera_u8(frame, scale=1.0 + 0.06 * g, dx=dx * 0.4, dy=dy * 0.4, rot_deg=0.0, zoom_blur=zoom_blur * 0.5)
        else:
            frame = transform_camera_u8(frame, scale=scale, dx=dx, dy=dy, rot_deg=rot, zoom_blur=zoom_blur)

        if ripple_amp > 0.8:
            frame = apply_ripple_u8(frame, ripple_amp, ripple_phase)
        if blur_r > 0.6:
            frame = camera_lens_blur_u8(frame, blur_r)

        intro_desat = 0.0
        if intro_end > 0.2 and t < intro_end:
            intro_desat = min(1.0, max(0.0, (intro_end - t) / 0.35)) if t > intro_end - 0.35 else 1.0
        frame = apply_dreamy_grading_u8(frame, grading, base_lut, vig_u8, intro_desat=intro_desat, bw_amt=bw_amt, exp_delta=exp_delta)

        if t < 0.28:
            frame = cv2.convertScaleAbs(frame, alpha=t / 0.28, beta=0)
        if t >= end_fade_start:
            rem = max(0.0, 1.0 - (t - end_fade_start) / 0.32)
            frame = cv2.convertScaleAbs(frame, alpha=rem * rem, beta=0)

        if wm_data is not None:
            wm_y0, wm_y1, wm_rgb, wm_alpha = wm_data
            roi = frame[wm_y0:wm_y1, :, :].astype(np.float32)
            frame[wm_y0:wm_y1, :, :] = np.clip(roi * (1.0 - wm_alpha) + wm_rgb * wm_alpha, 0, 255).astype(np.uint8)

        proc.stdin.write(frame.tobytes())
        if (fi + 1) % 180 == 0:
            print(f"  [{name}] {fi+1}/{n_total_frames} frames ({100*(fi+1)//n_total_frames}%) - {time.time()-t_start:.1f}s", flush=True)

    proc.stdin.close()
    rc = proc.wait()
    if os.path.exists(tmp_aud):
        os.remove(tmp_aud)
    if rc != 0:
        raise RuntimeError(f"FFmpeg encode failed for {name} (rc={rc})")
    sz = os.path.getsize(out_mp4) / (1024 * 1024)
    print(f"DONE {out_mp4} ({sz:.2f} MB) in {time.time()-t_start:.1f}s", flush=True)
    return out_mp4


def main():
    parser = argparse.ArgumentParser(description="Motio Edit Style 01 — Soft Dreamy Velocity Renderer (1080x1920 60fps)")
    parser.add_argument("--config", required=True, help="Path to edit JSON config")
    parser.add_argument("--only", nargs="*", help="Optional subset of edit names to render")
    args = parser.parse_args()

    with open(args.config, "r", encoding="utf-8") as f:
        cfg = json.load(f)

    out_dir = cfg["out_dir"]
    os.makedirs(out_dir, exist_ok=True)
    default_wm = load_watermark(cfg.get("watermark_png"))
    vig_u8 = make_vignette_u8(float(cfg.get("vignette_strength", 0.13)))
    only = set(args.only) if args.only else None

    for ed in cfg["edits"]:
        if only and ed["name"] not in only:
            continue
        render_edit(ed, out_dir, default_wm, vig_u8)


if __name__ == "__main__":
    main()
