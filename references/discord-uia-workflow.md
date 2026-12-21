# Discord Desktop Inspection Workflow (Windows UIA — Zero Focus Stealing)

Use native Windows PowerShell `UIAutomationClient` to inspect the user's open **Discord Desktop** (`Motion Klip` server) directly. It is significantly faster and more reliable than GUI automation and never steals mouse/keyboard focus.

## 1. List Campaign Categories & Rule Channels
```powershell
Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes
$root = [System.Windows.Automation.AutomationElement]::RootElement
$disc = $root.FindFirst(
    [System.Windows.Automation.TreeScope]::Children,
    (New-Object System.Windows.Automation.PropertyCondition([System.Windows.Automation.AutomationElement]::NameProperty, "Discord"))
)
# Fallback when Discord window title reflects the active channel:
if (-not $disc) {
    $all = $root.FindAll([System.Windows.Automation.TreeScope]::Children, [System.Windows.Automation.Condition]::TrueCondition)
    $disc = $all | Where-Object { $_.Current.Name -like "*Discord*" } | Select-Object -First 1
}
$items = $disc.FindAll([System.Windows.Automation.TreeScope]::Descendants, [System.Windows.Automation.Condition]::TrueCondition)
$items | Where-Object { $_.Current.Name -match "bahan-dan-rules|pengumuman|campaign|claim" } |
    Select-Object -ExpandProperty Current | Select-Object Name, ControlType -Unique
```

## 2. Open Rules Channel & Extract Exact Requirements
1. Locate the `AutomationElement` for `#📖┃<campaign>-bahan-dan-rules` and trigger `InvokePattern` or `SelectionItemPattern` to open it.
2. Read all `Text` / `Document` / `Hyperlink` elements inside the message pane (`Messages in ...`) and extract:
   - **Official Watermark PNG link** (Google Drive or Discord CDN — download and visually verify with `read_file`).
   - **Allowed source channels** (e.g., pure livestream VODs only vs external videos).
   - **Required platforms** (TikTok only vs IG Reels / YT Shorts).
   - **Mandatory hashtag order** (preserve exact order!).
   - **Discord Server Tag, minimum views, CPM, max views per video, and claim proof format.**
3. If live quota/budget status is needed, delegate checking `https://motionklip.com/#campaign` to the `browser` subagent.

## 3. Campaign Selection Heuristic ("High Potential, Healthy Quota")
- Compare **CPM vs minimum views threshold** (lower min views + strong CPM pays out faster).
- Check **channel activity** and **remaining campaign budget** — avoid near-exhausted or hyper-saturated campaigns unless fresh VODs (`< 48h`) just dropped.
- Confirm the source creator is actively streaming or recently uploaded VODs.
