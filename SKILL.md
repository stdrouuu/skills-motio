---
name: motio
description: >-
  Universal HD vertical clipping workflow (TikTok/Reels/Shorts) for any creator, VOD,
  podcast, personal channel, agency, or Motion Klip campaign. Starts with a quick
  grill-me intake (source, watermark from local/Drive/Discord/none, hook style,
  TikTok voice id_001, SFX, and automatic visual pop-up/meme image cutaways searched
  or generated to clarify or heighten jokes). Auto-activates Motion Klip Discord
  campaign audit (up-to-date rules, watermark PNG, mandatory hashtags) whenever
  Motion Klip is mentioned. Enforces strict HD 1080x1920 CRF 17 rendering, mandatory
  visual/audio QC, and concise token-saving chat responses without sacrificing final
  output quality. Use whenever the user invokes /motio or asks to clip videos/VODs.
---

# Universal Vertical Clipping Workflow (`/motio`)

Skill universal untuk semua proyek clipping (`TikTok / Reels / Shorts`) — berlaku untuk **channel pribadi, klien, podcast, livestream apa pun, maupun campaign Motion Klip**.

---

## Gaya Komunikasi Hemat Token (Wajib Selama `/motio` Aktif)

Hemat token hanya di **penjelasan chat**, **JANGAN** pernah kurangi kualitas riset, gambar, atau render akhir:
- Langsung ke hasil/aksi — tanpa basa-basi pembuka (`"Tentu!"`, `"Siap!"`) atau penutup.
- Pakai daftar bernomor singkat (maks. 5 item); 1 baris status saat task berjalan di background.
- Error dilapor faktual: `sebab -> fix`.
- Jangan ulangi isi file panjang di chat — cukup beri tautan `[nama](file:///...)` + **1 langkah berikutnya**.

---

## Tahap 0 — Grill-Me Intake Singkat (Wajib di Awal via `ask_question`)

Kecuali user sudah menjawabnya di prompt, ajukan 1 ronde `ask_question` (maks. 4 pertanyaan ringkas, opsi default direkomendasikan di paling atas):

1. **Jenis proyek & sumber video:**
   - `(Recommended) Clip bebas / channel pribadi / klien (kasih link VOD/video atau file lokal)`
   - `Campaign Motion Klip (otomatis cek rules, watermark resmi & hashtag di Discord)`
   - `Audit & cari campaign potensial dulu di Discord Motion Klip`
2. **Watermark / Logo:**
   - `(Recommended) Tanpa watermark (bersih)` *(otomatis pindah rekomendasi ke Discord jika user menyebut Motion Klip)*
   - `Cari otomatis dari Discord Motion Klip (#bahan-dan-rules campaign)`
   - `Ambil dari link Google Drive / file lokal`
3. **Gaya Hook & Suara:**
   - `(Recommended) B-roll gerak bebas spoiler (mute+greyscale) + suara cewek TikTok (id_001) 1:1`
   - `B-roll gerak bebas spoiler (mute+greyscale) tanpa suara hook`
   - `Langsung masuk adegan utama tanpa jeda hook`
4. **SFX & Visual Pop-up / Meme Gambar:**
   - `(Recommended) 1 SFX halus + outro "GET OU—" + Visual Pop-up otomatis (AI cari/buat gambar meme atau penjelas konteks)`
   - `1 SFX halus + outro "GET OU—" tanpa Visual Pop-up gambar`
   - `Minimalis (tanpa SFX tambahan & tanpa pop-up gambar)`

### Mode Deteksi Otomatis Motion Klip
Jika user menyebut **"Motion Klip"** atau nama campaign Motion Klip, langsung aktifkan konteks Motion Klip:
- Baca server **Motion Klip** di Discord Desktop lewat Windows PowerShell UIA ([discord-uia-workflow.md](./references/discord-uia-workflow.md)).
- Wajib cek `#📖┃<campaign>-bahan-dan-rules` untuk: **Watermark PNG terbaru** (verifikasi visual pakai `read_file`), **sumber channel resmi**, **platform wajib**, **urutan hashtag wajib**, serta **min/max views & syarat claim**.
- Jika perlu cek sisa kuota/budget, delegasikan `https://motionklip.com/#campaign` ke subagent `browser`.

---

## Tahap 1 — Hunt Timestamp & Unduh Sumber WAJIB HD (Anti-Buram)

1. **Cari momen via transkrip VTT** menggunakan [vtt_to_subs.py](./scripts/vtt_to_subs.py):
   ```powershell
   python "<skill_dir>\scripts\vtt_to_subs.py" download --url "<VIDEO_URL>" --out-dir "<work_dir>"
   python "<skill_dir>\scripts\vtt_to_subs.py" parse --vtt "<work_dir>\<ID>.id.vtt" --out-txt "<work_dir>\<ID>_transcript.txt"
   ```
2. Pilih adegan **setup -> punchline utuh** (`20–55 dtk` continuous, **dilarang jump-cut yang memutus konteks**).
3. **Standar Unduh HD (Wajib!):**
   - Ambil stream **`>= 1080p`** (jangan pernah pakai 360p/480p; kalau VOD mentok 720p, beri tahu user).
   - Resolve direct URL dulu lalu potong cepat dengan FFmpeg (hindari `--download-sections` yang sering 403/re-encode AV1 lambat):
     ```powershell
     yt-dlp -f "bestvideo[height>=1080][ext=mp4]+bestaudio[ext=m4a]/bestvideo[height>=1080]+bestaudio/best" -g "<VIDEO_URL>"
     ffmpeg -y -ss <start> -t <dur> -i "<video_url>" -ss <start> -t <dur> -i "<audio_url>" -c:v libx264 -preset veryfast -crf 15 -pix_fmt yuv420p -c:a aac -b:a 192k "<raw_clip.mp4>"
     ```
   - Sisakan `10–15 detik` ekstra di luar adegan utama untuk bahan **B-roll hook bebas spoiler**.

---

## Tahap 2 — Aturan Editorial, Anti-Spoiler & Visual Pop-up / Meme Gambar

Rujuk [7-styles-guide.md](./references/7-styles-guide.md), [master-board-7-styles.png](./resources/visual/master-board-7-styles.png), dan [peta-zona-aman.png](./resources/visual/peta-zona-aman.png).

1. **Anti-Spoiler Ketat:**
   - Bila adegan punya *twist/surprise*, **jangan bocorkan** di teks hook, suara hook, caption, maupun B-roll.
   - Wajib ekstrak & inspeksi frame B-roll dengan `read_file` sebelum render.
2. **Hook 1:1 & Mute Live:** Suara cewek TikTok (`id_001`) harus **persis sama kata per kata** dengan teks hook di layar. Saat hook berbunyi, audio live di-mute total.
3. **Visual Pop-up / Cutaway Meme Gambar (Saat Diaktifkan):**
   - Pindai transkrip untuk momen di mana gambar akan **memperjelas penjelasan** (tokoh, item, grafik, berita, produk) atau **meningkatkan komedi** (mis. streamer baca chat *"menang Marquez atau Doom?"* -> tampilkan gambar Marc Marquez balapan lawan Doctor Doom).
   - **Cara mendapatkan gambar HD:**
     - **Foto nyata / referensi konteks:** cari via `search_web`, unduh gambar HD tanpa watermark stok, dan **wajib cek visual pakai `read_file`**.
     - **Visual gag / mashup kocak yang tidak ada fotonya** (mis. Marquez balapan sama Doom): delegasikan ke subagent `image-generator` (Nano Banana) dengan prompt HD tajam, atau gabungkan 2 foto asli rapi lewat Pillow, lalu cek pakai `read_file`.
   - Masukkan ke array `popups` di config render (`mode: "card"` untuk kartu mengambang atau `"cutaway"` untuk cutaway penuh + optional `sfx: "pop.mp3"`, durasi singkat `1.8–2.8 detik` tepat saat referensi disebut).

---

## Tahap 3 — Render HD 1080×1920 (`CRF 17` + Lanczos)

1. **Generate TTS Hook (`id_001`)** bila aktif:
   ```powershell
   python "<skill_dir>\scripts\tiktok_tts.py" --text "<teks hook 1:1>" --out "<work_dir>\clip1_hook.mp3"
   ```
2. **Parse Subtitle JSON** per clip:
   ```powershell
   python "<skill_dir>\scripts\vtt_to_subs.py" parse --vtt "<work_dir>\<ID>.id.vtt" --out-json "<work_dir>\clip1_subs.json" --clip-start <raw_s> --clip-end <raw_e>
   ```
3. **Jalankan [render_clip.py](./scripts/render_clip.py)** dengan `batch_config.json`:
   - `watermark_png` boleh `null` / dihilangkan jika tanpa WM; wajib isi path terverifikasi jika ada WM.
   - Engine otomatis memakai **Lanczos scaling**, **unsharp halus** pada crop facecam/gameplay agar tidak buram, dan export **H.264 High@4.2 `CRF 17` 1080×1920 30fps**.
   - Contoh item `popups` di dalam clip:
     ```json
     "popups": [
       {"image": "C:\\path\\marquez_vs_doom.png", "scene_t": 11.5, "duration": 2.3, "mode": "card", "sfx": "pop.mp3", "caption": "Marquez vs Doom"}
     ]
     ```
   ```powershell
   python "<skill_dir>\scripts\render_clip.py" --config "<work_dir>\batch_config.json"
   ```

### Guard Teknis FFmpeg
- Jangan pakai `overlay=...:shortest=1` pada PNG 1-frame (gunakan `eof_action=repeat` + `-t`).
- Jangan pakai `eval=frame` di filter `hue` (pakai `hue=s=0` atau `hue=s=0:enable='lt(t,<dur>)'`).

---

## Tahap 4 — QC Visual & Audio Wajib + Output Caption

1. Jalankan [qc_clips.py](./scripts/qc_clips.py):
   ```powershell
   python "<skill_dir>\scripts\qc_clips.py" --dir "<out_dir>" --out-sheet "<work_dir>\qc_contact_sheet.png"
   ```
2. **Wajib buka `qc_contact_sheet.png` dengan `read_file`** (plus cek 1 frame tepat di timestamp pop-up jika ada `popups`):
   - Pastikan `1080×1920`, `30 fps`, frame utuh, bitrate HD tajam (tidak buram), audio tanpa clipping (`max <= -0.5 dB`).
   - Pastikan teks tidak terpotong, B-roll bebas spoiler, pop-up rapi di Safe Zone, dan WM (jika ada) tidak tertutup apa pun.
3. Simpan `CAPTION-SIAP-PASTE.md` di folder output (urutkan hashtag wajib jika campaign Motion Klip; bebas & relevan jika clip universal; pastikan caption juga bebas spoiler).
