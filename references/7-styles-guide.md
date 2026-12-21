# 7 Base Vertical Styles, Safe Zone & Visual Pop-up Spec (`/motio`)

Visual references:
- `../resources/visual/master-board-7-styles.png`
- `../resources/visual/safe-zone-map.png`

---

## 1. Safe Zone & Watermark (Optional / Project-Dependent)
- **Universal / Personal Clips:** `watermark_png` may be `null` (clean video) or point to a local/Google Drive brand logo.
- **Motion Klip Campaigns:** **ALWAYS** fetch the latest official Watermark PNG from `#📖┃<campaign>-bahan-dan-rules` in Discord and verify visually with `read_file`.
- **TikTok / Reels / Shorts Safe Zone (`1080 × 1920`):**
  - Clear of top bar UI: `Y > 160px`
  - Clear of right-side action buttons: `X < 935px` across `Y: 900–1610px`
  - Clear of bottom caption/audio bar: `Y < 1630px`
- **Watermark Placement (When Enabled):**
  - Never covered by text, pop-ups, or subtitles.
  - Default `100%` bottom position (`Y: 1449–1617px`, centered) for Styles `02`, `03`, `04`, `05`, `06`.
  - Top-center Safe Zone (`Y: 260–355px`, `80–88%` scale) for Styles `01` & `07`.
  - In Pillow, never pass the watermark itself as the mask (`ov.paste(w_s, pos, w_s)`) because it squares alpha and washes it out; paste onto an empty RGBA canvas then `Image.alpha_composite`.

---

## 2. Typography, Strict HD Standard & Visual Pop-ups
- **Fonts:** `../resources/fonts/TikTokSans-VF.ttf` (primary native feel) + `../resources/fonts/Anton-Regular.ttf` (Style `02` display headline).
- **Color Palette:** Pure neutrals (`#FFFFFF`, `#111113`, `#000000`) + max **1 accent color per clip** (`#FFD400` yellow for subtitle/display emphasis, `#D62424` red for Style `01` card highlights).
- **Strict HD Standard (No Blur):** Source stream `>= 1080p`, intermediate `CRF 15`, `flags=lanczos` scaling, subtle `unsharp=3:3:0.35:3:3:0.0` on cropped/upscaled panes, final `libx264 High@4.2 CRF 17`.
- **Visual Pop-ups / Meme Cutaways (`popups`):**
  - `mode: "card"` -> `640×400px` centered upper-mid (`Y: 620`), `24px` corner radius, crisp `6px` white border, soft drop shadow, optional mini caption pill.
  - `mode: "cutaway"` -> `960×560px` (`Y: 590`) for full-width comedic gags or context visuals.
  - Composited **below** Watermark and Subtitles so pop-ups never violate WM rules or block dialogue.

---

## 3. Summary of All 7 Base Styles (`1080 × 1920`)

| ID | Style Name | Best For | Hook Placement | Subtitle Placement | Watermark (If Used) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `01_story_card` | Viral Story Card | Big deals, stories, emotional reveals | Rounded white card bottom (`0..hook_dur`, then hides) | Center (`Y: 1170`) | Top (`Y: 355`) |
| `02_letterbox` | Letterbox Display | 16:9 studio/podcast needing giant headline | Top black bar (`Anton`, auto-fit `W-140`) | Bottom black bar (`Y: 1295`) | Bottom default |
| `03_split_game_cam` | Split Game + Cam | Gameplay (top) + facecam reaction (bottom) | Native white boxes (`Y: 220`) | Split seam (`Y: 856`) | Bottom default |
| `04_header_band` | Header Band | IRL/chat clips needing a clean 2–3 line setup | Solid white top band (`Y: 0–548`) | Lower third (`Y: 1255`) | Bottom default |
| `05_native_tiktok` | Native TikTok | Organic full-bleed IRL / vlog FYP feel | Native white boxes (`Y: 240`) | Lower third (`Y: 1255`) | Bottom default |
| `06_classic_meme` | Classic Meme Header | Fast reactions / punchy meme formats | White top band, ALL CAPS + `10px` black stroke | Lower third (`Y: 1255`) | Bottom default |
| `07_deadpan_quote` | Deadpan Center Quote | Blunders, horror, short deadpan comedy | Single lowercase quoted line (`Y: 895`) | Optional | Top (`Y: 260`) |
