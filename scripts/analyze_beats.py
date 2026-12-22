#!/usr/bin/env python3
"""
Motio Beat-Map & Energy Analyzer for Edit Styles.
Extracts exact onset/beat timestamps and per-second RMS energy from any audio/video file
so velocity cuts lock cleanly to the song's beat drops.
"""

import argparse
import json
import os
import subprocess
import tempfile

import numpy as np
from scipy.io import wavfile
from scipy.signal import find_peaks


def extract_wav(src_path, tmp_wav):
    r = subprocess.run([
        "ffmpeg", "-y", "-v", "error", "-i", src_path,
        "-vn", "-af", "channelmap=channel_layout=stereo", "-ac", "1", "-ar", "44100", tmp_wav
    ])
    if r.returncode != 0:
        subprocess.run([
            "ffmpeg", "-y", "-v", "error", "-guess_layout_max", "0", "-i", src_path,
            "-vn", "-ac", "1", "-ar", "44100", tmp_wav
        ], check=True)


def analyze_beats(src_path, start=0.0, end=None, min_gap=0.26, prominence=0.14):
    with tempfile.TemporaryDirectory() as td:
        wav_path = os.path.join(td, "audio.wav")
        extract_wav(src_path, wav_path)
        sr, data = wavfile.read(wav_path)
        x = data.mean(axis=1).astype(np.float32) if data.ndim == 2 else data.astype(np.float32)
        x = x / (np.max(np.abs(x)) + 1e-8)
        dur = len(x) / float(sr)

        hop = int(sr * 0.01)
        w = np.hanning(hop * 2)
        n_frames = (len(x) - hop * 2) // hop
        mags = np.zeros((n_frames, hop + 1), dtype=np.float32)
        for i in range(n_frames):
            mags[i] = np.abs(np.fft.rfft(x[i * hop : i * hop + hop * 2] * w))

        flux = np.sum(np.maximum(0, np.diff(mags, axis=0, prepend=mags[:1])), axis=1)
        low_flux = np.sum(np.maximum(0, np.diff(mags[:, 1:6], axis=0, prepend=mags[:1, 1:6])), axis=1)
        comb = 0.6 * (flux / (np.max(flux) + 1e-8)) + 0.4 * (low_flux / (np.max(low_flux) + 1e-8))
        comb = comb / (np.max(comb) + 1e-8)

        sec_rms = [round(float(np.sqrt(np.mean(x[int(s * sr) : int((s + 1) * sr)] ** 2))), 2) for s in range(int(dur))]
        peaks, _ = find_peaks(comb, prominence=prominence, distance=int(round(min_gap * 100)))
        end_t = dur if end is None else min(dur, end)
        beats = [round(p * 0.01 - start, 3) for p in peaks if start <= p * 0.01 <= end_t]
        return {"duration": round(dur, 2), "window": [start, round(end_t, 2)], "sec_rms": sec_rms, "beats": beats}


def main():
    parser = argparse.ArgumentParser(description="Analyze exact beat timestamps for Motio Edit Styles")
    parser.add_argument("--audio", required=True, help="Input audio or video file")
    parser.add_argument("--start", type=float, default=0.0, help="Window start in seconds")
    parser.add_argument("--end", type=float, default=None, help="Window end in seconds")
    parser.add_argument("--out-json", default=None, help="Optional JSON output path")
    args = parser.parse_args()

    res = analyze_beats(args.audio, start=args.start, end=args.end)
    if args.out_json:
        with open(args.out_json, "w", encoding="utf-8") as f:
            json.dump(res, f, indent=2)
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
