# Discord Desktop Inspection Workflow (Windows UIA — Zero Focus Stealing)

Gunakan PowerShell `UIAutomationClient` langsung untuk membaca server **Motion Klip** di Discord Desktop milik user (jauh lebih cepat dan stabil daripada computer-use GUI, tanpa mengambil alih mouse/keyboard user).

## 1. Daftar Kategori & Channel Campaign di Discord
```powershell
Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes
$root = [System.Windows.Automation.AutomationElement]::RootElement
$disc = $root.FindFirst(
    [System.Windows.Automation.TreeScope]::Children,
    (New-Object System.Windows.Automation.PropertyCondition([System.Windows.Automation.AutomationElement]::NameProperty, "Discord"))
)
# Jika judul window berubah sesuai channel aktif, cari berdasarkan substring "Discord":
if (-not $disc) {
    $all = $root.FindAll([System.Windows.Automation.TreeScope]::Children, [System.Windows.Automation.Condition]::TrueCondition)
    $disc = $all | Where-Object { $_.Current.Name -like "*Discord*" } | Select-Object -First 1
}
$items = $disc.FindAll([System.Windows.Automation.TreeScope]::Descendants, [System.Windows.Automation.Condition]::TrueCondition)
$items | Where-Object { $_.Current.Name -match "bahan-dan-rules|pengumuman|campaign|claim" } |
    Select-Object -ExpandProperty Current | Select-Object Name, ControlType -Unique
```

## 2. Membuka Channel Rules & Membaca Pesan Lengkap
1. Temukan `AutomationElement` channel `#📖┃<campaign>-bahan-dan-rules` lalu panggil `InvokePattern` atau `SelectionItemPattern` untuk membukanya.
2. Baca semua `Text` / `Document` / `Hyperlink` di dalam pane pesan (`Messages in ...`) untuk mengekstrak:
   - **Link Watermark PNG resmi** (Google Drive / Discord CDN — download langsung dan verifikasi secara visual dengan `read_file`).
   - **Channel sumber resmi yang diizinkan** (mis. pure live stream saja vs boleh video lain).
   - **Platform wajib** (TikTok only vs IG/YT Shorts).
   - **Urutan Hashtag wajib** (jangan pernah ubah urutan hashtag wajib!).
   - **Server Tag Discord / syarat akun / minimal views & CPM / maksimal views per video / format bukti claim**.
3. Jika ada link website resmi (`https://motionklip.com/#campaign`), delegasikan pengecekan sisa budget & status kuota campaign ke subagent `browser` bila dibutuhkan.

## 3. Kriteria Memilih Campaign Potensial ("Rame tapi Kuota Masih Aman")
- Cek rasio **CPM & min views** (cari min views rendah + CPM kompetitif agar cepat cair).
- Cek **keaktifan channel pengumuman/diskusi** dan **sisa budget di dashboard** — hindari campaign yang budget-nya hampir habis atau terlalu padat clipper kecuali kontennya sangat segar (VOD < 48 jam).
- Selalu verifikasi bahwa bahan sumber masih aktif live / baru saja upload VOD.
