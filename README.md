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

## Vertical Clipping System (11-Frame Spec: 01–07 General + 08–10 K-POP + Safe Zone)

![motio — 10 Vertical Clip Styles + Safe Zone Spec](./resources/visual/master-board-7-styles.png)

## Edit Styles System (Expandable — Styles 01 & 02 Live)

![motio — Edit Styles + Motion Spec](./resources/visual/master-board-edit-styles.png)

> Designed as an expandable numbered system (`01`, `02`, `03`, ...) alongside the 8-frame clipping layout system — currently shipping **Style `01`: Soft Dreamy Velocity** (full-bleed `9:16` `60fps`) and **Style `02`: Dreamy Square AE Speed-Graph** (`1080×1080` square inside pure black `9:16` `60fps` with true 85%-ease AE speed graphs `3.2× -> 0.22× -> 2.55×`, 7-tap optical-flow RSMB Pro, true 2-clip seamless whip-pans, 9-tap radial/spin blur, double-exposure `ghost_morph`, pastel chromatic prism, HDR hex lens blur, square Polaroid pops, and extra-dreamy Pro-Mist grading).

## Features
- **Universal Clipping + Grill-Me Intake:** Works for any creator, personal channel, client, or agency. Starts every batch with a quick multiple-choice intake (source, watermark: none/local/Drive/Discord, hook style, voiceover, SFX, visual pop-ups).
- **Motion Klip Auto-Context:** Mentioning Motion Klip automatically triggers Windows UIA Discord Desktop inspection to verify up-to-date campaign rules, official watermark PNG, allowed source channels, and mandatory hashtag order.
- **10 Proven TikTok FYP Clipping Layouts (+ Safe Zone Map):** General (`01_story_card`, `02_letterbox`, `03_split_game_cam`, `04_header_band`, `05_native_tiktok`, `06_classic_meme`, `07_deadpan_quote`) + dedicated **K-POP** frames (`08_square_quote` 1:1 square on black + `TikTok Sans`, `09_cinema_letterbox` 16:9 widescreen on black + lower-in-frame `TikTok Sans`, `10_fullbleed_caption` full 9:16 + `Poppins Bold` soft-shadow caption), using verified `Montserrat`, `Anton`, `Plus Jakarta Sans`, `TikTok Sans`, and `Poppins` fonts inside Safe Zones.
- **Expandable `60fps` Edit Styles System (`01` & `02`):**
  - **Style `01` — Soft Dreamy Velocity** (`scripts/render_dreamy_velocity.py`): Full-bleed `9:16` `60fps` `C²` velvet optical-flow slow-mo (`0.30×`), alternating smooth zoom/pan/tilt, radial ripple + 6-blade HDR hexagonal camera lens blur, Polaroid scrapbook pops, mid-beat B&W snap, and Pro-Mist dreamy grading.
  - **Style `02` — Dreamy Square AE Speed-Graph** (`scripts/render_dreamy_square_ae.py`): `1080×1080` square framed in pure black `9:16` (`Y: 310–1390`, clean bottom watermark gap) with true 85%-ease AE Speed Graphs (`3.20× -> 0.22× -> 2.55×`), 7-tap motion-vector RSMB Pro along live DIS optical flow, 2-clip seamless whip-pans (`108px` blur), 9-tap radial+spin blur, `0.28s` `ghost_morph`, pastel RGB prism, square Polaroid pops, extra-dreamy Pro-Mist grading, and `±5ms` BPM/kick-onset beat lock (`scripts/analyze_beats.py`).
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

# --- Edit Styles 01 & 02 (60fps Aesthetic Velocity) ---
# 1. Lock exact +-5ms BPM & kick-onset beat grid of your track
python scripts/analyze_beats.py --audio ./work/track.wav --start 0 --end 15

# 2a. Render Edit Style 01: Full-bleed Soft Dreamy Velocity (see examples/dreamy_velocity.example.json)
python scripts/render_dreamy_velocity.py --config ./examples/dreamy_velocity.example.json

# 2b. Render Edit Style 02: Dreamy Square AE Speed-Graph + 7-Tap RSMB (see examples/dreamy_square_ae.example.json)
python scripts/render_dreamy_square_ae.py --config ./examples/dreamy_square_ae.example.json
```

## Repository Structure
```text
skills-motio/
├── SKILL.md                           # Main agent skill instructions (/motio)
├── scripts/
│   ├── tiktok_tts.py                  # TikTok TTS generator (en_us_001 / id_001)
│   ├── vtt_to_subs.py                 # YouTube VTT downloader & phrase parser
│   ├── render_clip.py                 # HD CRF 17 10-style FFmpeg + Pillow clip renderer (30fps)
│   ├── analyze_beats.py               # Precision +-5ms BPM/kick-onset & spectral-flux beat analyzer
│   ├── render_dreamy_velocity.py      # Edit Style 01: 60fps full-bleed Soft Dreamy Velocity renderer
│   ├── render_dreamy_square_ae.py     # Edit Style 02: 60fps Square AE Speed-Graph + 7-tap RSMB renderer
│   └── qc_clips.py                    # Bitrate, audio loudness & visual QC sheet
├── references/
│   ├── 7-styles-guide.md              # 10 clipping layouts, Safe Zone & pop-up specs
│   ├── edit-styles-guide.md           # Expandable Edit Styles specs (Styles 01 & 02)
│   └── discord-uia-workflow.md        # Windows UIA Discord Desktop audit guide
├── resources/
│   ├── brand/                         # motio logos, icon mark, geometry, brand sheet
│   ├── fonts/                         # Montserrat, Anton, PlusJakartaSans, TikTokSans-VF, Poppins-Bold
│   ├── memes/                         # Starter authentic reaction memes
│   ├── sfx/                           # 21 curated meme SFX (incl. get_out.mp3)
│   └── visual/                        # master-board-7-styles.png, master-board-edit-styles.png, safe-zone-map.png
├── examples/
│   ├── batch_config.example.json      # Example 7-style clipping batch config
│   ├── dreamy_velocity.example.json   # Example Edit Style 01 (full 9:16 60fps) config
│   └── dreamy_square_ae.example.json  # Example Edit Style 02 (1:1 Square AE 60fps) config
├── requirements.txt
└── LICENSE
```

## License
MIT © [stdrouuu](https://github.com/stdrouuu)
