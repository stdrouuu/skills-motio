---
name: motio
description: >-
  Universal HD vertical clipping & aesthetic velocity-edit workflow (TikTok/Reels/Shorts)
  for any creator, VOD, podcast, K-pop/fan-edit, personal channel, agency, or Motion Klip
  campaign. Ships 11 vertical clipping frames (10 proven clip styles + Safe Zone spec at 30fps)
  and an expandable Edit Styles system (Style 01: Soft Dreamy Velocity full-bleed 9:16;
  Style 02: Dreamy Square AE Speed-Graph 1:1 in black 9:16 with 85%-ease fast-slow graphs,
  7-tap optical-flow RSMB Pro, 2-clip seamless whip-pans, 9-tap radial/spin blur, ghost_morph,
  chromatic prism, HDR hex lens blur, Polaroid pops, and extra-dreamy Pro-Mist grading at 60fps).
  Auto-activates Motion Klip Discord campaign audit whenever Motion Klip is mentioned.
  Enforces strict HD 1080x1920 CRF 17 rendering, mandatory visual/audio QC, and concise
  token-saving chat responses without sacrificing final output quality. Use whenever the
  user invokes /motio or asks to clip or edit vertical videos.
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

1. **Project mode & source video:**
   - `(Recommended) Clipping Mode — 10 Vertical Clip Styles (01–07 General + 08–10 K-POP) + Safe Zone (30fps)`
   - `Edit Style Mode — Style 01: Soft Dreamy Velocity (full 9:16 60fps) or Style 02: Dreamy Square AE Speed-Graph (1:1 in black 9:16 60fps with 7-tap Flow-RSMB & 2-clip AE whip-pans)`
   - `Motion Klip campaign (auto-check rules, official watermark & hashtags in Discord — supports both Clipping & Edit Style modes)`
   - `Audit Discord Motion Klip first to find promising campaigns`
2. **Watermark / Logo:**
   - `(Recommended) No watermark (clean)` *(switch recommendation to Discord automatically if the user mentions Motion Klip)*
   - `Auto-fetch from Motion Klip Discord (#bahan-dan-rules campaign channel)`
   - `Load from Google Drive link or local file`
3. **Hook Style & Voiceover:**
   - `(Recommended) Spoiler-free moving B-roll (muted + greyscale) + 1:1 TikTok voiceover (id_001 / en_us_001)`
   - `Spoiler-free moving B-roll (muted + greyscale) without hook voiceover`
   - `Direct start into main scene (no hook intro)`
4. **Background Style & SFX / Reaction Memes:**
   - `(Recommended) Ambient blurred video background ("blur") or solid black ("solid") + comedic multi-beat SFX + abrupt "GET OU—" outro + contextual authentic reaction memes`
   - `Solid black background ("solid") + comedic multi-beat SFX + abrupt "GET OU—" outro (no pop-ups)`
   - `Minimal (solid black background, no extra SFX, no pop-ups)`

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
2. **High-Surprise Timestamp Selection (Anti-Boring Rule):**
   - Hunt explicitly for **Element of Surprise / Plot Twist / Instant Karma / Clutch / Absurd Escalation** arcs (`18–35s` tight continuous pacing; reject flat farming or slow talking stretches with dead air, and **never jump-cut mid-scene in a way that breaks context**).
   - **Absurd / Anti-Mainstream Source Ideas (Rule-Gated):** When the project or campaign allows creative/non-VOD concepts (e.g., rapid-fire 20s absurd listicles or surreal visual gags), pitch or source absurd, high-escalation ideas — **ALWAYS verify campaign rules first** (never use non-VOD/absurd edits on pure-livestream or mandatory-gameplay campaigns).
3. **Strict HD Download Standard (Mandatory):**
   - Pull **`>= 1080p`** streams only (never 360p/480p; notify the user if the VOD tops out at 720p).
   - Resolve direct stream URLs first, then seek and cut cleanly with FFmpeg (avoids 403 errors and slow AV1 re-encodes from `--download-sections`):
     ```powershell
     yt-dlp -f "bestvideo[height>=1080][ext=mp4]+bestaudio[ext=m4a]/bestvideo[height>=1080]+bestaudio/best" -g "<VIDEO_URL>"
     ffmpeg -y -ss <start> -t <dur> -i "<video_url>" -ss <start> -t <dur> -i "<audio_url>" -c:v libx264 -preset veryfast -crf 15 -pix_fmt yuv420p -c:a aac -b:a 192k "<raw_clip.mp4>"
     ```
   - Capture an extra `10–15s` outside the main scene to serve as **spoiler-free B-roll hook footage**.

---

## Phase 2 — Editorial Rules, Uncropped Gameplay + Facecam, Authentic Memes & Comedic SFX

Reference [7-styles-guide.md](./references/7-styles-guide.md), [master-board-7-styles.png](./resources/visual/master-board-7-styles.png), and [safe-zone-map.png](./resources/visual/safe-zone-map.png).

1. **Uncropped Gameplay + Facecam & Clean Hook Lifecycle:**
   - **Never crop gameplay horizontally:** If the source has gameplay (MLBB/MOBA/FPS/action), pass `game_crop` (full width `iw`) so `render_clip.py` keeps the entire 16:9 gameplay (`1080×608`) uncropped (minimap, lanes, skills, scoreboard 100% intact).
   - **Always include facecam when present:** Pass `cam_crop` so the creator's reaction is stacked cleanly beneath the uncropped gameplay.
   - **Background Style (`bg_mode`):** Choose `"solid"` (clean solid dark/black bars) or `"blur"` (soft ambient blurred live video filling top/bottom margins behind uncropped gameplay + facecam) globally in `defaults` or per clip.
   - **Hide hook text after hook ends:** Set `"hide_hook_after": true` on overlay/native/story/quote styles so hook text vanishes cleanly once the main scene starts.
2. **Strict Anti-Spoiler Rule:**
   - If a clip relies on a *twist or reveal* (e.g., instant karma, unexpected blunder, rank reveal, punchline), **never spoil it** in the hook text, hook voiceover, post caption, or B-roll footage.
   - Always extract and visually inspect candidate B-roll & scene frames with `read_file` before rendering.
3. **1:1 Hook Sync & Muted Live Audio:** When TikTok voiceover is enabled, on-screen hook text and spoken TTS must match **1:1 word-for-word**. Mute live stream audio completely during the hook; start live audio cleanly when the main scene begins.
4. **Dynamic Word-by-Word Yellow Karaoke Subtitles & Typography System (Mandatory):**
   - **Active Word Highlight & Font System:** Subtitles use **`Montserrat Black` (`900`, ALL CAPS, `#FFE01E` active yellow + `#FFFFFF` inactive + `9px` black stroke)** across Styles `01`–`05` & `07`, **`Plus Jakarta Sans ExtraBold`** sentence-case directly below the 16:9 video in Style `06`, **`TikTok Sans SemiBold` (`wdth=100, wght=600`, `3px` black outline + subtle shadow)** in dedicated K-Pop Styles `08_square_quote` (`[K-POP]` 1:1 square on pure black) & `09_cinema_letterbox` (`[K-POP]` 16:9 widescreen on pure black), and **`Poppins Bold` (`700`, soft dark Gaussian drop shadow, no heavy stroke)** in dedicated K-Pop Style `10_fullbleed_caption` (`[K-POP]` full-bleed 9:16). Hook fonts match the reference system: `Montserrat Black` ALL CAPS for Style `01` Story Card, `Anton` for Style `02`, centered white-with-black-stroke `Plus Jakarta Sans Bold` for Style `04` Header Band, `Montserrat ExtraBold` for Style `05` Native Vertical boxes, centered pure-black `Plus Jakarta Sans ExtraBold` over 16:9 video for Style `06`, `TikTok Sans SemiBold` (`600`) for K-Pop Styles `08`–`09`, and `Poppins Bold` for K-Pop Style `10`.
   - **Exact Timing:** Word-by-word karaoke timing (`{"s", "e", "w"}` per word, 2–3 words per phrase) synced tightly to speech (never appearing early, never lingering late).
   - **No Lebay Punctuation:** Strip excessive/dramatic punctuation (`!`, `..`, `...`, `?!`, `??`, trailing commas/periods) — keep words clean and natural (only keep a single `?` on genuine questions).
   - **Strict Context & Audio Verification (Zero ASR Slop):** NEVER blindly trust raw YouTube auto-VTT. Always inspect the parsed `*_subs.json` and, whenever audio has music, overlap, slang, creator names, or game/hero names (e.g. `Chou` misheard as `cow`, `Beatrix` as `beat`, `Halim` as `Alim`), listen to the clip's WAV audio via `read_file` and correct every misheard word and timestamp before rendering.
5. **Contextual Authentic Reaction Memes (Use Sparingly — Avoid Generic AI Art):**
   - **Never slap pop-ups onto clips arbitrarily** — only add one when a specific comedic beat genuinely benefits from a reaction meme or context image.
   - **Prefer authentic internet reaction memes over AI generation:** use bundled starter memes in `resources/memes/` (`lu_asik_bang.png`, `pura_pura_gak_liat.jpg`, `kalo_gw_malu_tuh.png`) or search clean unwatermarked real reaction memes/photos via `search_web` matching the exact joke, and **verify visually with `read_file`**.
   - Only fall back to `image-generator` when an explicit absurd custom mashup cannot exist as a real photo or internet meme.
   - Pass them in the clip's `popups` array (`mode: "card"` or `"cutaway"` + optional `sfx: "pop.mp3"`, short `1.5–2.5s` display right on cue).
6. **Comedic Multi-Beat Sound Design (`sfx_events`):**
   - Don't stop at a single lonely SFX — build lively comedic rhythm with **3–5 precision SFX beats** via `sfx_events`:
     - Hook-to-scene snap: `["whoosh.mp3", "hook_end", 0.55, 0.27]`
     - Escalation / twist / punchline micro-beats synced to exact audio cues (`scratch.mp3`, `vine_boom.mp3`, `huh.mp3`, `bruh.mp3`, `oof.mp3`, `boowomp.mp3`, `anime_wow.mp3`, `wait_a_min.mp3`, `xp_error.mp3`, `rizz.mp3`, `faah.mp3`, `ding.mp3`)
     - Abrupt `"GET OU—"` comedic cutoff (`"use_getout": true`).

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
   - **Subtle Compliant Watermark Defaults:** For Motion Klip / campaign clips, `render_clip.py` automatically renders the watermark smaller (`"wm_scale": 0.68`) and softer (`"wm_opacity": 0.48`) centered strictly inside the official Safe Zone (`Y: 1449–1617` — NEVER pushed to the top/bottom edges and NEVER covered by subtitles, headers, or pop-ups) so it stays discreet for organic viewers while remaining 100% compliant for claim verification.
   - The engine automatically applies **Lanczos scaling**, subtle **`unsharp`** on cropped/upscaled facecam & gameplay panes, and exports **H.264 High@4.2 `CRF 17` `1080×1920` 30fps**.
   - Example gaming + blur/solid background + multi-SFX + authentic reaction meme config snippet:
     ```json
     "bg_mode": "blur",
     "game_crop": "iw:ih*0.80:0:0",
     "cam_crop": "iw*0.23:ih*0.23:0:ih*0.77",
     "hide_hook_after": true,
     "sfx_events": [
       ["whoosh.mp3", "hook_end", 0.55, 0.27],
       ["scratch.mp3", 9.6, 0.55, 0.60],
       ["vine_boom.mp3", 14.0, 0.52, 0.90]
     ],
     "popups": [
       {"image": "pura_pura_gak_liat.jpg", "scene_t": 14.0, "duration": 2.0, "mode": "card", "sfx": "pop.mp3"}
     ]
     ```
   ```powershell
   python "<skill_dir>\scripts\render_clip.py" --config "<work_dir>\batch_config.json"
   ```

### FFmpeg Pitfall Guards
- Never use `overlay=...:shortest=1` on 1-frame PNG inputs (produces a 1-frame video); always use `eof_action=repeat` + explicit `-t`.
- FFmpeg's `hue` filter does not support `eval=frame`; use `hue=s=0` on the B-roll stream or `hue=s=0:enable='lt(t,<dur>)'`.

---

## Edit Styles Mode (`1080×1920 · 60 FPS` — Music-Synced Aesthetic & Velocity Edits)

Reference [edit-styles-guide.md](./references/edit-styles-guide.md) and [master-board-edit-styles.png](./resources/visual/master-board-edit-styles.png). Use this mode instead of the 7-style clipping template whenever the user wants a **full-screen aesthetic / K-pop / highlight / velocity fan-edit** synced to music.

### Style `01` — Soft Dreamy Velocity (`01_soft_dreamy_velocity`)
1. **Analyze Music Beat Map** via [analyze_beats.py](./scripts/analyze_beats.py):
   ```powershell
   python "<skill_dir>\scripts\analyze_beats.py" --audio "<track.wav_or_mp4>" --start <s0> --end <s1>
   ```
2. **Source HD `>= 1080p` Footage (Prefer Native `60fps` Vertical Fancams / Close-ups):**
   - Inspect candidate frames visually with `read_file` before writing the segment timeline (verify clean close-up faces, zero obstructions, correct member/subject on every cut).
   - Use `"framing": "full"` (`zoom: 1.25–1.52`) for portrait close-ups and `"framing": "framed_dream"` (`1040×586` uncropped over blurred ambient live backdrop) for wide group shots.
3. **Render with [render_dreamy_velocity.py](./scripts/render_dreamy_velocity.py)** (see [dreamy_velocity.example.json](./examples/dreamy_velocity.example.json)):
   - **Optical Flow + Velvet Velocity:** `C²` raised-cosine curve (`1.18×` entry -> `0.30×` liquid slow-mo -> `1.02×` exit) via temporally-smoothed bidirectional OpenCV DIS Optical Flow (`450×800`) + 3-tap RSMB shutter blur (`src_span ≈ 0.45–0.58 × seg_dur`).
   - **Camera & Real Optical Transitions:** Alternating Zoom-In/Zoom-Out (`0.93 <-> 1.25`) + smooth directional glide & tilt + radial zoom blur + **Radial Ripple Warp** + **Continuous Fractional HDR Hexagonal Camera Lens Blur** (NEVER paste fake drawn bubble stickers!) + dark-dip -> filmic highlight-knee bright flash.
   - **Tasteful Accents:** `1–2` quick tilted **Polaroid Scrapbook** pops (`"scrapbook": true`) on double-beat bounces + mid-beat **B&W `1.10×` snap pop** (`"bw_pop": [t0, t1]`).
   - **Grading & Watermark:** Soft Dreamy Pro-Mist / Orton CC (lifted blacks, cool pastel shadows, warm pearl skin) + optional `watermark_png` (`null` for clean edits or verified `1080×1920` campaign PNG).
   ```powershell
   python "<skill_dir>\scripts\render_dreamy_velocity.py" --config "<work_dir>\edit_config.json"
   ```
### Style `02` — Dreamy Square AE Speed-Graph (`02_dreamy_square_ae`)
1. **Lock Exact `±5ms` Kick/Drum Beat Grid** via [analyze_beats.py](./scripts/analyze_beats.py) (default BPM-lock mode):
   ```powershell
   python "<skill_dir>\scripts\analyze_beats.py" --audio "<track.wav_or_mp4>" --start <s0> --end <s1>
   ```
   - Mix **2-beat lush phrases (`~0.95–1.15s`)** with **1-beat snappy hits (`~0.47–0.58s`)** locked to the song's strongest kick/bass drops so the fast-into-slow AE speed graph breathes naturally (never cut mechanically on every single beat).
2. **Render with [render_dreamy_square_ae.py](./scripts/render_dreamy_square_ae.py)** (see [dreamy_square_ae.example.json](./examples/dreamy_square_ae.example.json)):
   - **Square `1080×1080` in Pure Black `9:16` (`Y: 310–1390`):** Leaves a clean `~35px` black breathing gap directly above the optional bottom Safe Zone watermark (`Y: 1425–1570`). Use `"framing": "wide_group"` for uncropped wide group shots.
   - **True AE Speed Graph + 7-Tap Flow-RSMB Pro:** Velocity melts smoothly from `3.20×` fast burst -> `0.22×` liquid DIS optical-flow slow-mo -> `2.55×` fast exit (`src_span ≈ 0.92–0.94 × seg_dur`), with 7-tap motion-vector RSMB smearing along live optical flow vectors.
   - **Creative Seamless Transitions:** True 2-clip beat-centered Whip-Pans (`whip_right/left/up/down`, `0.30s` sweep, up to `108px` directional blur — zero mirror-twin seams), momentum-matched `zoom_in_through` / `zoom_out_through` & `spin_whip` (9-tap radial+rotational blur + 5-frame cross-tail), `0.28s` double-exposure `ghost_morph`, subtle radial chromatic prism, HDR hex lens blur (`24–28px`), radial ripple, and tilted square Polaroid pops (`"scrapbook": true` on `>= 0.72s` close-ups only).
   - **Extra-Dreamy Pro-Mist Grading:** Lifted pastel blacks (`0.042`), `contrast: 0.945`, `glow_strength: 0.30`, `soft_bloom: 0.135`.
   ```powershell
   python "<skill_dir>\scripts\render_dreamy_square_ae.py" --config "<work_dir>\style02_config.json"
   ```
3. **Iterate 1 Prototype First (Mandatory for New Styles/Songs):** Render 1 prototype edit, verify motion/blur/beat lock/member accuracy visually, then batch-render remaining edits in parallel.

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
