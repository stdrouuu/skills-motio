# 7 Base Vertical Styles, Safe Zone & Visual Pop-up Spec (`/motio`)

Referensi visual:
- `../resources/visual/master-board-7-styles.png`
- `../resources/visual/peta-zona-aman.png`

---

## 1. Safe Zone & Watermark (Opsional / Sesuai Proyek)
- **Clip Universal / Pribadi:** `watermark_png` boleh `null` (tanpa WM) atau pakai logo channel/klien lokal atau Google Drive.
- **Campaign Motion Klip:** **WAJIB** ambil Watermark PNG terbaru dari `#📖┃<campaign>-bahan-dan-rules` di Discord & verifikasi visual dengan `read_file`.
- **Safe Zone TikTok/Reels/Shorts (`1080 × 1920`):**
  - Bebas UI atas: `Y > 160px`
  - Bebas tombol kanan: `X < 935px` pada `Y: 900–1610px`
  - Bebas caption bawah: `Y < 1630px`
- **Penempatan Watermark (jika aktif):**
  - Tidak boleh tertutup teks/pop-up/subtitle.
  - Default `100%` bawah (`Y: 1449–1617px`) untuk Style `02`, `03`, `04`, `05`, `06`.
  - Safe Zone tengah-atas (`Y: 260–355px`, skala `80–88%`) untuk Style `01` & `07`.

---

## 2. Tipografi, HD Standard & Pop-up Visual
- **Font:** `../resources/fonts/TikTokSans-VF.ttf` (utama) + `../resources/fonts/Anton-Regular.ttf` (Style `02`).
- **Standar HD Anti-Buram:** Sumber minimal `>= 1080p`, intermediate `CRF 15`, scaling `flags=lanczos`, `unsharp=3:3:0.35:3:3:0.0` pada pane yang di-crop/upscale, final `libx264 High@4.2 CRF 17`.
- **Visual Pop-up / Cutaway Meme (`popups`):**
  - `mode: "card"` -> `640×400px` di tengah-atas (`Y: 620`), sudut rounded `24px`, border putih `6px`, drop shadow lembut, label mini opsional.
  - `mode: "cutaway"` -> `960×560px` (`Y: 590`) untuk gag visual penuh (mis. mashup lucu / ilustrasi konteks).
  - Selalu ditaruh **di bawah** layer Watermark & Subtitle agar tidak pernah melanggar aturan WM atau menutupi ucapan.

---

## 3. Ringkasan 7 Base Style (`1080 × 1920`)

| ID | Nama Style | Cocok Untuk | Posisi Hook | Posisi Subtitle | Posisi WM (jika ada) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `01_story_card` | Viral Story Card | Deal besar, cerita/pengakuan | Kartu putih bawah (`0..hook_dur` lalu hilang) | Tengah (`Y: 1170`) | Atas (`Y: 355`) |
| `02_letterbox` | Letterbox Display | Studio/podcast 16:9 headline besar | Bar hitam atas (`Anton`, auto-fit `W-140`) | Bar hitam bawah (`Y: 1295`) | Bawah default |
| `03_split_game_cam` | Split Game + Cam | Gameplay (atas) + facecam (bawah) | Native boxes (`Y: 220`) | Garis split (`Y: 856`) | Bawah default |
| `04_header_band` | Header Band | IRL/obrolan setup 2–3 baris rapi | Pita putih atas (`Y: 0–548`) | Bawah (`Y: 1255`) | Bawah default |
| `05_native_tiktok` | Native TikTok | IRL / vlog organik FYP | Native boxes (`Y: 240`) | Bawah (`Y: 1255`) | Bawah default |
| `06_classic_meme` | Classic Meme Header | Reaksi kocak / meme cepat | Pita putih atas, ALL CAPS + stroke 10px | Bawah (`Y: 1255`) | Bawah default |
| `07_deadpan_quote` | Deadpan Center Quote | Blunder/horor/ngeles singkat | 1 baris huruf kecil bertanda kutip (`Y: 895`) | Opsional | Atas (`Y: 260`) |
