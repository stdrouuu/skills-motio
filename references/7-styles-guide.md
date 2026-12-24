# 10 Base Vertical Styles, Safe Zone & Visual Pop-up Spec (`/motio`)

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
- **Watermark Placement (When Enabled — Subtle & Rule-Compliant):**
  - **Strictly inside the official Safe Zone (`Y: 1449–1617px`, centered):** NEVER place at the top edge (`Y < 160px`) or bottom caption edge (`Y > 1630px`), and NEVER cover it with text, subtitles, hook cards, or pop-ups.
  - **Discreet Scale & Opacity Defaults:** Render smaller (`wm_scale: 0.68`, ~68% scaled tightly around its exact official Safe Zone center) and softer opacity (`wm_opacity: 0.48`, ~48%) so viewers stay focused on the content rather than immediately clocking a campaign badge, while remaining clearly legible and 100% compliant for Motion Klip verification/claims.
  - In Pillow, never pass the watermark itself as the mask (`ov.paste(w_s, pos, w_s)`) because it squares alpha and washes it out; adjust only the alpha band cleanly then `Image.alpha_composite`.

---

## 2. Typography, Uncropped Gameplay + Facecam, Authentic Meme Pop-ups & Sound Design
- **Fonts:**
  - `../resources/fonts/Montserrat-Black.ttf` / `Montserrat-ExtraBold.ttf` (primary ALL CAPS word-by-word yellow karaoke subtitles across Styles `01`–`05` & `07`, Style `01` Story Card hook, Style `05` Native Vertical hook boxes)
  - `../resources/fonts/Anton-Regular.ttf` (Style `02` display headline)
  - `../resources/fonts/PlusJakartaSans-Bold.ttf` / `PlusJakartaSans-ExtraBold.ttf` (Style `04` centered white-fill + thick-black-stroke header band; Style `06` editorial centered bold black header + clean lower-frame karaoke subtitle)
  - `../resources/fonts/TikTokSans-VF.ttf` (Style `08` centered outlined quote over 1:1 square on pure black; Style `09` lower-in-frame outlined caption over uncropped 16:9 on pure black; `wdth=100, wght=600`, crisp `3px` black outline + subtle shadow)
  - `../resources/fonts/Poppins-Bold.ttf` (Style `10` clean geometric lower-mid white caption with soft dark Gaussian drop shadow over full-bleed `9:16`)
- **Color Palette:** Pure neutrals (`#FFFFFF`, `#111113`, `#000000`) + max **1 accent color per clip** (`#FFE01E` active spoken karaoke yellow, `#D62424` red for Style `01` card highlights).
- **Strict HD Standard (No Blur):** Source stream `>= 1080p`, intermediate `CRF 15`, `flags=lanczos` scaling, subtle `unsharp=3:3:0.35:3:3:0.0` on upscaled facecam panes, final `libx264 High@4.2 CRF 17`.
- **Uncropped Gameplay + Facecam Rule (Mandatory for Gaming VODs):**
  - **NEVER horizontally crop gameplay** — pass `game_crop` (full width `iw`) so `render_clip.py` scales gameplay via `force_original_aspect_ratio=decrease` to `1080×608`, keeping minimap, lanes, skills, and scoreboard 100% visible.
  - **ALWAYS include the facecam** whenever the source has one — pass `cam_crop` to stack the creator's reaction cleanly beneath the uncropped gameplay pane.
  - **Background Mode (`bg_mode`):** Supports `"solid"` (clean solid black/dark top & bottom margins) or `"blur"` (smooth ambient Gaussian-blurred live video filling top & bottom margins behind the uncropped gameplay + facecam, tunable via `bg_blur_sigma`).
  - **Auto-Hide Hook Overlays:** Set `"hide_hook_after": true` on `01_story_card`, `03_split_game_cam`, `05_native_tiktok`, and `07_deadpan_quote` so hook boxes vanish cleanly once the main scene begins.
- **Contextual Authentic Meme Pop-ups (`popups` — Use Sparingly!):**
  - **Never force pop-ups** onto every clip — only insert one when a specific comedic beat genuinely calls for a reaction meme or visual context.
  - **Prefer real internet reaction memes over AI-generated art:** use bundled starter memes in `../resources/memes/` (`lu_asik_bang.png`, `pura_pura_gak_liat.jpg`, `kalo_gw_malu_tuh.png`) or search authentic unwatermarked memes/photos matching the exact joke. Avoid generating generic AI illustrations unless an explicit absurd custom visual gag cannot exist as a real meme/photo.
  - `mode: "card"` -> `640×400px` centered upper-mid (`Y: 620`), `24px` corner radius, crisp `6px` white border, soft drop shadow, optional mini caption pill.
  - `mode: "cutaway"` -> `960×560px` (`Y: 590`) for full-width comedic gags or context visuals.
  - Composited **below** Watermark and Subtitles so pop-ups never violate WM rules or block dialogue.
- **Comedic Multi-Beat Sound Design (`sfx_events`):**
  - Layer a transition SFX (`["whoosh.mp3", "hook_end", 0.55, 0.27]`) when greyscale B-roll snaps to color, plus **2–5 punchy comedic/hype SFX** synced to twists, roasts, fails, and absurd reveals (`scratch.mp3`, `vine_boom.mp3`, `huh.mp3`, `bruh.mp3`, `oof.mp3`, `boowomp.mp3`, `anime_wow.mp3`, `wait_a_min.mp3`, `xp_error.mp3`, `rizz.mp3`, `faah.mp3`, `ding.mp3`), capped with an abrupt `"GET OU—"` outro.

---

## 3. Summary of All 10 Base Styles (`1080 × 1920`)

| ID | Style Name | Best For | Hook / Caption Placement | Subtitle Placement | Watermark (If Used) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `01_story_card` | Viral Story Card | Big deals, stories, emotional reveals | Tight auto-height white card (`Montserrat Black` ALL CAPS, `0..hook_dur`) | Seam / Center (`Montserrat Black` ALL CAPS karaoke) | Top (`Y: 185` game+cam / `355` full) |
| `02_letterbox` | Letterbox Display | 16:9 studio/podcast needing giant headline | Top bar (`Anton` display + crisp stroked kicker) | Bottom bar (`Montserrat Black` ALL CAPS karaoke, `Y: 1295`) | Bottom default |
| `03_split_game_cam` | Split Game + Cam | Gameplay (top) + facecam reaction (bottom) | Native white boxes (`Y: 220`) | Split seam (`Montserrat Black` ALL CAPS karaoke, `Y: 856`) | Bottom default |
| `04_header_band` | Header Band | IRL/meme clips needing outlined setup bar | White top band, centered white-fill + `10px` black stroke (`Plus Jakarta Sans Bold`) | Lower third (`Montserrat Black` ALL CAPS karaoke, `Y: 1255`) | Bottom default |
| `05_native_tiktok` | Native Vertical | Organic full-bleed IRL / vlog FYP feel | Native white boxes (`Montserrat ExtraBold`, `Y: 240`) | Lower third (`Montserrat Black` ALL CAPS karaoke, `Y: 1255`) | Bottom default |
| `06_classic_meme` | Editorial Meme Header | Bold reaction / entertainment clips | White top band, centered pure black `Plus Jakarta Sans ExtraBold` + 16:9 video below | Directly below 16:9 video (`Plus Jakarta Sans ExtraBold` karaoke, `Y: 1225`) | Bottom default |
| `07_deadpan_quote` | Deadpan Center Quote | Blunders, horror, short deadpan comedy | Single lowercase quoted line (`Y: 895`) | Optional (`Montserrat Black` karaoke) | Top (`Y: 260`) |
| `08_square_quote` | Square Quote `[K-POP]` | K-Pop fancams, idol moments, short quotes | `1080×1080` square (`Y: 380..1460`) on `#000`, centered `TikTok Sans` (`600`) white + `3px` black outline (`Y: 1045`) | Optional (`TikTok Sans` karaoke, `Y: 1290`) | Bottom black bar (Safe Zone) |
| `09_cinema_letterbox` | Cinema Letterbox `[K-POP]` | K-Pop interviews, variety reactions, talk shows | Uncropped `16:9` (`Y: 656..1264`) on `#000`, centered 1–2 line `TikTok Sans` (`600`) white + `3px` outline inside lower video (`Y: 1135`) | Optional (`TikTok Sans` karaoke below 16:9, `Y: 1315`) | Bottom black bar (Safe Zone) |
| `10_fullbleed_caption` | Full-Bleed Caption `[K-POP]` | K-Pop stage clips, behind-the-scenes, POV reels | Full-bleed `9:16` + subtle bottom scrim, centered `Poppins Bold` white + soft dark Gaussian shadow (`Y: 1235`) | Optional (`Poppins Bold` karaoke, `Y: 1365`) | Bottom default (Safe Zone) |
