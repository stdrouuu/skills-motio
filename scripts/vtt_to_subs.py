#!/usr/bin/env python3
"""
Download YouTube auto-subtitles (.vtt) and parse word-level timings into:
  1. Readable timestamped transcript (.txt) for hunting viral clip moments.
  2. Phrase-level subtitle JSON (.json) for render_clip.py.

Usage:
  # Download VTT from YouTube video/VOD
  python vtt_to_subs.py download --url "https://www.youtube.com/watch?v=VIDEO_ID" --out-dir ./work

  # Parse VTT into readable transcript + clip subtitle JSON
  python vtt_to_subs.py parse --vtt ./work/VIDEO_ID.id.vtt --out-txt ./work/transcript.txt --out-json ./work/subs.json --clip-start 5100 --clip-end 5160
"""
import argparse
import html
import json
import os
import re
import subprocess


TS_RE = re.compile(r"(\d{2}):(\d{2}):(\d{2})\.(\d{3})")
WORD_TAG_RE = re.compile(r"<(\d{2}:\d{2}:\d{2}\.\d{3})><c>(.*?)</c>")


def ts_to_sec(ts: str) -> float:
    m = TS_RE.match(ts.strip())
    if not m:
        return 0.0
    h, mn, s, ms = map(int, m.groups())
    return h * 3600 + mn * 60 + s + ms / 1000.0


def sec_to_hms(sec: float) -> str:
    sec = max(0, int(sec))
    h, rem = divmod(sec, 3600)
    m, s = divmod(rem, 60)
    return f"{h:02d}:{m:02d}:{s:02d}"


def sanitize_word(word: str) -> str:
    """Clean ASR tokens: drop non-speech tags and strip excessive/lebay punctuation (!, .., ..., ?!)."""
    w = html.unescape(re.sub(r"<[^>]+>", "", word)).strip()
    if not w or re.match(r"^\[.*\]$", w) or re.match(r"^\(.*\)$", w):
        return ""
    # Strip lebay punctuation (!, .., ..., ?!, ??, trailing periods/commas) while preserving single clean '?'
    has_q = "?" in w and "!" not in w
    w = re.sub(r"[!.,;:\"\u201c\u201d\u2026]+", "", w).strip()
    w = re.sub(r"\?+", "?" if has_q else "", w).strip()
    return w


def parse_vtt_words(vtt_path: str):
    """Extract clean, non-duplicated word-level timestamps from YouTube auto-VTT."""
    with open(vtt_path, encoding="utf-8", errors="ignore") as f:
        raw = f.read()

    has_c_tags = "<c>" in raw
    blocks = re.split(r"\n\s*\n", raw)
    words = []
    for blk in blocks:
        lines = [ln.strip() for ln in blk.splitlines() if ln.strip()]
        if not lines:
            continue
        t_line = next((ln for ln in lines if "-->" in ln), None)
        if not t_line:
            continue
        parts = t_line.split("-->")
        cue_start = ts_to_sec(parts[0].strip().split()[0])
        cue_end = ts_to_sec(parts[1].strip().split()[0])
        if cue_end - cue_start < 0.08:
            # Skip 10ms static scroll-duplicate cues in YouTube rolling auto-VTT
            continue
        text_lines = [ln for ln in lines if ln != t_line and not ln.startswith("WEBVTT") and not ln.isdigit()]
        tagged = [ln for ln in text_lines if "<c>" in ln]
        if tagged:
            ln = tagged[-1]
            tokens_raw = re.split(r"(<\d{2}:\d{2}:\d{2}\.\d{3}>)", ln)
            cur_t = cue_start
            for seg in tokens_raw:
                tm_m = re.match(r"<(\d{2}:\d{2}:\d{2}\.\d{3})>", seg)
                if tm_m:
                    cur_t = ts_to_sec(tm_m.group(1))
                else:
                    raw_toks = html.unescape(re.sub(r"<[^>]+>", "", seg)).strip().split()
                    for idx_t, tok in enumerate(raw_toks):
                        w_clean = sanitize_word(tok)
                        if w_clean:
                            words.append({"t": round(cur_t + idx_t * 0.06, 3), "w": w_clean})
        elif not has_c_tags and text_lines:
            plain = html.unescape(re.sub(r"<[^>]+>", "", text_lines[-1])).strip()
            toks = [sanitize_word(t) for t in plain.split()]
            toks = [t for t in toks if t]
            if toks:
                step = max(0.14, (cue_end - cue_start) / len(toks))
                for i, tok in enumerate(toks):
                    words.append({"t": round(cue_start + i * step, 3), "w": tok})

    # Deduplicate overlapping roll-up words within 0.30s
    dedup = []
    for item in sorted(words, key=lambda x: x["t"]):
        if dedup and dedup[-1]["w"].lower() == item["w"].lower() and abs(item["t"] - dedup[-1]["t"]) < 0.30:
            continue
        dedup.append(item)
    return dedup


def group_phrases(words, clip_start: float = 0.0, clip_end: float = 1e9, max_words: int = 3, replacements: dict = None):
    """Group word list into tight 2-3 word karaoke phrases with exact per-word [s, e, w] timings."""
    scoped = []
    for w in words:
        if clip_start <= w["t"] <= clip_end:
            txt = w["w"]
            if replacements:
                txt = replacements.get(txt, replacements.get(txt.lower(), txt))
            txt = sanitize_word(txt)
            if txt:
                scoped.append({"t": round(w["t"] - clip_start, 3), "w": txt})

    # Assign tight per-word end timestamps (never early, never lingering late)
    timed = []
    dur_lim = max(0.0, clip_end - clip_start)
    for i, item in enumerate(scoped):
        s = item["t"]
        nxt_s = scoped[i + 1]["t"] if i + 1 < len(scoped) else min(dur_lim, s + 0.45)
        e = min(dur_lim, max(s + 0.12, min(nxt_s, s + 0.85)))
        timed.append({"s": round(s, 3), "e": round(e, 3), "w": item["w"]})

    phrases = []
    buf = []
    for tok in timed:
        if buf:
            gap = tok["s"] - buf[-1]["e"]
            if len(buf) >= max_words or gap > 0.65 or buf[-1]["w"].endswith("?"):
                phrases.append({"start": buf[0]["s"], "end": buf[-1]["e"], "words": buf})
                buf = []
        buf.append(tok)
    if buf:
        phrases.append({"start": buf[0]["s"], "end": buf[-1]["e"], "words": buf})
    return phrases


def write_readable_transcript(words, out_txt: str, chunk_sec: float = 15.0):
    lines = []
    cur_bucket = -1
    buf = []
    for w in words:
        b = int(w["t"] // chunk_sec)
        if b != cur_bucket:
            if buf:
                lines.append(f"[{sec_to_hms(cur_bucket * chunk_sec)}] " + " ".join(buf))
            cur_bucket = b
            buf = [w["w"]]
        else:
            buf.append(w["w"])
    if buf:
        lines.append(f"[{sec_to_hms(cur_bucket * chunk_sec)}] " + " ".join(buf))
    os.makedirs(os.path.dirname(os.path.abspath(out_txt)), exist_ok=True)
    with open(out_txt, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def main():
    ap = argparse.ArgumentParser(description="YouTube VTT downloader & TikTok subtitle parser.")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_dl = sub.add_parser("download", help="Download YouTube auto-subtitles (.vtt) via yt-dlp.")
    p_dl.add_argument("--url", required=True)
    p_dl.add_argument("--out-dir", required=True)
    p_dl.add_argument("--lang", default="en", help="Subtitle language code (e.g. en, id).")

    p_pa = sub.add_parser("parse", help="Parse VTT to readable transcript and/or phrase JSON.")
    p_pa.add_argument("--vtt", required=True)
    p_pa.add_argument("--out-txt", help="Readable timestamped transcript output.")
    p_pa.add_argument("--out-json", help="Phrase JSON output for render_clip.py.")
    p_pa.add_argument("--clip-start", type=float, default=0.0)
    p_pa.add_argument("--clip-end", type=float, default=1e9)
    p_pa.add_argument("--max-words", type=int, default=3)

    args = ap.parse_args()
    if args.cmd == "download":
        os.makedirs(args.out_dir, exist_ok=True)
        subprocess.run(
            [
                "yt-dlp", "--skip-download",
                "--write-auto-sub", "--write-sub",
                "--sub-lang", args.lang,
                "--sub-format", "vtt",
                "-o", os.path.join(args.out_dir, "%(id)s.%(ext)s"),
                args.url,
            ],
            check=True,
        )
        print(f"OK: VTT downloaded to {args.out_dir}")
    elif args.cmd == "parse":
        words = parse_vtt_words(args.vtt)
        print(f"Parsed {len(words)} words from {args.vtt}")
        if args.out_txt:
            write_readable_transcript(words, args.out_txt)
            print(f"OK transcript: {args.out_txt}")
        if args.out_json:
            phrases = group_phrases(words, args.clip_start, args.clip_end, args.max_words)
            os.makedirs(os.path.dirname(os.path.abspath(args.out_json)), exist_ok=True)
            with open(args.out_json, "w", encoding="utf-8") as f:
                json.dump(phrases, f, ensure_ascii=False, indent=2)
            print(f"OK phrases ({len(phrases)}): {args.out_json}")


if __name__ == "__main__":
    main()
