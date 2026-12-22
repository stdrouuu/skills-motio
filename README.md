<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./resources/brand/motio-logo-dark.png">
    <source media="(prefers-color-scheme: light)" srcset="./resources/brand/motio-logo-light.png">
    <img alt="motio" src="./resources/brand/motio-logo-dark.png" width="520">
  </picture>
</p>

<h3 align="center">Universal HD Vertical Clipping & Aesthetic Velocity Edit Agent Skill</h3>

<p align="center">
  Produce crisp <strong>1080×1920</strong> vertical clips (<strong>30fps</strong> clipping templates) and music-synced <strong>60fps</strong> aesthetic velocity edits (TikTok, Reels, YouTube Shorts) from any VOD, livestream, podcast, fancam, or video — with built-in <strong>Motion Klip</strong> Discord campaign auto-detection.
</p>

---

## Vertical Clipping System (8-Frame Spec: 7 Clip Styles + Safe Zone)

![motio — 7 Vertical Clip Styles + Safe Zone Spec](./resources/visual/master-board-7-styles.png)

## Edit Styles System (Expandable — Style 01 Live)

![motio — Edit Styles + Motion Spec](./resources/visual/master-board-edit-styles.png)

> Designed as an expandable numbered system (`01`, `02`, `03`, ...) alongside the 8-frame clipping layout system — currently shipping **Style `01`: Soft Dreamy Velocity** (`60fps` bidirectional DIS optical flow slow-mo, RSMB shutter blur, radial ripple warp, continuous fractional HDR hexagonal camera lens blur, alternating smooth zoom/glide camera graphs, Polaroid scrapbook pops, mid-beat B&W snap, and Pro-Mist dreamy grading).

## Features
- **Universal Clipping + Grill-Me Intake:** Works for any creator, personal channel, client, or agency. Starts every batch with a quick multiple-choice intake (source, watermark: none/local/Drive/Discord, hook style, voiceover, SFX, visual pop-ups).
- **Motion Klip Auto-Context:** Mentioning Motion Klip automatically triggers Windows UIA Discord Desktop inspection to verify up-to-date campaign rules, official watermark PNG, allowed source channels, and mandatory hashtag order.
- **7 Proven TikTok FYP Clipping Layouts (+ Safe Zone Map):** `01_story_card`, `02_letterbox`, `03_split_game_cam`, `04_header_band`, `05_native_tiktok`, `06_classic_meme`, `07_deadpan_quote` (using native `TikTokSans-VF` & `Anton` fonts inside verified Safe Zones).
- **Expandable `60fps` Edit Styles System (Style `01`: Soft Dreamy Velocity):** Full-screen beat-synced aesthetic/K-pop/highlight edit engine (`scripts/render_dreamy_velocity.py` + `scripts/analyze_beats.py`) featuring `C²` velvet optical-flow slow-mo (`0.30×` bidirectional DIS flow + 3-tap RSMB shutter), alternating smooth zoom/pan/tilt camera graphs, radial ripple + 6-blade HDR hexagonal camera lens blur, dark-dip -> filmic flash, tilted Polaroid scrapbook accents, mid-beat B&W snap, and Pro-Mist dreamy grading.
- **Spoiler-Free Moving B-Roll Hooks + TikTok Voiceover (`en_us_001` / `id_001`):** Muted greyscale B-roll from a non-spoiler timestamp during 1:1 synced hook voiceover, snapping cleanly into full-color unbroken scenes.
- **Uncropped Gameplay + Facecam & Solid/Blur Backgrounds:** Automatically keeps 16:9 gameplay 100% uncropped (`game_crop`, full `1080×608` width so minimap/HUD never get cut) and stacks crisp upscaled facecams (`cam_crop`) across all 7 styles, with switchable `bg_mode` (`"solid"` black or `"blur"` ambient blurred video margins) and `hide_hook_after`.
- **High-Surprise Arcs & Rule-Gated Absurd Concepts:** Prioritizes tight `18–35s` plot-twist / instant-karma / clutch moments and supports absurd anti-mainstream creative edits whenever campaign rules allow.
- **Authentic Reaction Memes & Comedic Multi-Beat SFX:** Ships curated Indonesian reaction memes (`resources/memes/`) plus layered `sfx_events` (transition swoosh + punchline micro-beats + abrupt `"GET OU—"` cutoff) instead of forcing generic AI pop-ups.
- **Strict HD Output & Mandatory QC:** Enforces `>= 1080p` sources, Lanczos scaling, subtle upscale sharpening, H.264 High@4.2 `CRF 17`, plus automated `ffprobe` + `volumedetect` + 3-column visual contact sheet QC.
- **Token-Efficient Chat Mode:** Keeps chat responses concise and action-first without compromising render or editorial quality.

---

## Prerequisites
- **Python 3.10+** (`pip install -r requirements.txt`)
- **`ffmpeg`** & **`ffprobe`** on `PATH`
- **`yt-dlp`** on `PATH`
- *(Optional, Windows)* Discord Desktop for Motion Klip campaign rules audit

## Installation

### Antigravity / Global Skills
Clone into your global skills directory (or link via symlink/junction):
```bash
git clone https://github.com/stdrouuu/skills-motio.git ~/.gemini/config/skills/motio
pip install -r ~/.gemini/config/skills/motio/requirements.txt
```

### `skills` CLI (Codex / Claude Code / Agent Skills)
```bash
npx skills add stdrouuu/skills-motio
```

## Quick Usage
Invoke `/motio` in your AI coding agent:
- `/motio clip 5 funny moments from this VOD: https://www.youtube.com/watch?v=...`
- `/motio audit active Motion Klip campaigns in Discord and produce 5 clips`

Or run the bundled helper scripts directly:
```bash
# 1. Download & parse YouTube VTT transcript
python scripts/vtt_to_subs.py download --url "https://www.youtube.com/watch?v=VIDEO_ID" --out-dir ./work --lang en
python scripts/vtt_to_subs.py parse --vtt ./work/VIDEO_ID.en.vtt --out-txt ./work/transcript.txt

# 2. Generate genuine TikTok TTS voiceover (e.g. en_us_001 or id_001)
python scripts/tiktok_tts.py --text "Exact 1:1 hook text matching the screen!" --voice en_us_001 --out ./work/clip1_hook.mp3

# 3. Render HD 1080x1920 batch from JSON config (see examples/batch_config.example.json)
python scripts/render_clip.py --config ./examples/batch_config.example.json

# 4. Run HD visual + audio QC
python scripts/qc_clips.py --dir ./final-videos --out-sheet ./work/qc_contact_sheet.png

# --- Edit Style 01: Soft Dreamy Velocity (60fps) ---
# 1. Analyze exact beat drop timestamps of your track
python scripts/analyze_beats.py --audio ./work/track.wav --start 0 --end 15

# 2. Render 1080x1920 60fps CRF 17 dreamy velocity edit (see examples/dreamy_velocity.example.json)
python scripts/render_dreamy_velocity.py --config ./examples/dreamy_velocity.example.json
```

## Repository Structure
```text
skills-motio/
├── SKILL.md                           # Main agent skill instructions (/motio)
├── scripts/
│   ├── tiktok_tts.py                  # TikTok TTS generator (en_us_001 / id_001)
│   ├── vtt_to_subs.py                 # YouTube VTT downloader & phrase parser
│   ├── render_clip.py                 # HD CRF 17 7-style FFmpeg + Pillow clip renderer (30fps)
│   ├── analyze_beats.py               # Spectral-flux beat & RMS drop analyzer
│   ├── render_dreamy_velocity.py      # Edit Style 01: 60fps DIS optical-flow dreamy velocity renderer
│   └── qc_clips.py                    # Bitrate, audio loudness & visual QC sheet
├── references/
│   ├── 7-styles-guide.md              # 7 clipping layouts, Safe Zone & pop-up specs
│   ├── edit-styles-guide.md           # Expandable Edit Styles specs (Style 01: Soft Dreamy Velocity)
│   └── discord-uia-workflow.md        # Windows UIA Discord Desktop audit guide
├── resources/
│   ├── brand/                         # motio logos, icon mark, geometry, brand sheet
│   ├── fonts/                         # TikTokSans-VF.ttf, Anton-Regular.ttf
│   ├── memes/                         # Starter authentic reaction memes
│   ├── sfx/                           # 21 curated meme SFX (incl. get_out.mp3)
│   └── visual/                        # master-board-7-styles.png, master-board-edit-styles.png, safe-zone-map.png
├── examples/
│   ├── batch_config.example.json      # Example 7-style clipping batch config
│   └── dreamy_velocity.example.json   # Example Edit Style 01 (60fps velocity) config
├── requirements.txt
└── LICENSE
```

## License
MIT © [stdrouuu](https://github.com/stdrouuu)
