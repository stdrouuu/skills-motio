#!/usr/bin/env python3
"""
Motio Beat-Map & Precision BPM/Onset Analyzer for Edit Styles (01 & 02).

Supports:
1. Precision BPM-Locked Kick/Snare Onset Mode (`--bpm-lock`, recommended default):
   - Combines low-bass kick envelope (40-160 Hz, 65%) + broadband transient flux (160-6000 Hz, 35%)
     at ~5ms resolution, sweeps BPM with a fine 0.05-BPM phase-locked comb filter, and snaps every
     grid beat to the exact local drum transient (+-25ms) for sub-frame (+-5ms) beat lock!
2. Raw Spectral-Flux Peak Mode (`--raw-peaks`):
   - Returns unquantized spectral-flux peaks and per-second RMS energy.
"""

import argparse
import json
import os
import subprocess
import tempfile

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, filtfilt, find_peaks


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


def analyze_bpm_locked(wav_path, start=0.0, end=None, bpm_min=85.0, bpm_max=150.0):
    sr, data = wavfile.read(wav_path)
    y = data.mean(axis=1).astype(np.float32) if data.ndim > 1 else data.astype(np.float32)
    y = y / (np.max(np.abs(y)) + 1e-9)
    dur = len(y) / float(sr)
    end_t = dur if end is None else min(dur, end)
    win_dur = max(1.0, end_t - start)

    hop = 220  # ~5ms at 44.1 kHz
    b_low, a_low = butter(3, [40.0 / (sr * 0.5), 160.0 / (sr * 0.5)], btype="band")
    low = filtfilt(b_low, a_low, y)
    b_mid, a_mid = butter(3, [160.0 / (sr * 0.5), 6000.0 / (sr * 0.5)], btype="band")
    mid = filtfilt(b_mid, a_mid, y)

    n_frames = len(y) // hop
    low_rms = np.array([np.sqrt(np.mean(low[i * hop : (i + 1) * hop] ** 2)) for i in range(n_frames)], dtype=np.float32)
    mid_rms = np.array([np.sqrt(np.mean(mid[i * hop : (i + 1) * hop] ** 2)) for i in range(n_frames)], dtype=np.float32)
    low_flux = np.maximum(0.0, np.diff(low_rms, prepend=low_rms[0]))
    mid_flux = np.maximum(0.0, np.diff(mid_rms, prepend=mid_rms[0]))

    lf = low_flux / (np.percentile(low_flux, 98) + 1e-9)
    mf = mid_flux / (np.percentile(mid_flux, 98) + 1e-9)
    env = 0.65 * lf + 0.35 * mf
    times = np.arange(n_frames, dtype=np.float32) * (hop / float(sr))
    dt = float(times[1] - times[0])

    mask = (times >= start) & (times <= end_t)
    t_w, e_w, r_w = times[mask], env[mask], low_rms[mask]

    best_score, best_bpm, best_phase = -1.0, 120.0, 0.0
    for bpm in np.arange(bpm_min, bpm_max + 0.01, 0.05):
        T = 60.0 / bpm
        for ph in np.linspace(0.0, T, 60, endpoint=False):
            grid = np.arange(start + ph, end_t, T)
            idxs = np.clip(np.round((grid - start) / dt).astype(int), 0, len(e_w) - 1)
            score = 0.0
            for idx in idxs:
                score += float(np.max(e_w[max(0, idx - 3) : min(len(e_w), idx + 4)]))
            score /= max(1, len(idxs))
            if score > best_score:
                best_score, best_bpm, best_phase = score, float(bpm), float(ph)

    T = 60.0 / best_bpm
    snapped = []
    for tb in np.arange(start + best_phase, end_t, T):
        idx = int(round((tb - start) / dt))
        lo, hi = max(0, idx - 5), min(len(e_w), idx + 6)
        local_idx = lo + int(np.argmax(e_w[lo:hi]))
        t_abs = float(t_w[local_idx])
        snapped.append({
            "t_abs": round(t_abs, 3),
            "t_rel": round(t_abs - start, 3),
            "onset": round(float(e_w[local_idx]), 2),
            "bass": round(float(r_w[min(len(r_w) - 1, local_idx + 2)]), 2),
        })

    return {
        "mode": "bpm_lock",
        "duration": round(dur, 2),
        "window": [start, round(end_t, 2)],
        "bpm": round(best_bpm, 2),
        "period": round(T, 4),
        "beats": snapped,
    }


def analyze_raw_peaks(wav_path, start=0.0, end=None, min_gap=0.26, prominence=0.14):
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
    return {"mode": "raw_peaks", "duration": round(dur, 2), "window": [start, round(end_t, 2)], "sec_rms": sec_rms, "beats": beats}


def main():
    parser = argparse.ArgumentParser(description="Analyze exact BPM & kick-onset beat timestamps for Motio Edit Styles")
    parser.add_argument("--audio", required=True, help="Input audio or video file")
    parser.add_argument("--start", type=float, default=0.0, help="Window start in seconds")
    parser.add_argument("--end", type=float, default=None, help="Window end in seconds")
    parser.add_argument("--bpm-min", type=float, default=85.0, help="Minimum BPM for comb sweep")
    parser.add_argument("--bpm-max", type=float, default=150.0, help="Maximum BPM for comb sweep")
    parser.add_argument("--raw-peaks", action="store_true", help="Use legacy unquantized spectral-flux peak mode")
    parser.add_argument("--out-json", default=None, help="Optional JSON output path")
    args = parser.parse_args()

    with tempfile.TemporaryDirectory() as td:
        wav_path = os.path.join(td, "audio.wav")
        extract_wav(args.audio, wav_path)
        if args.raw_peaks:
            res = analyze_raw_peaks(wav_path, start=args.start, end=args.end)
        else:
            res = analyze_bpm_locked(wav_path, start=args.start, end=args.end, bpm_min=args.bpm_min, bpm_max=args.bpm_max)

    if args.out_json:
        with open(args.out_json, "w", encoding="utf-8") as f:
            json.dump(res, f, indent=2)
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
