<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./resources/brand/motio-logo-dark.png">
    <source media="(prefers-color-scheme: light)" srcset="./resources/brand/motio-logo-light.png">
    <img alt="motio" src="./resources/brand/motio-logo-dark.png" width="520">
  </picture>
</p>

<h3 align="center">Universal HD Vertical Clipping Agent Skill</h3>

<p align="center">
  Produce crisp <strong>1080×1920 30fps</strong> vertical clips (TikTok, Reels, YouTube Shorts) from any VOD, livestream, podcast, or video — with built-in <strong>Motion Klip</strong> Discord campaign auto-detection.
</p>

---

## Vertical Layout System

![motio — 7 Vertical Clip Styles + Safe Zone Spec](./resources/visual/master-board-7-styles.png)

## Features
- **Universal Clipping + Grill-Me Intake:** Works for any creator, personal channel, client, or agency. Starts every batch with a quick multiple-choice intake (source, watermark: none/local/Drive/Discord, hook style, voiceover, SFX, visual pop-ups).
- **Motion Klip Auto-Context:** Mentioning Motion Klip automatically triggers Windows UIA Discord Desktop inspection to verify up-to-date campaign rules, official watermark PNG, allowed source channels, and mandatory hashtag order.
- **7 Proven TikTok FYP Layouts:** `01_story_card`, `02_letterbox`, `03_split_game_cam`, `04_header_band`, `05_native_tiktok`, `06_classic_meme`, `07_deadpan_quote` (using native `TikTokSans-VF` & `Anton` fonts inside verified Safe Zones).
- **Spoiler-Free Moving B-Roll Hooks + TikTok Voiceover (`en_us_001` / `id_001`):** Muted greyscale B-roll from a non-spoiler timestamp during 1:1 synced hook voiceover, snapping cleanly into full-color unbroken scenes.
- **Visual Pop-ups & Meme Cutaways:** Supports timed `card` or `cutaway` image overlays (`popups` in config) so the agent can search reference photos or generate comedic visual gags to clarify or heighten jokes.
- **Strict HD Output & Mandatory QC:** Enforces `>= 1080p` sources, Lanczos scaling, subtle upscale sharpening, H.264 High@4.2 `CRF 17`, plus automated `ffprobe` + `volumedetect` + 3-column visual contact sheet QC.
- **Token-Efficient Chat Mode:** Keeps chat responses concise and action-first without compromising render or editorial quality.

---

## Brand Identity

![motio Brand Identity Sheet](./resources/brand/motio-brand-sheet.png)

| Asset | Formats | Use Case |
| :--- | :--- | :--- |
| **Primary Dark Lockup** | [`SVG`](./resources/brand/motio-logo-dark.svg) · [`PNG`](./resources/brand/motio-logo-dark.png) | Dark-mode hero banners, decks, video outros |
| **Light Mode Lockup** | [`SVG`](./resources/brand/motio-logo-light.svg) · [`PNG`](./resources/brand/motio-logo-light.png) | Light documentation, print, white headers |
| **Transparent Lockup** | [`SVG`](./resources/brand/motio-logo-transparent.svg) · [`PNG`](./resources/brand/motio-logo-transparent.png) | Video watermarks & overlays |
| **Icon Mark** | [`SVG`](./resources/brand/motio-icon.svg) · [`PNG`](./resources/brand/motio-icon.png) | App icon, favicon, GitHub avatar |
| **Geometry Blueprint** | [`SVG`](./resources/brand/motio-geometry.svg) · [`PNG`](./resources/brand/motio-geometry.png) | Construction spec (`9:16` ratio, `10.2°` lean, `25.2°` splice, `#FFD400` playhead) |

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
```

## Repository Structure
```text
skills-motio/
├── SKILL.md                           # Main agent skill instructions (/motio)
├── scripts/
│   ├── tiktok_tts.py                  # TikTok TTS generator (en_us_001 / id_001)
│   ├── vtt_to_subs.py                 # YouTube VTT downloader & phrase parser
│   ├── render_clip.py                 # HD CRF 17 7-style FFmpeg + Pillow renderer
│   └── qc_clips.py                    # Bitrate, audio loudness & visual QC sheet
├── references/
│   ├── 7-styles-guide.md              # 7 layout specs, Safe Zone & pop-up specs
│   └── discord-uia-workflow.md        # Windows UIA Discord Desktop audit guide
├── resources/
│   ├── brand/                         # motio SVG/PNG logos, icon mark, geometry, brand sheet
│   ├── fonts/                         # TikTokSans-VF.ttf, Anton-Regular.ttf
│   ├── sfx/                           # 21 curated meme SFX (incl. get_out.mp3)
│   └── visual/                        # master-board-7-styles.png, safe-zone-map.png
├── examples/
│   └── batch_config.example.json      # Example batch render config with popups
├── requirements.txt
└── LICENSE
```

## License
MIT © [stdrouuu](https://github.com/stdrouuu)
