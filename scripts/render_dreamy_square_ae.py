#!/usr/bin/env python3
"""
Motio Edit Style 02 — Dreamy Square AE Speed-Graph Velocity (1080x1080 inside 1080x1920 @ 60fps, H.264 CRF 17).

Features:
- Square 1080x1080 active viewport centered on pure black 9:16 (1080x1920, y=310..1390), leaving a clean
  black breathing gap above the optional bottom Safe Zone watermark (y=1425..1570).
- TRUE After Effects Speed Graph (C-infinity smooth 85%-influence ease-in/out):
  * Velocity melts continuously from 3.20x fast burst -> 0.22x liquid DIS optical-flow slow-mo -> 2.55x fast exit.
  * Camera Zoom / Pan / Tilt / Whip / Spin & Motion Blur are coupled to the exact same Speed Graph.
- TRUE 7-Tap Motion-Vector RSMB (RE:Vision RSMB Pro simulation):
  * Smears moving pixels along live bidirectional DIS optical flow vectors proportional to speed-graph velocity.
- Creative Seamless AE Transitions (wide +-0.15s..0.26s envelopes, zero mirror-twin seams):
  * 2-Clip Seamless Whip-Pan (whip_right / whip_left / whip_up / whip_down) over 0.30s with up to 108px directional blur
  * Momentum-Matched zoom_in_through / zoom_out_through with 9-tap radial zoom blur + 5-frame optical cross-tail
  * Spin-Whip with 9-tap rotational+radial blur + radial chromatic prism
  * Luminous 0.28s ghost_morph double-exposure cross-morph
  * Continuous fractional HDR hexagonal camera lens blur (linear light) + radial water-ripple + tilted square Polaroid pops
- Extra-Dreamy Soft Pro-Mist / Orton color grading (lifted pastel shadows, pearl highlight halation)
- Optional universal watermark PNG overlay (null/omitted for clean edits; 1080x1920 PNG for campaigns)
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

OUT_W, OUT_H = 1080, 1920
SQ = 1080
SQ_Y0 = 310  # Square occupies y=310..1390 -> clean 35px black gap above bottom Safe Zone watermark
FPS = 60

_GX, _GY = np.meshgrid(np.arange(SQ, dtype=np.float32), np.arange(SQ, dtype=np.float32))
_C = SQ * 0.5
_DX_C = _GX - _C
_DY_C = _GY - _C
_RAD = np.sqrt(_DX_C * _DX_C + _DY_C * _DY_C).astype(np.float32)
_UX = (_DX_C / (_RAD + 1.0)).astype(np.float32)
_UY = (_DY_C / (_RAD + 1.0)).astype(np.float32)
_RIPPLE_ENV = (np.exp(-_RAD / 680.0) * np.clip(_RAD / 110.0, 0.0, 1.0)).astype(np.float32)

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


def camera_lens_blur_sq_u8(frame_u8, radius):
    """Continuous fractional HDR hexagonal camera lens blur (linear light space)."""
    if radius < 0.7:
        return frame_u8
    down = 4 if radius >= 14.0 else 3
    s_dim = SQ // down
    rf = max(0.0, radius / float(down))
    if rf < 0.22:
        return frame_u8
    small = cv2.resize(frame_u8, (s_dim, s_dim), interpolation=cv2.INTER_AREA)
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
    if rf >= 1.3:
        blurred_lin = cv2.GaussianBlur(blurred_lin, (3, 3), 0.65)
    out_srgb = np.clip(blurred_lin, 0.0, 1.0) ** (1.0 / 2.4)
    out_u8 = np.clip(out_srgb * 255.0 + 0.5, 0, 255).astype(np.uint8)
    return cv2.resize(out_u8, (SQ, SQ), interpolation=cv2.INTER_LINEAR)


def apply_ripple_sq_u8(frame_u8, amp_px, phase):
    if amp_px < 0.8:
        return frame_u8
    wave = (amp_px * np.sin(_RAD * 0.021 - phase) * _RIPPLE_ENV).astype(np.float32)
    map_x = (_GX + _UX * wave).astype(np.float32)
    map_y = (_GY + _UY * wave).astype(np.float32)
    return cv2.remap(frame_u8, map_x, map_y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)


def apply_scrapbook_sq_u8(frame_u8, progress, tilt_deg=4.5, tape_flip=False):
    bg_small = cv2.resize(frame_u8, (SQ // 8, SQ // 8), interpolation=cv2.INTER_AREA)
    bg_blur = cv2.GaussianBlur(bg_small, (0, 0), sigmaX=4.2, sigmaY=4.2)
    bg = cv2.resize(bg_blur, (SQ, SQ), interpolation=cv2.INTER_LINEAR)
    bg = cv2.convertScaleAbs(bg, alpha=0.72, beta=12)

    ease = 1.0 - (1.0 - min(1.0, progress * 2.2)) ** 3.0
    card_sc = 0.84 + 0.07 * ease
    ang = tilt_deg * (0.75 + 0.25 * math.sin(progress * math.pi))

    pw, ph = 660, 660
    pad_x, pad_top, pad_bot = 34, 36, 118
    cw, ch = pw + pad_x * 2, ph + pad_top + pad_bot

    photo = cv2.resize(frame_u8, (pw, ph), interpolation=cv2.INTER_AREA)
    card = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    draw = ImageDraw.Draw(card)
    draw.rounded_rectangle([0, 0, cw - 1, ch - 1], radius=10, fill=(250, 247, 243, 255), outline=(232, 226, 220, 255), width=2)
    card.paste(Image.fromarray(photo), (pad_x, pad_top))

    tape_w, tape_h = 185, 48
    tape = Image.new("RGBA", (tape_w, tape_h), (242, 232, 225, 180))
    td = ImageDraw.Draw(tape)
    for y in range(0, tape_h, 6):
        td.polygon([(0, y), (7, y + 3), (0, y + 6)], fill=(0, 0, 0, 0))
        td.polygon([(tape_w, y), (tape_w - 7, y + 3), (tape_w, y + 6)], fill=(0, 0, 0, 0))
    tape_rot = tape.rotate(-14 if not tape_flip else 14, expand=True, resample=Image.BICUBIC)

    canvas = Image.fromarray(bg).convert("RGBA")
    sc_w, sc_h = int(cw * card_sc), int(ch * card_sc)
    card_s = card.resize((sc_w, sc_h), Image.BILINEAR)
    sh_box = Image.new("RGBA", (sc_w + 54, sc_h + 54), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh_box)
    sd.rounded_rectangle([27, 27, sc_w + 27, sc_h + 27], radius=12, fill=(10, 8, 16, 130))
    sh_box = sh_box.filter(ImageFilter.GaussianBlur(radius=16))
    sh_rot = sh_box.rotate(ang, expand=True, resample=Image.BICUBIC)
    card_rot = card_s.rotate(ang, expand=True, resample=Image.BICUBIC)

    cx_pos = (SQ - card_rot.width) // 2
    cy_pos = (SQ - card_rot.height) // 2 + 8
    sx_pos = (SQ - sh_rot.width) // 2 + 10
    sy_pos = (SQ - sh_rot.height) // 2 + 20

    canvas.alpha_composite(sh_rot, (sx_pos, sy_pos))
    canvas.alpha_composite(card_rot, (cx_pos, cy_pos))

    tx = (SQ - tape_rot.width) // 2 + (-135 if not tape_flip else 135)
    ty = max(6, cy_pos - 6)
    canvas.alpha_composite(tape_rot, (max(0, tx), ty))
    return np.asarray(canvas.convert("RGB"), dtype=np.uint8)


def load_watermark(wm_path):
    if not wm_path:
        return None
    im = Image.open(wm_path).convert("RGBA")
    if im.size != (OUT_W, OUT_H):
        if im.width >= 900 and im.height >= 1600:
            im = im.resize((OUT_W, OUT_H), Image.LANCZOS)
        else:
            canvas = Image.new("RGBA", (OUT_W, OUT_H), (0, 0, 0, 0))
            scale = min(1.0, 300.0 / float(im.width))
            nw, nh = int(im.width * scale), int(im.height * scale)
            canvas.alpha_composite(im.resize((nw, nh), Image.LANCZOS), ((OUT_W - nw) // 2, 1510 - nh // 2))
            im = canvas
    arr = np.asarray(im, dtype=np.float32) / 255.0
    alpha = arr[:, :, 3]
    rows = np.where(alpha.max(axis=1) > 0.004)[0]
    if len(rows) == 0:
        return None
    y0, y1 = int(rows[0]), int(rows[-1]) + 1
    return y0, y1, (arr[y0:y1, :, :3] * 255.0).astype(np.float32), alpha[y0:y1, :, None]


def make_sq_vignette_u8(strength=0.13):
    yy, xx = np.mgrid[0:SQ, 0:SQ].astype(np.float32)
    nx = (xx - _C) / _C
    ny = (yy - _C) / _C
    r2 = np.clip((nx * nx + ny * ny) * 0.5, 0.0, 1.0)
    mask = np.clip((1.0 - strength * (r2 ** 1.35)) * 255.0, 0, 255).astype(np.uint8)
    return cv2.merge([mask, mask, mask])


def build_dreamy_lut(cfg, exp_delta=0.0):
    """Extra-Dreamy Soft Pro-Mist / Orton LUT."""
    x = np.linspace(0.0, 1.0, 256, dtype=np.float32)
    contrast = cfg.get("contrast", 0.945)
    black_lift = cfg.get("black_lift", 0.042)
    t_sh = cfg.get("tint_shadow", (-0.012, 0.010, 0.034))
    t_hi = cfg.get("tint_highlight", (0.020, 0.008, 0.014))

    mid = np.clip((x - 0.5) * contrast + 0.5 + cfg.get("exposure", 0.028), 0.0, 1.0)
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
    return cv2.bitwise_not(cv2.multiply(inv_a, inv_b, scale=1.0 / 255.0))


def apply_dreamy_grading_sq_u8(frame_u8, cfg, base_lut, vig_u8, intro_desat=0.0, bw_amt=0.0, exp_delta=0.0):
    lut = build_dreamy_lut(cfg, exp_delta=exp_delta) if abs(exp_delta) > 0.008 else base_lut
    f = cv2.LUT(frame_u8, lut)

    base_sat = cfg.get("saturation", 1.04)
    flash_desat = max(0.0, exp_delta) * 0.32
    sat = base_sat * (1.0 - 0.42 * intro_desat) * (1.0 - bw_amt) * (1.0 - flash_desat)
    if abs(sat - 1.0) > 0.015:
        gray = cv2.cvtColor(f, cv2.COLOR_RGB2GRAY)
        gray3 = cv2.cvtColor(gray, cv2.COLOR_GRAY2RGB)
        f = gray3 if sat <= 0.01 else cv2.addWeighted(f, sat, gray3, 1.0 - sat, 0.0)

    glow_str = cfg.get("glow_strength", 0.30) + max(0.0, exp_delta) * 0.24 + bw_amt * 0.06
    soft_bloom = cfg.get("soft_bloom", 0.135)
    small = cv2.resize(f, (SQ // 8, SQ // 8), interpolation=cv2.INTER_AREA)
    hi_mask = cv2.convertScaleAbs(cv2.subtract(small, 132), alpha=1.85, beta=0)
    glow_s = cv2.GaussianBlur(hi_mask, (0, 0), sigmaX=3.2, sigmaY=3.2)
    orton_s = cv2.GaussianBlur(small, (0, 0), sigmaX=2.2, sigmaY=2.2)
    glow = cv2.resize(glow_s, (SQ, SQ), interpolation=cv2.INTER_LINEAR)
    orton = cv2.resize(orton_s, (SQ, SQ), interpolation=cv2.INTER_LINEAR)

    f = cv2.addWeighted(f, 1.0 - soft_bloom, orton, soft_bloom, 0.0)
    f = screen_blend_u8(f, glow, glow_str)
    f = cv2.multiply(f, vig_u8, scale=1.0 / 255.0)
    return f


def apply_radial_prism_u8(frame_u8, strength):
    if strength < 0.0025:
        return frame_u8
    s_r = 1.0 + strength
    s_b = max(0.92, 1.0 - strength)
    mr = np.array([[s_r, 0.0, _C * (1.0 - s_r)], [0.0, s_r, _C * (1.0 - s_r)]], dtype=np.float32)
    mb = np.array([[s_b, 0.0, _C * (1.0 - s_b)], [0.0, s_b, _C * (1.0 - s_b)]], dtype=np.float32)
    r_ch = cv2.warpAffine(frame_u8[:, :, 0], mr, (SQ, SQ), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    b_ch = cv2.warpAffine(frame_u8[:, :, 2], mb, (SQ, SQ), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    if strength > 0.015:
        s_r2 = 1.0 + strength * 1.6
        s_b2 = max(0.90, 1.0 - strength * 1.6)
        mr2 = np.array([[s_r2, 0.0, _C * (1.0 - s_r2)], [0.0, s_r2, _C * (1.0 - s_r2)]], dtype=np.float32)
        mb2 = np.array([[s_b2, 0.0, _C * (1.0 - s_b2)], [0.0, s_b2, _C * (1.0 - s_b2)]], dtype=np.float32)
        r2 = cv2.warpAffine(frame_u8[:, :, 0], mr2, (SQ, SQ), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        b2 = cv2.warpAffine(frame_u8[:, :, 2], mb2, (SQ, SQ), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        r_ch = cv2.addWeighted(r_ch, 0.65, r2, 0.35, 0.0)
        b_ch = cv2.addWeighted(b_ch, 0.65, b2, 0.35, 0.0)
    out = frame_u8.copy()
    out[:, :, 0] = r_ch
    out[:, :, 2] = b_ch
    return out


def apply_directional_motion_blur(frame_u8, length_px, axis="x"):
    klen = int(round(length_px))
    if klen < 3:
        return frame_u8
    klen = min(115, klen)
    k1 = max(3, (int(klen * 0.68) | 1))
    k2 = max(3, (int(klen * 0.46) | 1))
    k3 = max(3, (int(klen * 0.28) | 1))
    if axis == "x":
        out = cv2.blur(frame_u8, (k1, 1), borderType=cv2.BORDER_REPLICATE)
        out = cv2.blur(out, (k2, 1), borderType=cv2.BORDER_REPLICATE)
        if klen >= 24:
            out = cv2.blur(out, (k3, 1), borderType=cv2.BORDER_REPLICATE)
    else:
        out = cv2.blur(frame_u8, (1, k1), borderType=cv2.BORDER_REPLICATE)
        out = cv2.blur(out, (1, k2), borderType=cv2.BORDER_REPLICATE)
        if klen >= 24:
            out = cv2.blur(out, (1, k3), borderType=cv2.BORDER_REPLICATE)
    return out


def apply_radial_and_spin_blur(frame_u8, rad_amount, rot_amount_deg=0.0):
    """9-tap liquid AE S_BlurMoCurves radial + rotational motion blur."""
    if rad_amount < 0.004 and abs(rot_amount_deg) < 0.35:
        return frame_u8
    taps = [
        (-1.00, 0.05), (-0.75, 0.08), (-0.50, 0.12), (-0.25, 0.16),
        (0.00, 0.18),
        (0.25, 0.16), (0.50, 0.12), (0.75, 0.08), (1.00, 0.05)
    ]
    acc = frame_u8.astype(np.float32) * 0.18
    for mult, wt in taps:
        if mult == 0.0:
            continue
        sc = max(0.72, 1.0 + rad_amount * mult)
        ang = rot_amount_deg * mult
        M = cv2.getRotationMatrix2D((_C, _C), ang, sc)
        w = cv2.warpAffine(frame_u8, M, (SQ, SQ), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        acc += w.astype(np.float32) * wt
    return np.clip(acc, 0, 255).astype(np.uint8)


def transform_sq_u8(frame_u8, scale=1.0, dx=0.0, dy=0.0, rot_deg=0.0):
    if abs(scale - 1.0) < 0.001 and abs(dx) < 0.3 and abs(dy) < 0.3 and abs(rot_deg) < 0.02:
        return frame_u8
    M = cv2.getRotationMatrix2D((_C, _C), rot_deg, scale)
    M[0, 2] += dx
    M[1, 2] += dy
    return cv2.warpAffine(frame_u8, M, (SQ, SQ), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)


def composite_two_clip_whip(frame_a, frame_b, progress, tr_type):
    """TRUE 2-layer AE Speed-Graph Whip-Pan (85% Ease-In / 85% Ease-Out, up to 108px directional blur)."""
    u = max(0.0, min(1.0, progress))
    pw = 3.8
    if u < 0.5:
        s = 0.5 * ((2.0 * u) ** pw)
        vel = pw * ((2.0 * u) ** (pw - 1.0))
    else:
        s = 1.0 - 0.5 * ((2.0 * (1.0 - u)) ** pw)
        vel = pw * ((2.0 * (1.0 - u)) ** (pw - 1.0))
    vel_norm = min(1.0, vel / pw)

    offset = max(0, min(SQ, int(round(s * SQ))))
    out = np.empty((SQ, SQ, 3), dtype=np.uint8)

    if tr_type == "whip_right":
        if offset == 0:
            out[:] = frame_a
        elif offset == SQ:
            out[:] = frame_b
        else:
            out[:, :offset] = frame_b[:, SQ - offset:]
            out[:, offset:] = frame_a[:, :SQ - offset]
        axis = "x"
    elif tr_type == "whip_left":
        rem = SQ - offset
        if rem == SQ:
            out[:] = frame_a
        elif rem == 0:
            out[:] = frame_b
        else:
            out[:, :rem] = frame_a[:, offset:]
            out[:, rem:] = frame_b[:, :offset]
        axis = "x"
    elif tr_type == "whip_down":
        if offset == 0:
            out[:] = frame_a
        elif offset == SQ:
            out[:] = frame_b
        else:
            out[:offset, :] = frame_b[SQ - offset:, :]
            out[offset:, :] = frame_a[:SQ - offset, :]
        axis = "y"
    else:  # whip_up
        rem = SQ - offset
        if rem == SQ:
            out[:] = frame_a
        elif rem == 0:
            out[:] = frame_b
        else:
            out[:rem, :] = frame_a[offset:, :]
            out[rem:, :] = frame_b[:offset, :]
        axis = "y"

    blur_len = 108.0 * (vel_norm ** 0.78)
    if blur_len >= 3.0:
        out = apply_directional_motion_blur(out, blur_len, axis=axis)
    return out, vel_norm


def build_ae_speed_graph_lut(mode="ae_graph", n_steps=1001):
    """TRUE After Effects Speed Graph (Twixtor / Time Remap Easy Ease 85% / 85%)."""
    us = np.linspace(0.0, 1.0, n_steps, dtype=np.float64)
    v = np.zeros_like(us)
    if mode == "intro_graph":
        for i, u in enumerate(us):
            v[i] = 0.36 + 0.14 * math.sin(u * math.pi * 2.0) + 1.90 * (u ** 4.8)
    elif mode == "quick_graph":
        for i, u in enumerate(us):
            v[i] = 0.22 + 2.58 * ((1.0 - u) ** 4.8) + 2.08 * (u ** 4.4)
    else:
        for i, u in enumerate(us):
            v[i] = 0.15 + 3.05 * ((1.0 - u) ** 6.0) + 2.40 * (u ** 5.4)

    cum = np.cumsum(v)
    cum = (cum - cum[0]) / max(1e-9, (cum[-1] - cum[0]))
    return cum.astype(np.float32), v.astype(np.float32)


_VEL_LUTS = {m: build_ae_speed_graph_lut(m) for m in ("ae_graph", "quick_graph", "intro_graph")}


def sample_speed_graph(u, mode="ae_graph"):
    pl, vl = _VEL_LUTS.get(mode, _VEL_LUTS["ae_graph"])
    u = max(0.0, min(1.0, u))
    fi = u * (len(pl) - 1)
    i0 = int(math.floor(fi))
    i1 = min(len(pl) - 1, i0 + 1)
    fr = fi - i0
    return float(pl[i0] * (1.0 - fr) + pl[i1] * fr), float(vl[i0] * (1.0 - fr) + vl[i1] * fr)


def ae_camera_graph_curve(u):
    """TRUE After Effects 85%-Influence Speed-Graph S-Curve for Zoom-In / Zoom-Out."""
    u = max(0.0, min(1.0, u))
    return 0.48 * (1.0 - (1.0 - u) ** 4.2) + 0.04 * u + 0.48 * (u ** 4.2)


def probe_video(path):
    out = subprocess.check_output([
        "ffprobe", "-v", "error", "-select_streams", "v:0",
        "-show_entries", "stream=width,height,r_frame_rate,duration",
        "-of", "csv=p=0", path
    ], text=True).strip().split(",")
    w, h = int(out[0]), int(out[1])
    num, den = map(float, out[2].split("/"))
    return w, h, num / den, float(out[3])


class SquareOpticalFlowClip:
    """HD 1080x1080 clip with bidirectional DIS Optical Flow + TRUE 7-Tap Motion-Vector RSMB."""

    def __init__(self, frames_u8):
        self.frames = frames_u8
        self.n = frames_u8.shape[0]
        self.last_i0 = -1
        self.last_flow = None
        self.prev_pair = None
        self.fs = 360
        self.sc = SQ / float(self.fs)

    def _get_flow(self, i0):
        if i0 < 0 or i0 >= self.n - 1:
            return None
        if i0 == self.last_i0:
            return self.last_flow
        prev_i0 = self.last_i0
        self.last_i0 = i0
        f0, f1 = self.frames[i0], self.frames[i0 + 1]
        diff = float(np.mean(np.abs(f0[::10, ::10].astype(np.int16) - f1[::10, ::10].astype(np.int16))))
        if diff > 30.0:
            self.last_flow = None
            self.prev_pair = None
            return None
        g0 = cv2.cvtColor(cv2.resize(f0, (self.fs, self.fs), interpolation=cv2.INTER_AREA), cv2.COLOR_RGB2GRAY)
        g1 = cv2.cvtColor(cv2.resize(f1, (self.fs, self.fs), interpolation=cv2.INTER_AREA), cv2.COLOR_RGB2GRAY)
        ff = cv2.GaussianBlur(_DIS.calc(g0, g1, None), (7, 7), 1.5)
        fb = cv2.GaussianBlur(_DIS.calc(g1, g0, None), (7, 7), 1.5)
        if self.prev_pair is not None and i0 == prev_i0 + 1:
            pf, pb = self.prev_pair
            ff = ff * 0.78 + pf * 0.22
            fb = fb * 0.78 + pb * 0.22
        self.prev_pair = (ff.copy(), fb.copy())
        ff_full = cv2.resize(ff, (SQ, SQ), interpolation=cv2.INTER_LINEAR) * self.sc
        fb_full = cv2.resize(fb, (SQ, SQ), interpolation=cv2.INTER_LINEAR) * self.sc
        self.last_flow = (ff_full, fb_full)
        return self.last_flow

    def sample_u8(self, p, return_flow=False):
        idx = max(0.0, min(float(self.n - 1), p * (self.n - 1)))
        i0 = int(math.floor(idx))
        i1 = min(self.n - 1, i0 + 1)
        frac = idx - i0
        fl = self._get_flow(min(i0, max(0, self.n - 2)))
        if i0 == i1 or frac < 0.015:
            f = self.frames[i0]
        elif frac > 0.985:
            f = self.frames[i1]
        elif fl is None:
            f = self.frames[i0] if frac < 0.5 else self.frames[i1]
        else:
            ff, fb = fl
            w0 = cv2.remap(self.frames[i0], _GX - ff[:, :, 0] * frac, _GY - ff[:, :, 1] * frac, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            w1 = cv2.remap(self.frames[i1], _GX - fb[:, :, 0] * (1.0 - frac), _GY - fb[:, :, 1] * (1.0 - frac), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            f = cv2.addWeighted(w0, 1.0 - frac, w1, frac, 0.0)
        return (f, fl) if return_flow else f

    def sample_with_pro_rsmb(self, p, v_real):
        """TRUE 7-Tap Motion-Vector RSMB Pro along live DIS optical flow vectors."""
        f, fl = self.sample_u8(p, return_flow=True)
        if fl is None:
            return f
        shutter = min(1.85, 0.20 + max(0.0, v_real - 0.30) * 0.58)
        if shutter < 0.26:
            return f
        ff = fl[0]
        vx = np.clip(ff[:, :, 0] * shutter, -48.0, 48.0)
        vy = np.clip(ff[:, :, 1] * shutter, -48.0, 48.0)

        if v_real >= 1.15:
            taps = [(-0.75, 0.08), (-0.50, 0.13), (-0.25, 0.17), (0.25, 0.17), (0.50, 0.13), (0.75, 0.08)]
            acc = f.astype(np.float32) * 0.24
        else:
            taps = [(-0.55, 0.13), (-0.28, 0.19), (0.28, 0.19), (0.55, 0.13)]
            acc = f.astype(np.float32) * 0.36
        for mult, wt in taps:
            w = cv2.remap(f, _GX - vx * mult, _GY - vy * mult, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            acc += w.astype(np.float32) * wt
        return np.clip(acc, 0, 255).astype(np.uint8)


def extract_sq_clip(seg):
    src_path = seg["src"]
    src_start = float(seg["src_start"])
    src_span = float(seg["src_span"])
    framing = seg.get("framing", "square_crop")
    x_bias = float(seg.get("x_bias", 0.0))
    y_bias = float(seg.get("y_bias", 0.16))
    zoom = float(seg.get("zoom", 1.18))

    sw, sh, sfps, sdur = probe_video(src_path)
    src_start = max(0.0, min(src_start, max(0.0, sdur - src_span - 0.1)))
    pad_dur = min(src_span + 0.10, sdur - src_start)

    if framing == "wide_group":
        fc = (
            f"[0:v]split=2[bg][fg];"
            f"[bg]scale={SQ}:{SQ}:force_original_aspect_ratio=increase:flags=lanczos,"
            f"crop={SQ}:{SQ},gblur=sigma=26,eq=brightness=-0.16:saturation=0.82[bgb];"
            f"[fg]scale={SQ}:-2:flags=lanczos[fgc];"
            f"[bgb][fgc]overlay=0:(H-h)/2"
        )
        vf_args = ["-filter_complex", fc]
    else:
        eff_zoom = max(1.0, float(zoom))
        side = int(min(sw, sh) / eff_zoom)
        cx = int(max(0, min(sw - side, (sw - side) * 0.5 + x_bias * (sw - side) * 0.5)))
        cy = int(max(0, min(sh - side, (sh - side) * y_bias)))
        vf = f"crop={side}:{side}:{cx}:{cy},scale={SQ}:{SQ}:flags=lanczos"
        vf_args = ["-vf", vf]

    cmd = [
        "ffmpeg", "-v", "error",
        "-ss", f"{src_start:.3f}", "-t", f"{pad_dur:.3f}",
        "-i", src_path,
        *vf_args,
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-"
    ]
    raw = subprocess.check_output(cmd)
    n_f = len(raw) // (SQ * SQ * 3)
    if n_f < 2:
        raise RuntimeError(f"Empty clip from {src_path} @ {src_start}")
    arr = np.frombuffer(raw[: n_f * SQ * SQ * 3], dtype=np.uint8).reshape((n_f, SQ, SQ, 3)).copy()
    return SquareOpticalFlowClip(arr)


WHIP_TYPES = {"whip_right", "whip_left", "whip_up", "whip_down"}


def render_style02_edit(edit_cfg, out_dir, default_wm, vig_u8):
    t_start = time.time()
    name = edit_cfg["name"]
    out_mp4 = os.path.join(out_dir, f"{name}.mp4")
    audio_path = edit_cfg["audio"]
    audio_start = float(edit_cfg.get("audio_start", 0.0))
    total_dur = float(edit_cfg["duration"])
    intro_end = float(edit_cfg.get("intro_end", 3.0))
    phrase2_start = float(edit_cfg.get("phrase2_start", total_dur * 0.55))
    end_fade_start = float(edit_cfg.get("end_fade_start", total_dur - 0.55))
    grading = edit_cfg.get("grading", {})
    base_lut = build_dreamy_lut(grading, exp_delta=0.0)
    segments = edit_cfg["segments"]
    wm_data = load_watermark(edit_cfg["watermark_png"]) if "watermark_png" in edit_cfg else default_wm

    print(f"\n>>> RENDERING [02_dreamy_square_ae] {name} ({total_dur:.2f}s @ {FPS}fps, {len(segments)} cuts) <<<", flush=True)

    tmp_aud = os.path.join(out_dir, f"_tmp_{name}_aud.wav")
    subprocess.run([
        "ffmpeg", "-y", "-v", "error",
        "-ss", f"{audio_start:.3f}", "-t", f"{total_dur:.3f}",
        "-i", audio_path,
        "-af", "loudnorm=I=-14.5:TP=-1.8:LRA=9,alimiter=limit=-1.2dB:attack=5:release=50,afade=t=in:st=0:d=0.06,afade=t=out:st="
               f"{max(0.0, end_fade_start):.3f}:d={max(0.35, total_dur - end_fade_start):.3f}",
        "-ac", "2", "-ar", "44100", tmp_aud
    ], check=True)

    enc_cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{OUT_W}x{OUT_H}", "-r", str(FPS),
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

    canvas_916 = np.zeros((OUT_H, OUT_W, 3), dtype=np.uint8)
    wm_overlaps_sq = False
    if wm_data is not None:
        wy0, wy1, wrgb, walp = wm_data
        if wy0 < SQ_Y0 + SQ:
            wm_overlaps_sq = True
        else:
            roi = canvas_916[wy0:wy1, :, :].astype(np.float32)
            canvas_916[wy0:wy1, :, :] = np.clip(roi * (1.0 - walp) + wrgb * walp, 0, 255).astype(np.uint8)

    n_total = int(round(total_dur * FPS))

    seg_idx = 0
    prev_clip = None
    cur_clip = extract_sq_clip(segments[0])
    next_clip = extract_sq_clip(segments[1]) if len(segments) > 1 else None
    prev_scale = 1.0
    prev_rot = 0.0

    for fi in range(n_total):
        t = fi / float(FPS)
        cut_happened = False
        while seg_idx < len(segments) - 1 and t >= float(segments[seg_idx]["out_end"]):
            prev_clip = cur_clip
            cur_clip = next_clip
            seg_idx += 1
            cut_happened = True
            next_clip = extract_sq_clip(segments[seg_idx + 1]) if seg_idx + 1 < len(segments) else None

        seg = segments[seg_idx]
        s0, s1 = float(seg["out_start"]), float(seg["out_end"])
        s_dur = max(0.05, s1 - s0)
        t_in = max(0.0, t - s0)
        t_left = max(0.0, s1 - t)
        u = min(1.0, t_in / s_dur)

        p, v_real = sample_speed_graph(u, seg.get("velocity", "ae_graph"))
        sq = cur_clip.sample_with_pro_rsmb(p, v_real)

        cam_dir = seg.get("cam", "in" if seg_idx % 2 == 0 else "out")
        g = ae_camera_graph_curve(u)
        pan_dir = 1.0 if (seg_idx % 2 == 0) else -1.0
        if cam_dir == "in":
            base_scale = 0.98 + 0.28 * g
            cam_dx = pan_dir * (24.0 * (g - 0.5))
            cam_dy = -16.0 * (g - 0.5)
            cam_rot = pan_dir * (1.8 * (g - 0.5))
        elif cam_dir == "out":
            base_scale = 1.26 - 0.26 * g
            cam_dx = -pan_dir * (24.0 * (g - 0.5))
            cam_dy = 16.0 * (g - 0.5)
            cam_rot = -pan_dir * (1.8 * (g - 0.5))
        else:
            drop_pull = (1.0 - min(1.0, t_left / 0.28)) ** 3.2 if t_left < 0.28 else 0.0
            base_scale = 1.01 + 0.09 * (u ** 1.4) + 0.14 * drop_pull
            cam_dx, cam_dy, cam_rot = 0.0, 0.0, 0.0

        null_dx = 8.5 * math.sin(t * 1.85) + 3.5 * math.cos(t * 3.15)
        null_dy = 6.5 * math.cos(t * 1.55) + 2.8 * math.sin(t * 2.75)
        null_rot = 0.65 * math.sin(t * 1.65) + 0.25 * math.cos(t * 2.95)

        tr_in = seg.get("tr_in", "none")
        tr_out = segments[seg_idx + 1].get("tr_in", "none") if seg_idx < len(segments) - 1 else "none"
        is_drop_zone = t >= intro_end - 0.02
        is_scrapbook = bool(seg.get("scrapbook", False))

        scale = base_scale
        dx = cam_dx + null_dx
        dy = cam_dy + null_dy
        rot = cam_rot + null_rot
        rad_blur = 0.0
        spin_blur_deg = 0.0
        blur_r = 0.0
        ripple_amp = 0.0
        ripple_phase = t * 18.0
        exp_delta = 0.0
        prism = 0.006 if t >= phrase2_start else 0.0018
        whip_applied = False

        if seg_idx > 0 and is_drop_zone and tr_in != "ghost_morph":
            in_dur = min(0.28, s_dur * 0.48)
            if t_in < in_dur:
                k_b = (1.0 - t_in / in_dur) ** 2.1
                peak_b = 14.0 if tr_in in WHIP_TYPES else float(seg.get("blur_in", 26.0))
                blur_r = max(blur_r, peak_b * k_b)
                if tr_in not in WHIP_TYPES:
                    ripple_amp = max(ripple_amp, float(seg.get("ripple_in", 24.0)) * (k_b ** 1.1))
            exp_delta += float(seg.get("flash_in", 0.34)) * math.exp(-t_in * 9.5)

        if seg_idx < len(segments) - 1 and float(segments[seg_idx + 1]["out_start"]) < end_fade_start + 0.05:
            if tr_out != "ghost_morph":
                out_dur = min(0.22, s_dur * 0.42)
                if t_left < out_dur:
                    k_o = (1.0 - t_left / out_dur) ** 2.2
                    peak_bo = 13.0 if tr_out in WHIP_TYPES else float(seg.get("blur_out", 24.0))
                    blur_r = max(blur_r, peak_bo * k_o)
                    if tr_out not in WHIP_TYPES:
                        ripple_amp = max(ripple_amp, float(seg.get("ripple_out", 18.0)) * (k_o ** 1.1))
                    exp_delta -= float(seg.get("dip_out", 0.24)) * k_o

        half_w_in = min(0.15, s_dur * 0.34)
        half_w_out = min(0.15, s_dur * 0.34)

        if not is_scrapbook and tr_in in WHIP_TYPES and prev_clip is not None and t_in < half_w_in:
            prog = 0.5 + 0.5 * (t_in / half_w_in)
            fa = transform_sq_u8(prev_clip.sample_with_pro_rsmb(1.0, 2.6), scale=1.08, dx=null_dx, dy=null_dy, rot_deg=null_rot)
            fb = transform_sq_u8(sq, scale=base_scale, dx=null_dx, dy=null_dy, rot_deg=null_rot)
            sq, vnorm = composite_two_clip_whip(fa, fb, prog, tr_in)
            whip_applied = True
            blur_r = max(blur_r, 15.0 * vnorm)
            prism = max(prism, float(seg.get("prism_in", 0.024)) * (0.45 + 0.55 * vnorm))
        elif not is_scrapbook and tr_out in WHIP_TYPES and next_clip is not None and t_left < half_w_out and float(segments[seg_idx + 1]["out_start"]) < end_fade_start + 0.05:
            prog = 0.5 * (1.0 - t_left / half_w_out)
            fa = transform_sq_u8(sq, scale=base_scale, dx=null_dx, dy=null_dy, rot_deg=null_rot)
            fb = transform_sq_u8(next_clip.sample_with_pro_rsmb(0.0, 2.8), scale=1.08, dx=null_dx, dy=null_dy, rot_deg=null_rot)
            sq, vnorm = composite_two_clip_whip(fa, fb, prog, tr_out)
            whip_applied = True
            blur_r = max(blur_r, 14.0 * vnorm)
            prism = max(prism, 0.022 * vnorm)
            exp_delta += 0.10 * vnorm

        if not whip_applied and tr_in == "ghost_morph" and prev_clip is not None:
            tm = min(0.28, s_dur * 0.55)
            if t_in < tm:
                af = t_in / tm
                as_ = af * af * (3.0 - 2.0 * af)
                sq = cv2.addWeighted(prev_clip.sample_with_pro_rsmb(1.0, 1.5), 1.0 - as_, sq, as_, 0.0)
                exp_delta += 0.16 * math.sin(af * math.pi)
                blur_r = max(blur_r, 14.0 * math.sin(af * math.pi))
                prism = max(prism, 0.016 * math.sin(af * math.pi))

        if not whip_applied:
            T_in = min(0.26, s_dur * 0.48)
            if tr_in in ("zoom_in_through", "zoom_out_through", "spin_whip") and t_in < T_in:
                k = (1.0 - t_in / T_in) ** 3.4
                k_vel = (1.0 - t_in / T_in) ** 2.2
                if tr_in == "zoom_in_through":
                    scale *= (1.0 - 0.16 * k)
                    rad_blur = max(rad_blur, 0.105 * k_vel)
                    rot += 5.5 * k
                    spin_blur_deg = max(spin_blur_deg, 2.4 * k_vel)
                elif tr_in == "zoom_out_through":
                    scale *= (1.0 + 0.52 * k)
                    rad_blur = max(rad_blur, 0.105 * k_vel)
                    rot -= 5.5 * k
                    spin_blur_deg = max(spin_blur_deg, 2.4 * k_vel)
                elif tr_in == "spin_whip":
                    rot -= 32.0 * k
                    scale *= (1.0 + 0.30 * k)
                    rad_blur = max(rad_blur, 0.095 * k_vel)
                    spin_blur_deg = max(spin_blur_deg, 8.5 * k_vel)
                    prism = max(prism, 0.030 * k_vel)

                if prev_clip is not None and t_in < 0.085:
                    bl = (1.0 - t_in / 0.085) * 0.46
                    sq = cv2.addWeighted(sq, 1.0 - bl, prev_clip.sample_with_pro_rsmb(1.0, 2.5), bl, 0.0)
                prism = max(prism, float(seg.get("prism_in", 0.022)) * math.exp(-t_in * 9.0))

            T_out = min(0.20, s_dur * 0.40)
            if tr_out in ("zoom_in_through", "zoom_out_through", "spin_whip") and t_left < T_out and float(segments[seg_idx + 1]["out_start"]) < end_fade_start + 0.05:
                ko = (1.0 - t_left / T_out) ** 3.2
                ko_vel = (1.0 - t_left / T_out) ** 2.0
                if tr_out == "zoom_in_through":
                    scale *= (1.0 + 0.55 * ko)
                    rad_blur = max(rad_blur, 0.098 * ko_vel)
                    rot -= 5.5 * ko
                    spin_blur_deg = max(spin_blur_deg, 2.2 * ko_vel)
                elif tr_out == "zoom_out_through":
                    scale *= (1.0 - 0.14 * ko)
                    rad_blur = max(rad_blur, 0.098 * ko_vel)
                    rot += 5.5 * ko
                    spin_blur_deg = max(spin_blur_deg, 2.2 * ko_vel)
                elif tr_out == "spin_whip":
                    rot += 32.0 * ko
                    scale *= (1.0 + 0.34 * ko)
                    rad_blur = max(rad_blur, 0.092 * ko_vel)
                    spin_blur_deg = max(spin_blur_deg, 8.0 * ko_vel)
                    prism = max(prism, 0.026 * ko_vel)

            bw_amt = 0.0
            bw_pop = seg.get("bw_pop")
            if bw_pop and bw_pop[0] <= t_in <= bw_pop[1]:
                bw_amt = 1.0
                scale *= 1.08
                exp_delta += 0.08 * math.exp(-(t_in - bw_pop[0]) * 14.0)

            ds = 0.0 if cut_happened else abs(scale - prev_scale)
            dr = 0.0 if cut_happened else abs(rot - prev_rot)
            prev_scale = scale
            prev_rot = rot
            if ds > 0.0022:
                rad_blur = max(rad_blur, min(0.085, ds * 2.4))
            if dr > 0.18:
                spin_blur_deg = max(spin_blur_deg, min(6.5, dr * 1.4))

            if is_scrapbook:
                sq = apply_scrapbook_sq_u8(
                    sq, u,
                    tilt_deg=float(seg.get("scrapbook_tilt", 4.6)),
                    tape_flip=bool(seg.get("scrapbook_flip", False))
                )
                sq = transform_sq_u8(sq, scale=1.0 + 0.08 * g, dx=dx * 0.35, dy=dy * 0.35, rot_deg=0.0)
                if rad_blur >= 0.005:
                    sq = apply_radial_and_spin_blur(sq, rad_blur * 0.65, spin_blur_deg * 0.4)
            else:
                sq = transform_sq_u8(sq, scale=scale, dx=dx, dy=dy, rot_deg=rot)
                if rad_blur >= 0.004 or spin_blur_deg >= 0.35:
                    sq = apply_radial_and_spin_blur(sq, rad_blur, spin_blur_deg)
        else:
            bw_amt = 0.0
            prev_scale = base_scale
            prev_rot = null_rot

        if ripple_amp > 0.8 and not is_scrapbook:
            sq = apply_ripple_sq_u8(sq, ripple_amp, ripple_phase)
        if blur_r > 0.7:
            sq = camera_lens_blur_sq_u8(sq, blur_r)

        if prism >= 0.0025:
            sq = apply_radial_prism_u8(sq, prism)

        intro_desat = 0.0
        if intro_end > 0.2 and t < intro_end:
            intro_desat = min(1.0, max(0.0, (intro_end - t) / 0.35)) if t > intro_end - 0.35 else 1.0
        sq = apply_dreamy_grading_sq_u8(sq, grading, base_lut, vig_u8, intro_desat=intro_desat, bw_amt=bw_amt, exp_delta=exp_delta)

        if t < 0.25:
            sq = cv2.convertScaleAbs(sq, alpha=t / 0.25, beta=0)
        if t >= end_fade_start:
            rem = max(0.0, 1.0 - (t - end_fade_start) / max(0.25, total_dur - end_fade_start))
            sq = cv2.convertScaleAbs(sq, alpha=rem * rem, beta=0)

        canvas_916[SQ_Y0 : SQ_Y0 + SQ, :, :] = sq
        if wm_overlaps_sq and wm_data is not None:
            wy0, wy1, wrgb, walp = wm_data
            roi = canvas_916[wy0:wy1, :, :].astype(np.float32)
            canvas_916[wy0:wy1, :, :] = np.clip(roi * (1.0 - walp) + wrgb * walp, 0, 255).astype(np.uint8)

        proc.stdin.write(canvas_916.tobytes())
        if (fi + 1) % 180 == 0:
            print(f"  [{name}] {fi+1}/{n_total} frames ({100*(fi+1)//n_total}%) - {time.time()-t_start:.1f}s", flush=True)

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
    parser = argparse.ArgumentParser(description="Motio Edit Style 02 — Dreamy Square AE Speed-Graph Velocity (1080x1920 60fps)")
    parser.add_argument("--config", required=True, help="Path to edit JSON config")
    parser.add_argument("--only", nargs="*", help="Optional subset of edit names")
    args = parser.parse_args()

    with open(args.config, "r", encoding="utf-8") as f:
        cfg = json.load(f)
    out_dir = cfg["out_dir"]
    os.makedirs(out_dir, exist_ok=True)
    default_wm = load_watermark(cfg.get("watermark_png"))
    vig_u8 = make_sq_vignette_u8(float(cfg.get("vignette_strength", 0.13)))
    only = set(args.only) if args.only else None

    for ed in cfg["edits"]:
        if only and ed["name"] not in only:
            continue
        render_style02_edit(ed, out_dir, default_wm, vig_u8)


if __name__ == "__main__":
    main()
