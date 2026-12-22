# Edit Styles System (`1080 × 1920 · 60 FPS`) — `/motio`

Visual reference:
- `../resources/visual/master-board-edit-styles.png`

Unlike the **7 Vertical Clipping Layouts** (`references/7-styles-guide.md`, designed for dialogue/VOD/gameplay clipping with hooks & subtitles at `30fps`), **Edit Styles** produce **music-driven `60fps` aesthetic / velocity / fan-edit videos** (K-pop, anime, creator highlights, aesthetic montages, and music-synced campaigns).

The system is numbered (`01`, `02`, `03`, ...) so additional edit styles can be added over time without modifying existing presets.

---

## Edit Style `01` — Soft Dreamy Velocity (`01_soft_dreamy_velocity`)

Engine: `../scripts/render_dreamy_velocity.py` | Beat Analyzer: `../scripts/analyze_beats.py` | Example Config: `../examples/dreamy_velocity.example.json`

### Visual & Motion Spec
| Component | Specification |
| :--- | :--- |
| **Layout & Output** | Full-bleed `1080 × 1920`, **60 FPS**, H.264 High@4.2 `CRF 17`, Lanczos scaling, AAC `192k`, `loudnorm -14.5 LUFS` + `-1.2 dB` limiter |
| **Source Footage** | Prefer native `60fps` vertical fancams or `>= 1080p` close-up portraits (`zoom: 1.25–1.52`); use `"framing": "framed_dream"` (`1040×586` uncropped over blurred ambient live video) for wide group shots |
| **Velocity & Optical Flow** | `C²` velvet raised-cosine curve (`1.18×` entry -> **`0.30×` liquid slow-mo** -> `1.02×` exit) powered by temporally-smoothed bidirectional OpenCV DIS Optical Flow (`450×800`) + 3-tap RSMB temporal shutter blur. Keep `src_span ≈ 0.45–0.58 × seg_dur` for true dreamy slow-mo. |
| **Camera Movement** | Continuous alternating **Zoom-In (`0.93 -> 1.25`)** & **Zoom-Out (`1.25 -> 0.93`)** S-curve (`0.34*(1-(1-u)^2.8) + 0.34*u + 0.32*u^2.8`) with Alight Motion mirror tiles (`BORDER_REFLECT_101`), directional glide (`±26px`), subtle tilt (`±1.45°`), and 3-tap radial zoom motion blur |
| **Transitions (Real Optical Physics)** | **Radial Water-Ripple Warp** (`amp 18–28px`) + **Continuous Fractional HDR Hexagonal Camera Lens Blur** (`sRGB^2.4` linear-light 6-blade bokeh convolution — **never** fake drawn bubble stickers) + **Dark Dip (`-32%`) -> Filmic Highlight-Knee Bright Flash (`+35%`)** |
| **Scrapbook Accent (`"scrapbook": true`)** | Use sparingly (`1–2` quick `~0.27–0.35s` double-beat bounces per video): tilted (`±4.6°`) warm archival Polaroid card + translucent torn washi tape + soft drop shadow floating cleanly above the bottom Safe Zone |
| **Mid-Beat B&W Snap (`"bw_pop"`)** | Brief `~0.28–0.35s` monochrome silver-glow + `1.10×` instant zoom pop inside longer hold beats (`0.80–1.05s`), snapping cleanly back to color on the next beat |
| **Color Grading (Soft Dreamy CC)** | Milky lifted blacks (`black_lift: 0.030`), cool pastel-blue shadows (`[-0.010, 0.008, 0.026]`), warm pearl-peach skin highlights (`[0.016, 0.005, 0.010]`), gentle Pro-Mist / Orton glow (`glow_strength: 0.23`, `soft_bloom: 0.085`), cool-muted intro (`0..intro_end`) blooming cleanly on the drop |
| **Watermark (Optional)** | Set `watermark_png` to `null` for clean edits, or pass a verified campaign/brand `1080×1920` PNG (unobstructed in bottom Safe Zone `Y: 1430–1590`) |

---

## Edit Style `02` — Dreamy Square AE Speed-Graph (`02_dreamy_square_ae`)

Engine: `../scripts/render_dreamy_square_ae.py` | Beat Analyzer: `../scripts/analyze_beats.py` (BPM-locked `±5ms` mode) | Example Config: `../examples/dreamy_square_ae.example.json`

Fuses Style `01`'s beloved Soft Dreamy Pro-Mist look with a **1:1 square viewport framed inside pure black `9:16`** and **true After Effects 85%-influence Speed-Graph motion & transitions** (`Twixtor` + `RSMB Pro` + `S_BlurMoCurves` + `S_WarpChroma`).

### Visual & Motion Spec
| Component | Specification |
| :--- | :--- |
| **Layout & Safe Zone** | Crisp **`1080 × 1080` square active frame** centered at `Y: 310–1390` inside pure black **`1080 × 1920` (`9:16`)** @ **60 FPS**, `CRF 17` — leaves a clean `~35px` black breathing gap directly above the optional bottom Safe Zone watermark (`Y: 1425–1570`) |
| **True AE Speed Graph (`ae_graph`)** | `C∞` smooth 85%-influence speed-graph curve where fast & slow melt continuously together: **`3.20×` fast burst -> `0.22×` liquid DIS optical-flow slow-mo -> `2.55×` fast exit** feeding seamlessly into the next cut (`src_span ≈ 0.92–0.94 × seg_dur` for drop beats, `0.68 × seg_dur` for intro) |
| **7-Tap Optical-Flow RSMB Pro** | Smears moving pixels along live bidirectional DIS optical-flow vectors `(vx, vy)` proportional to instantaneous speed-graph velocity (`5–7` taps, shutter up to `1.85×` during fast ramps + creamy filmic sheen in slow-mo) |
| **Coupled AE Null Camera** | 85%-influence alternating Zoom-In (`0.98 -> 1.26`) / Zoom-Out (`1.26 -> 0.98`) + global continuous multi-frequency handheld Null sway (zero phase jump across cuts) |
| **Seamless 2-Clip & Optical Transitions** | **True 2-Clip Beat-Centered Whip-Pans** (`whip_right / whip_left / whip_up / whip_down` over `0.30s` with up to `108px` 3-pass directional blur — zero mirror-twin seams) · **Momentum-Matched `zoom_in_through` / `zoom_out_through`** & **`spin_whip`** (9-tap radial+rotational blur + 5-frame optical cross-tail) · **Luminous `0.28s` `ghost_morph`** double-exposure · **HDR Hexagonal Lens Blur** (`24–28px` linear light) + **Radial Ripple** + **Radial Chromatic Prism** (subtle pastel RGB edge dispersion) |
| **Square Polaroid Scrapbook** | `1–2` tilted square archival Polaroid pops (`"scrapbook": true`, only on `>= 0.72s` close-up beats, never on `wide_group` shots) with torn translucent washi tape |
| **Extra-Dreamy Pro-Mist Grading** | Creamier pastel lift (`contrast: 0.945`, `black_lift: 0.042`), richer Pro-Mist highlight halation (`glow_strength: 0.30`) & Orton bloom (`soft_bloom: 0.135`), lavender-ice shadows (`[-0.012, 0.010, 0.034]`), pearl-rose highlights (`[0.020, 0.008, 0.014]`) |
| **Precision `±5ms` Beat Phrasing** | Always run `scripts/analyze_beats.py` (default BPM-lock mode: `40–160 Hz` bass kick + `160–6000 Hz` snare flux) and mix **2-beat lush phrases (`~0.95–1.15s`)** with **1-beat snappy whip hits (`~0.47–0.58s`)** so the fast-slow speed graph breathes like a real human AE edit |

---

## Upcoming Edit Styles (Roadmap)
- `03` — *Reserved for next community / creator edit style*
