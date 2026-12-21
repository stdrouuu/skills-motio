---
name: motio
description: >-
  Universal HD vertical clipping workflow (TikTok/Reels/Shorts) for any creator, VOD,
  podcast, personal channel, agency, or Motion Klip campaign. Starts with a quick
  grill-me intake (source, watermark from local/Drive/Discord/none, hook style,
  TikTok voiceover, SFX, and automatic visual pop-up/meme image cutaways searched
  or generated to clarify or heighten jokes). Auto-activates Motion Klip Discord
  campaign audit (up-to-date rules, watermark PNG, mandatory hashtags) whenever
  Motion Klip is mentioned. Enforces strict HD 1080x1920 CRF 17 rendering, mandatory
  visual/audio QC, and concise token-saving chat responses without sacrificing final
  output quality. Use whenever the user invokes /motio or asks to clip videos/VODs.
---

# Universal Vertical Clipping Workflow (`/motio`)

A universal workflow for producing vertical short-form clips (`TikTok / Reels / Shorts`) — works for **personal channels, clients, podcasts, any livestream/VOD, and Motion Klip campaigns**.

---

## Token-Efficient Chat Mode (Always On While `/motio` Is Active)

Save tokens strictly in **chat explanations**, **NEVER** cut corners on research, visual quality, or final renders:
- Lead with results or actions — no filler intros (`"Sure!"`, `"Great!"`) or closing pleasantries.
- Use short numbered lists (max 5 items); 1-line status updates while background tasks run.
- Report errors matter-of-factly: `cause -> fix`.
- Never re-paste long file contents in chat — share clickable `[file](file:///...)` links + **1 concrete next step**.

---

## Phase 0 — Quick Grill-Me Intake (Mandatory via `ask_question`)

Unless the user already specified everything in their prompt, run 1 concise `ask_question` round (max 4 questions, put the recommended option first):

1. **Project type & source video:**
   - `(Recommended) General clip / personal channel / client (provide VOD/video link or local file)`
   - `Motion Klip campaign (auto-check rules, official watermark & hashtags in Discord)`
   - `Audit Discord Motion Klip first to find promising campaigns`
2. **Watermark / Logo:**
   - `(Recommended) No watermark (clean)` *(switch recommendation to Discord automatically if the user mentions Motion Klip)*
   - `Auto-fetch from Motion Klip Discord (#bahan-dan-rules campaign channel)`
   - `Load from Google Drive link or local file`
3. **Hook Style & Voiceover:**
   - `(Recommended) Spoiler-free moving B-roll (muted + greyscale) + 1:1 TikTok voiceover (id_001 / en_us_001)`
   - `Spoiler-free moving B-roll (muted + greyscale) without hook voiceover`
   - `Direct start into main scene (no hook intro)`
4. **SFX & Visual Pop-ups / Meme Cutaways:**
   - `(Recommended) 1 subtle SFX + abrupt "GET OU—" outro + automatic Visual Pop-ups (AI searches/generates meme or context images)`
   - `1 subtle SFX + abrupt "GET OU—" outro without Visual Pop-ups`
   - `Minimal (no extra SFX and no visual pop-ups)`

### Motion Klip Auto-Detection
Whenever the user mentions **"Motion Klip"** or a Motion Klip campaign, automatically activate the Motion Klip compliance flow:
- Inspect the **Motion Klip** server in Discord Desktop via Windows PowerShell UIA ([discord-uia-workflow.md](./references/discord-uia-workflow.md)).
- Always verify `#📖┃<campaign>-bahan-dan-rules` for: **up-to-date official Watermark PNG** (inspect visually with `read_file`), **allowed source channels**, **required platforms**, **mandatory hashtag order**, and **min/max views & claim proof rules**.
- If checking remaining campaign budget/quota, delegate `https://motionklip.com/#campaign` to the `browser` subagent.

---

## Phase 1 — Hunt Viral Timestamps & Download Strict HD Sources (No Blur)

1. **Extract VTT transcript & timestamps** via [vtt_to_subs.py](./scripts/vtt_to_subs.py):
   ```powershell
   python "<skill_dir>\scripts\vtt_to_subs.py" download --url "<VIDEO_URL>" --out-dir "<work_dir>" --lang <id|en>
   python "<skill_dir>\scripts\vtt_to_subs.py" parse --vtt "<work_dir>\<ID>.<lang>.vtt" --out-txt "<work_dir>\<ID>_transcript.txt"
   ```
2. Select moments with a **complete setup -> punchline arc** (`20–55s` continuous; **never jump-cut mid-scene in a way that breaks context**).
3. **Strict HD Download Standard (Mandatory):**
   - Pull **`>= 1080p`** streams only (never 360p/480p; notify the user if the VOD tops out at 720p).
   - Resolve direct stream URLs first, then seek and cut cleanly with FFmpeg (avoids 403 errors and slow AV1 re-encodes from `--download-sections`):
     ```powershell
     yt-dlp -f "bestvideo[height>=1080][ext=mp4]+bestaudio[ext=m4a]/bestvideo[height>=1080]+bestaudio/best" -g "<VIDEO_URL>"
     ffmpeg -y -ss <start> -t <dur> -i "<video_url>" -ss <start> -t <dur> -i "<audio_url>" -c:v libx264 -preset veryfast -crf 15 -pix_fmt yuv420p -c:a aac -b:a 192k "<raw_clip.mp4>"
     ```
   - Capture an extra `10–15s` outside the main scene to serve as **spoiler-free B-roll hook footage**.

---

## Phase 2 — Editorial Rules, Anti-Spoiler & Visual Pop-ups / Meme Cutaways

Reference [7-styles-guide.md](./references/7-styles-guide.md), [master-board-7-styles.png](./resources/visual/master-board-7-styles.png), and [safe-zone-map.png](./resources/visual/safe-zone-map.png).

1. **Strict Anti-Spoiler Rule:**
   - If a clip relies on a *twist or reveal* (e.g., unexpected guest, rank reveal, punchline), **never spoil it** in the hook text, hook voiceover, post caption, or B-roll footage.
   - Always extract and visually inspect candidate B-roll frames with `read_file` before rendering.
2. **1:1 Hook Sync & Muted Live Audio:** When TikTok voiceover is enabled, on-screen hook text and spoken TTS must match **1:1 word-for-word**. Mute live stream audio completely during the hook; start live audio cleanly when the main scene begins.
3. **Visual Pop-ups / Meme Cutaways (When Enabled):**
   - Scan the transcript for moments where an image **clarifies context** (people, items, news, charts, products) or **heightens comedy** (e.g., streamer reads chat *"who wins, Marquez or Doom?"* -> pop up an image of Marc Marquez racing Doctor Doom).
   - **Sourcing crisp HD visuals:**
     - **Real photos / context references:** search via `search_web`, download clean unwatermarked HD images, and **verify visually with `read_file`**.
     - **Comedic mashups / absurd visual gags** (e.g., Marquez racing Doom): delegate to `image-generator` (Nano Banana) for a sharp HD image, or composite 2 verified photos cleanly in Pillow, then inspect with `read_file`.
   - Pass them in the clip's `popups` array (`mode: "card"` for floating PiP card or `"cutaway"` for full video-window cutaway + optional `sfx: "pop.mp3"`, short `1.8–2.8s` display right on cue).

---

## Phase 3 — Render HD `1080×1920` (`CRF 17` + Lanczos)

1. **Generate Hook Voiceover** (when enabled) via [tiktok_tts.py](./scripts/tiktok_tts.py):
   ```powershell
   python "<skill_dir>\scripts\tiktok_tts.py" --text "<exact 1:1 hook text>" --voice id_001 --out "<work_dir>\clip1_hook.mp3"
   ```
2. **Parse Clip Subtitles JSON** via [vtt_to_subs.py](./scripts/vtt_to_subs.py):
   ```powershell
   python "<skill_dir>\scripts\vtt_to_subs.py" parse --vtt "<work_dir>\<ID>.<lang>.vtt" --out-json "<work_dir>\clip1_subs.json" --clip-start <raw_s> --clip-end <raw_e>
   ```
3. **Render with [render_clip.py](./scripts/render_clip.py)** using `batch_config.json`:
   - Set `watermark_png` to `null` (or omit) when no watermark is needed; supply the verified PNG path for campaign/brand clips.
   - The engine automatically applies **Lanczos scaling**, subtle **`unsharp`** on cropped/upscaled facecam & gameplay panes, and exports **H.264 High@4.2 `CRF 17` `1080×1920` 30fps**.
   - Example `popups` entry inside a clip config:
     ```json
     "popups": [
       {"image": "C:\\path\\marquez_vs_doom.png", "scene_t": 11.5, "duration": 2.3, "mode": "card", "sfx": "pop.mp3", "caption": "Marquez vs Doom"}
     ]
     ```
   ```powershell
   python "<skill_dir>\scripts\render_clip.py" --config "<work_dir>\batch_config.json"
   ```

### FFmpeg Pitfall Guards
- Never use `overlay=...:shortest=1` on 1-frame PNG inputs (produces a 1-frame video); always use `eof_action=repeat` + explicit `-t`.
- FFmpeg's `hue` filter does not support `eval=frame`; use `hue=s=0` on the B-roll stream or `hue=s=0:enable='lt(t,<dur>)'`.

---

## Phase 4 — Mandatory Visual/Audio QC & Ready-to-Paste Captions

1. Run [qc_clips.py](./scripts/qc_clips.py) on the output directory:
   ```powershell
   python "<skill_dir>\scripts\qc_clips.py" --dir "<out_dir>" --out-sheet "<work_dir>\qc_contact_sheet.png"
   ```
2. **Always inspect `qc_contact_sheet.png` with `read_file`** (plus 1 frame at any popup timestamp if `popups` were used):
   - Confirm `1080×1920`, `30 fps`, full frame count, crisp HD bitrate (no blur), and clean audio loudness (`max <= -0.5 dB`).
   - Confirm zero clipped headlines, spoiler-free moving B-roll, clean Safe Zone pop-ups, and unobstructed watermark (if enabled).
   - Fix and re-render any clip with visual/text flaws before delivering.
3. Save `CAPTION-SIAP-PASTE.md` (or `CAPTIONS.md`) in the output folder with spoiler-free captions and mandatory hashtag order (for Motion Klip or client campaigns).
