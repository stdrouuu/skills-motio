#!/usr/bin/env python3
"""
Generate genuine TikTok TTS audio (e.g. `en_us_001` English female or `id_001` Indonesian female).

Usage:
  python tiktok_tts.py --text "Just chilling on stream when chat suddenly asks this!" --voice en_us_001 --out hook.mp3
  python tiktok_tts.py --text "Wait until the end!" --voice id_001 --out hook.mp3
"""
import argparse
import base64
import os
import subprocess
import sys
import requests

API_URL = "https://ottsy.weilbyte.dev/api/generation"


def probe_duration(path: str) -> float:
    out = subprocess.check_output(
        [
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=nw=1:nk=1", path,
        ]
    ).decode().strip()
    return float(out)


def generate_tts(text: str, out_path: str, voice: str = "id_001", timeout: int = 30) -> float:
    text = text.strip()
    if not text:
        raise ValueError("Text cannot be empty.")
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    resp = requests.post(
        API_URL,
        json={"text": text, "voice": voice},
        timeout=timeout,
    )
    resp.raise_for_status()
    payload = resp.json()
    if not payload.get("success") or not payload.get("data"):
        raise RuntimeError(f"TikTok TTS API error: {payload}")
    with open(out_path, "wb") as f:
        f.write(base64.b64decode(payload["data"]))
    return probe_duration(out_path)


def main():
    ap = argparse.ArgumentParser(description="Synthesize TikTok TTS voiceover.")
    ap.add_argument("--text", required=True, help="Exact hook text (must match on-screen hook 1:1).")
    ap.add_argument("--out", required=True, help="Output MP3 file path.")
    ap.add_argument("--voice", default="id_001", help="TikTok voice ID (default: id_001 Indonesian female).")
    args = ap.parse_args()

    dur = generate_tts(args.text, args.out, voice=args.voice)
    print(f"OK: {args.out} ({dur:.2f}s, voice={args.voice})")


if __name__ == "__main__":
    main()
