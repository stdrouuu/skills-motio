# Edit Styles System (`1080 × 1920 · 60 FPS`) — `/motio`

Visual reference:
- `../resources/visual/master-board-edit-styles.png`

Unlike the **7 Vertical Clipping Layouts** (`references/7-styles-guide.md`, designed for dialogue/VOD/gameplay clipping with hooks & subtitles at `30fps`), **Edit Styles** produce **full-screen, music-driven `60fps` aesthetic / velocity / fan-edit videos** (K-pop, anime, creator highlights, aesthetic montages, and music-synced campaigns).

The system is numbered (`01`, `02`, `03`, ...) so additional edit styles can be added over time without modifying existing presets.

---

## Edit Style `01` — Soft Dreamy Velocity (`01_soft_dreamy_velocity`)

Engine: `../scripts/render_dreamy_velocity.py` | Beat Analyzer: `../scripts/analyze_beats.py` | Example Config: `../examples/dreamy_velocity.example.json`

### Visual & Motion Spec
| Component | Specification |
| :--- | :--- |
| **Output Standard** | `1080 × 1920`, **60 FPS**, H.264 High@4.2 `CRF 17`, Lanczos scaling, AAC `192k`, `loudnorm -14.5 LUFS` + `-1.2 dB` limiter |
| **Source Footage** | Prefer native `60fps` vertical fancams or `>= 1080p` close-up portraits (`zoom: 1.25–1.52`); use `"framing": "framed_dream"` (`1040×586` uncropped over blurred ambient live video) for wide group shots |
| **Velocity & Optical Flow** | `C²` velvet raised-cosine curve (`1.18×` entry -> **`0.30×` liquid slow-mo** -> `1.02×` exit) powered by temporally-smoothed bidirectional OpenCV DIS Optical Flow (`450×800`) + 3-tap RSMB temporal shutter blur. Keep `src_span ≈ 0.45–0.58 × seg_dur` for true dreamy slow-mo. |
| **Camera Movement** | Continuous alternating **Zoom-In (`0.93 -> 1.25`)** & **Zoom-Out (`1.25 -> 0.93`)** S-curve (`0.34*(1-(1-u)^2.8) + 0.34*u + 0.32*u^2.8`) with Alight Motion mirror tiles (`BORDER_REFLECT_101`), directional glide (`±26px`), subtle tilt (`±1.45°`), and 3-tap radial zoom motion blur |
| **Transitions (Real Optical Physics)** | **Radial Water-Ripple Warp** (`amp 18–28px`) + **Continuous Fractional HDR Hexagonal Camera Lens Blur** (`sRGB^2.4` linear-light 6-blade bokeh convolution — **never** fake drawn bubble stickers) + **Dark Dip (`-32%`) -> Filmic Highlight-Knee Bright Flash (`+35%`)** |
| **Scrapbook Accent (`"scrapbook": true`)** | Use sparingly (`1–2` quick `~0.27–0.35s` double-beat bounces per video): tilted (`±4.6°`) warm archival Polaroid card + translucent torn washi tape + soft drop shadow floating cleanly above the bottom Safe Zone |
| **Mid-Beat B&W Snap (`"bw_pop"`)** | Brief `~0.28–0.35s` monochrome silver-glow + `1.10×` instant zoom pop inside longer hold beats (`0.80–1.05s`), snapping cleanly back to color on the next beat |
| **Color Grading (Soft Dreamy CC)** | Milky lifted blacks (`black_lift: 0.030`), cool pastel-blue shadows (`[-0.010, 0.008, 0.026]`), warm pearl-peach skin highlights (`[0.016, 0.005, 0.010]`), gentle Pro-Mist / Orton glow (`glow_strength: 0.23`, `soft_bloom: 0.085`), cool-muted intro (`0..intro_end`) blooming cleanly on the drop |
| **Watermark (Optional)** | Set `watermark_png` to `null` for clean edits, or pass a verified campaign/brand `1080×1920` PNG (unobstructed in bottom Safe Zone `Y: 1430–1590`) |

### Recommended Beat-Cut Phrasing (`12–16s` Edit)
1. **Dreamy Cool-Muted Intro (`2.4–3.5s`):** `velocity: "intro_slow"`, `cam: "hold"`, gentle push-in + dark dip & ripple/lens blur into the drop.
2. **Phrase 1 (8 beat cuts):** `LONG (Zoom-In) -> QUICK SCRAPBOOK (Zoom-Out) -> QUICK (Zoom-In) -> MED (Zoom-Out) -> MED DEEP BOKEH (Zoom-In) -> HOLD + B&W SNAP (Zoom-In) -> HOLD (Zoom-Out) -> BUILD (Zoom-In)`.
3. **Phrase 2 (7–8 beat cuts):** Mirror Phrase 1 with fresh footage, flipped scrapbook tilt (`-4.6°`), second B&W snap, and smooth `0.35s` dreamy fade-to-black outro.

---

## Upcoming Edit Styles (Roadmap)
- `02` — *Reserved for next community / creator edit style*
- `03` — *Reserved for next community / creator edit style*
