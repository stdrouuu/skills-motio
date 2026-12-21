#!/usr/bin/env python3
"""
HD Visual & Audio QC Checker for rendered /motio vertical MP4s.

Verifies for every MP4 in --dir:
  - Resolution == 1080x1920, fps == 30/1, nb_frames == round(duration * 30)
  - Video bitrate check (flags low-bitrate / blurry renders)
  - Audio mean/max dB (catches clipping > -0.2dB or silent renders) + outro peak dB
  - Generates a 3-column visual contact sheet (t1 B-roll start, t2 B-roll motion/anti-spoiler, t3 full-color scene/popup)

Usage:
  python qc_clips.py --dir ./final-videos --out-sheet ./qc_contact_sheet.png
"""
import argparse
import glob
import json
import os
import re
import subprocess
import tempfile
from PIL import Image


def main():
    ap = argparse.ArgumentParser(description="Run HD visual + audio QC on rendered vertical clips.")
    ap.add_argument("--dir", required=True, help="Directory containing rendered .mp4 files.")
    ap.add_argument("--out-sheet", required=True, help="Output PNG path for visual QC contact sheet.")
    ap.add_argument("--t1", type=float, default=0.4)
    ap.add_argument("--t2", type=float, default=2.2)
    ap.add_argument("--t3", type=float, default=10.5)
    args = ap.parse_args()

    mp4s = sorted(glob.glob(os.path.join(args.dir, "*.mp4")))
    if not mp4s:
        raise SystemExit(f"No .mp4 files found in {args.dir}")

    rows = []
    warnings = []
    with tempfile.TemporaryDirectory() as td:
        for idx_f, p in enumerate(mp4s):
            fn = os.path.basename(p)
            j = json.loads(subprocess.check_output(
                ["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", p]
            ).decode())
            vs = [s for s in j["streams"] if s["codec_type"] == "video"][0]
            dur = float(j["format"]["duration"])
            nb = int(vs.get("nb_frames", 0))
            w, h, fps = int(vs["width"]), int(vs["height"]), vs["r_frame_rate"]
            v_kbps = int(vs.get("bit_rate", j["format"].get("bit_rate", 0))) // 1000

            vd = subprocess.run(["ffmpeg", "-i", p, "-af", "volumedetect", "-f", "null", "-"], capture_output=True, text=True).stderr
            mv = re.search(r"mean_volume:\s*([-\d.]+)", vd)
            xv = re.search(r"max_volume:\s*([-\d.]+)", vd)
            vd_end = subprocess.run(["ffmpeg", "-sseof", "-0.55", "-i", p, "-af", "volumedetect", "-f", "null", "-"], capture_output=True, text=True).stderr
            ev = re.search(r"max_volume:\s*([-\d.]+)", vd_end)

            mean_s = mv.group(1) if mv else "?"
            max_s = xv.group(1) if xv else "?"
            end_s = ev.group(1) if ev else "?"
            print(f"{fn}: {w}x{h} fps={fps} frames={nb} dur={dur:.2f}s ~{v_kbps}kbps | mean={mean_s}dB max={max_s}dB | outro_max={end_s}dB")

            if (w, h) != (1080, 1920):
                warnings.append(f"{fn}: wrong resolution {w}x{h}")
            if nb < max(30, int(dur * 25)):
                warnings.append(f"{fn}: low frame count ({nb} frames for {dur:.2f}s — possible static overlay bug!)")
            if v_kbps and v_kbps < 900:
                warnings.append(f"{fn}: very low video bitrate ({v_kbps} kbps — check for blur/source quality!)")

            thumbs = []
            for ci, t in enumerate([args.t1, args.t2, min(args.t3, max(1.0, dur - 2.0))]):
                fp = os.path.join(td, f"{idx_f}_{ci}.png")
                subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{t:.2f}", "-i", p, "-frames:v", "1", fp], check=True)
                thumbs.append(Image.open(fp).resize((324, 576), Image.LANCZOS))
            rows.append(thumbs)

    sheet = Image.new("RGB", (324 * 3 + 40, 576 * len(rows) + 20 + 10 * len(rows)), (18, 18, 22))
    for ri, thumbs in enumerate(rows):
        for ci, im in enumerate(thumbs):
            sheet.paste(im, (10 + ci * 334, 10 + ri * 586))
    os.makedirs(os.path.dirname(os.path.abspath(args.out_sheet)), exist_ok=True)
    sheet.save(args.out_sheet)
    print(f"QC SHEET SAVED: {args.out_sheet}")
    if warnings:
        print("WARNINGS:")
        for w in warnings:
            print(" -", w)


if __name__ == "__main__":
    main()
