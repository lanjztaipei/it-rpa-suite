# IT RPA Suite（企業 IT 維運自動化套件）

[![CI](https://github.com/lanjztaipei/it-rpa-suite/actions/workflows/ci.yml/badge.svg)](https://github.com/lanjztaipei/it-rpa-suite/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green)

**Code-First Attended RPA Suite (GUI)**：在不改動企業原有系統的前提下，串聯公司多個網頁系統、Windows 桌面通訊軟體、Excel 報表與 Outlook 郵件，將高重複、易出錯的人工作業轉化為高效率的自動化流程；同時透過標準 SDK 外部工具箱與 AI 友善範本賦能團隊成員自主擴充腳本，兼顧主程式穩定性與快速交付能力。

**實務落地與量化成效**

1. 個人從零開始迭代，演進 6 個大版本，導入 3 個廠區，共 8 位同事的日常實務使用。
2. 由 SQLite 效益儀表板追蹤執行紀錄，每人每月節省 20+ 小時工時。
3. 透過標準 SDK 外部工具箱，曾僅花 30 分鐘開發專屬腳本，便將原預估 1 週的人工作業壓縮至 1 天完成。

## 系統架構圖

採用 **View / Service / Adapter** 分層設計，搭配 **執行緒與子行程隔離架構**，兼顧 GUI 流暢度、Playwright 執行緒親和性與外掛擴充彈性。**內建離線沙盒，可 100% 完整體驗**。

```mermaid
flowchart LR
    UI["Tkinter GUI (主執行緒)"]
    Worker["AutomationWorker (FIFO 單執行緒佇列)"]
    Caller["CallerIdMonitor (pywinauto 背景執行緒)"]
    UpdChk["UpdateChecker (背景檢查執行緒)"]
    Toolbox["Toolbox (獨立子行程 + tool_sdk)"]
    Svc["Business Services (IT 維運模組)"]
    Adapters["Adapters (DPAPI / SQLite / Excel / Mailer / Logger)"]
    Portals["企業系統 / 離線沙盒"]

    UI <-->|"Future + after() 輪詢"| Worker
    UI <-->|"啟閉開關 / after(0) Toast"| Caller
    UI <-->|"非破壞性檢查 / 觸發 Updater"| UpdChk
    UI -->|"Popen + Env 注入"| Toolbox
    UI -.->|"設定 / KPI / 憑證"| Adapters

    Worker -->|"共用 BrowserSession"| Svc
    Svc --> Adapters
    Svc -->|"Playwright Sync"| Portals
    Toolbox -.->|"共用 DPAPI 憑證"| Adapters
    Toolbox -->|"Playwright Sync / Async Pool"| Portals
    Caller -->|"Directory REST API"| Portals
```

**技術棧**：Python、Playwright (Sync / Async)、Tkinter / ttk、pywinauto、pywin32 (DPAPI / Outlook COM)、openpyxl、SQLite、PyInstaller、Pytest / Ruff / Mypy、uv、GitHub Actions CI

---

## 介面與實機展示

### 1. 全介面導覽展示（淺色／深色雙主題）

https://github.com/user-attachments/assets/f0f72952-9f7d-412a-baa2-2933ff3c80fe

### 2. 部分功能展示：跨系統網頁操作（慢動作） + 中途背景來電識別 + 自動郵件撰寫

https://github.com/user-attachments/assets/d65a9828-0e54-47fa-bfc6-42c0d7c47697

---

## 專案背景與功能模組

### 1. 設備借用歸還：本專案的起源

- **痛點**：許多流程其實只需要少量資訊，但實務上卻需要填寫大量表單內容、進行跨系統操作。
- <details>
  <summary><strong>解決方案</strong>（<code>features/asset_loan/</code>，附圖）</summary>

  1. **三合一介面**：依輸入內容即時切換「短期借用」、「專案借用」或「歸還」，標題同步動態更新。
  2. **極簡輸入、單手工作**：只需操作數字與 Enter 鍵，自動補齊通用前綴與切換輸入欄位。
  3. **已輸入清單**：多筆資產輸入後，生成可單獨移除的氣泡清單供使用者隨時調整及確認。

  <p>
    <img src="https://github.com/user-attachments/assets/afb70f32-3a22-4f5c-ad16-aae0c28b8e89" alt="設備借用歸還畫面 1" width="48%" />
    <img src="https://github.com/user-attachments/assets/c957b07d-3b3d-4493-94e4-572022ae5bd4" alt="設備借用歸還畫面 2" width="48%" />
  </p>

  </details>

### 2. IT 服務工單模板：CRUD 模板管理，大幅改善團隊績效失真問題

- **痛點**：每件日常維運理論上皆須開立工單，但開單過程繁瑣到沒人願意逐筆記錄。
- <details>
  <summary><strong>解決方案</strong>（<code>features/ticket_helper/</code>，附圖）</summary>

  1. **模板管理**：支援持久化的新增、編輯、複製、刪除與上下排序。
  2. **批次佇列**：可一次勾選多張模板送入佇列，送出後會依序執行。
  3. **`OO` 佔位符機制**：支援 `OO` 標記（例如：`OO` 機房例行巡檢），送出前彈出對話框自動移除佔位符並將游標精準定位於該處，直接鍵入按 Enter 即可執行。

  <p>
    <img src="https://github.com/user-attachments/assets/fc061946-bb1e-486d-b5d6-295af510d324" alt="IT 服務工單模板畫面 1" width="48%" />
    <img src="https://github.com/user-attachments/assets/65176735-03a7-4842-b42e-b41b4bb1601e" alt="IT 服務工單模板畫面 2" width="48%" />
  </p>

  </details>

### 3. 個人自訂工具箱：標準 SDK，團隊 AI 賦能

- **痛點**：部分僅少數人使用的功能、概念驗證、一次性專案，若寫進主程式會讓核心臃腫且拉長開發週期。
- <details>
  <summary><strong>解決方案</strong>（<code>features/toolbox/</code> + <code>tools/</code>）</summary>

  1. **共用 SDK（`tools/tool_sdk.py`）**：提供路徑定位、DPAPI 憑證解密與 Sync / Async 瀏覽器管理等等。
  2. **AI-Friendly 開發範本（`tools/_tool_template.py`）**：將「SDK 匯入區」與「業務邏輯實作區」清楚切分，讓無程式背景的同事也能借助 AI 快速擴充獨立腳本。
  3. **內建實戰範例**：`ext_provision_demo.py`（30 分鐘交付的轉廠分機自動選號設定腳本）與 `async_form_audit_demo.py`（多分頁併發爬取表單並回填 Excel）。

  </details>

### 4. 入職、離職辦理：多系統串聯，成為鉤子功能 Hook Feature

- **痛點**：該需求集中於每週特定時段且手續繁多，排隊人龍中常有情緒較急迫的同仁，櫃台壓力不小。
- <details>
  <summary><strong>解決方案</strong>（<code>features/onboarding/</code>）</summary>

  1. **多系統串聯**：自動串聯資產系統、人事系統、電信系統，並生成對應通知郵件，將總辦理時間由 **15 分鐘縮短至 5 分鐘**，系統自動操作的同時可以進行實體資產的發出或點收。
  2. **動態表單**：即時偵測資產編號，依資產屬性自動隱藏無須輸入的欄位。

  </details>

### 5. 網路權限開通：多層 iframe 穿透定位 + Popup 攔截 + Headless 模式

- **痛點**：該企業內部系統反應較慢，使用上要花不少時間乾等。
- <details>
  <summary><strong>解決方案</strong>（<code>features/nac_access/</code>）</summary>

  1. **低風險免確認流程**：低風險項目直接一鍵完成，不用人工最後確認，徹底解放時間。
  2. **Headless 模式**：完全背景執行，無畫面佔用。展示版為便於觀察流程，改為前景執行。

  </details>

### 6. 批量信件通知：下載攔截 + openpyxl 解析 + Outlook COM + 預覽降級

- **痛點**：逐欄篩選 Excel 報表，再將名單逐筆貼入 Outlook 寄送，非常耗時也容易出錯。
- <details>
  <summary><strong>解決方案</strong>（<code>features/batch_notify/</code> + <code>adapters/excel.py</code>）</summary>

  1. **openpyxl 輕量解析**：為維持程式體積與啟動速度，刻意不使用 pandas + numpy。
  2. **預覽降級**：若環境無 Outlook，自動降級開啟內建預覽視窗。

  </details>

### 7. 背景來電識別：pywinauto + 無焦點懸浮通知

- **痛點**：內部通訊軟體來電僅顯示分機，接電話後還要詢問廠區、部門、工號，不能快速進入主題。
- <details>
  <summary><strong>解決方案</strong>（<code>features/caller_id/monitor.py</code>）</summary>

  1. **Windows 桌面監看**：背景執行緒透過 pywinauto 週期性掃描桌面頂層視窗以偵測來電。
  2. **不搶焦點懸浮卡片**：於螢幕右上角顯示置頂卡片，數秒後自動關閉且不中斷當前鍵盤輸入。
  3. **隨時啟閉**：因原版的來電識別功能打擾較嚴重，故提供開關讓使用者自行決定是否使用。

  </details>

### 8. 量化效益儀表板：SQLite 持久化統計 + 外部權重係數

- **痛點**：本工具雖然感覺很有用，但缺乏客觀量化數據來評估實際效益與後續方向。
- <details>
  <summary><strong>解決方案</strong>（<code>features/dashboard/</code> + <code>adapters/storage.py</code>）</summary>

  1. **執行紀錄持久化**：每次自動化流程完成後皆將相關資訊寫入 `data/app.db` 的使用統計資料表。
  2. **權重係數換算**：透過 `data/settings.json` 的係數矩陣，計算節省分鐘數與開單數，帶給團隊正向激勵。

  - **延伸應用**：將係數由「節省時間」調整為「標準工時」，即可切換為統計各員工的工作負載。

  </details>

---

## 關鍵工程設計

<details>
<summary><strong>1. 自動化執行引擎與執行緒隔離</strong>：Playwright Sync FIFO 佇列、Async 多分頁池</summary>

- **主程式 Sync FIFO 佇列（`adapters/browser_worker.py`）**：
  1. **專屬背景執行緒**：解決 Playwright Sync API 無法跨執行緒呼叫、放主執行緒又會凍結 Tkinter GUI 的矛盾，同時跨任務複用同一份 `BrowserSession`，免於每次任務都重複進行登入流程。
  2. **序列化與斷線自癒（Self-Healing）**：所有任務經 FIFO 佇列依序執行並強制校驗執行緒 ID 親和性；每次開分頁前檢查連線狀態，即使使用者手動關閉 Edge，下次任務也會自動重建 Session。
  3. **非同步追蹤與優雅關閉**：透過 `Future` 搭配 GUI 輪詢回報進度；關閉程式時於背景執行緒排空佇列、取消未執行任務並依序釋放瀏覽器資源。
- **外部工具箱 Async 多分頁工作池（`tools/async_form_audit_demo.py`）**：
針對高 I/O 延遲的批次爬取作業，透過非同步瀏覽器引擎單次登入共享 Cookie，以非同步佇列驅動 1～10 個分頁併發抓取，在不干擾主程式 Sync Session 的前提下最大化吞吐量。

</details>

<details>
<summary><strong>2. 安全更新、封裝治理與向後相容</strong>：三階段自我更新狀態機、冷啟動封裝與設定遷移</summary>

- **非破壞性背景檢查（`adapters/update_checker.py`）**：
  - 於背景執行緒比對本機與更新包時間版本，回傳 6 種結構化狀態（最新版、有可用更新、缺版本紀錄、待完成更新、找不到來源、錯誤），經使用者確認後才啟動更新器並關閉主程式。
  - **更新來源覆寫優先序**：CLI `--source-zip` / `IT_SUITE_UPDATE_ZIP` > `data/settings.json` 中的 `update_source_zip`（免重編譯即可指向共用網路磁碟）> 預設 `released/ITRPASuite.zip`。
- **三階段自我更新（`tools/updater/updater.py`）**：解決 Windows 執行中的 `.exe` 無法覆蓋的問題。
  1. **Stage 1（安全區交棒）**：`_internal/updater.exe` 複製自身至應用程式根目錄安全區，以重試策略交棒後立即退出，解除 `_internal/` 鎖定。
  2. **Stage 2（Staging 驗證與原子切換）**：將更新 ZIP 複製至本機，完成雜湊與路徑安全校驗（詳見資安與合規防護設計）後，於 `.update_staging` 解壓並驗證 `ITRPASuite.exe` 與 `_internal/` 結構。接著將舊核心重命名備份為 `.bak`（附帶 10 次重試等待檔案鎖釋放），再將新版原子替換至正式路徑，**任一步驟發生例外皆立即自動還原（Rollback）舊版**。最後以原子寫入（暫存檔 + `fsync()` + 替換）記錄 `data/updating_version.txt` 並交棒新版更新器。
  3. **Stage 3（收尾與自動重啟）**：新版更新器原子更新 `data/version.txt`，並清理標記與 `.bak` 備份。隨後強制同步最新 `tools/tool_sdk.py` 與 `tools/_tool_template.py`（僅於不存在時植入示範工具，不覆蓋個人自訂腳本）。最後清除 PyInstaller bootloader 環境變數避免子行程污染，以獨立背景行程重啟新版主程式。
- **雙環境封裝與長期升級相容**：
  - **路徑隔離與冷啟動最佳化（`adapters/paths.py`、`scripts/app.spec`）**：切分唯讀封裝資源與可寫執行期目錄（`data/`、`tools/`）；主程式採用 `onedir` + `noarchive=True` + `upx=False` 免去啟動解壓開銷，並避免 UPX 破壞 DLL 簽章或觸發防毒誤報。
  - **設定深度合併與資料遷移（`adapters/storage.py`、`features/ticket_helper/service.py`）**：載入 `data/settings.json` 時將預設值與既有設定深度合併（含 12 項效益時間係數），升級新增欄位絕不覆蓋個人偏好；工單模板內建分類別名對照表，無痛相容舊版分類與群組名稱。

</details>

<details>
<summary><strong>3. 資安與合規防護設計</strong>：DPAPI 憑證綁定、Fail-Fast、XSS 消毒與封包校驗</summary>

1. **Windows DPAPI 憑證綁定與 Fail-Fast 隔離（`adapters/credentials_dpapi.py`）**：
   - 呼叫 Windows 原生 DPAPI 綁定當前登入帳號加密帳密，以暫存檔原子替換存於 `data/credentials.dat`，跨機或更換帳號皆無法解密。
   - 正式模式（`IT_SUITE_SANDBOX_MODE=false`）下，若憑證遺失、欄位缺漏或解密失敗，主程式與外部 SDK 皆立即拋錯中止，絕不靜默退回範例帳密。
2. **郵件 HTML 白名單消毒（`adapters/mailer.py`）**：
   - 基於標準庫 `HTMLParser` 實作標籤與屬性白名單消毒器，生成本地預覽頁前徹底移除 `<script>`、`<style>`、`<iframe>`、`<object>`、`<embed>`、`on*` 事件屬性與非 `http(s)/mailto/#` 協定連結，防範本地 XSS；所有暫存 HTML 預覽檔皆於程式結束時自動刪除。
3. **更新封包雙重防線與 TLS 嚴格校驗（`tools/updater/updater.py`、`tools/tool_sdk.py`）**：
   - 更新器以常數時間比對 **SHA-256 雜湊值**（自動讀取同目錄 `.sha256` 檔，或由 `--sha256` / `IT_SUITE_UPDATE_SHA256` 指定），並於解壓前逐一檢查壓縮成員，阻擋 `..`、絕對路徑與磁碟機代號（**Zip Slip 防護**）。
   - 外部工具 SDK 預設嚴格校驗 TLS 憑證，僅於內網自簽憑證環境由使用者明確開啟 `IT_SUITE_IGNORE_HTTPS_ERRORS=true`。

</details>

<details>
<summary><strong>4. 介面工程與互動體驗（UI / UX）</strong>：DPI 防抖縮放、深淺色自繪元件與人機邊界</summary>

- **Per-Monitor DPI 與 180ms 防抖縮放（`app/theme.py`、`app/main_window.py`）**：
  - 啟動前即啟用 Windows Per-Monitor DPI Awareness V2（並向下相容舊版 OS），避免高 DPI 螢幕模糊。
  - 以 1180×760 為基準解析度監看縮放事件，透過 **180ms 防抖（Debounce）** 與 **5% 量化級距**動態計算倍率（0.75×～2.00×），確保不同螢幕比例皆不裁切。
- **語意化深淺色主題與自繪元件（`app/widgets.py`）**：
  - 內建完整淺／深色主題，點擊側邊欄太陽／月亮圖示即可即時重繪全視窗與自繪 Canvas 元件（開關按鈕、捲軸、下拉選單、氣泡清單、無焦點來電懸浮卡、郵件預覽與確認對話框）。
- **人機協作安全邊界（Human-in-the-Loop）**：
  - 自動填表後刻意停留在送出前確認畫面供人工最終把關；若執行途中發生異常，保留當前瀏覽器分頁供人工接手免從頭重跑，兼顧高效率與零誤操作風險。

</details>

---

## 專案演進過程

| 版本 | 耗時 | 階段目標 | 關鍵技術轉折與落地成果 |
|---|---|---|---|
| **v1** | 3 天 | 概念驗證 | CLI 選單 + Selenium + PyAutoGUI；取得同事初步認可 |
| **v2** | 15 天 | 提升可用性 | 融入個人日常工作，但也面臨同事偏好請我代跑的推廣困境 |
| **v3** | 40 天 | 多人實用 | 鉤子功能生效，建立自動更新機制，正式轉型團隊工具 |
| **v4** | 45 天 | 工程化重構 | 以 Playwright 取代 Selenium，大幅降低維護成本 |
| **v5** | 35 天 | 轉型 GUI | 以 Tkinter / ttk 打造現代化極簡介面，進一步降低學習門檻 |
| **v6** | 現階段 | 開源沙盒化 | Clean-room 重製，作為自己的技術儲備與展示 |

<details>
<summary><strong>展開完整演進故事與實戰反思（v1 → v6 詳細脈絡）</strong></summary>

**v1：最小可行產品驗證（MVP，耗時 3 天）**
- **目標**：日常重複性作業耗時、耗神、易出錯，在最短時間內做出樣本以取得同事支持。
- **成果**：建立 CLI 命令列選單，以 Selenium 搭配 PyAutoGUI 處理資產借還流程。
- **反思與影響**：證明自動化潛力並獲同事認同，但在例外處理、穩定性上仍有明顯不足。

**v2：改善使用體驗、增加迭代效率（耗時 15 天）**
- **目標**：在快速迭代同時提升可用性，逐步融入個人日常工作。
- **成果**：重構程式碼，並建立初次啟動的自動初始化流程。
- **反思與影響**：工具開始具備真實產出，初期同事雖認可價值卻未親自上手，反而傾向把重複工作交給我代跑，這成為後續設計 Hook Feature 與降低學習門檻的重要契機。

**v3：實務部署、多人使用（耗時 40 天）**
- **目標**：從個人工具跨入多人實務部署，解決版本派發、環境相容性問題。
- **成果**：建立自動發佈與更新機制，並擴充更多常用功能。
- **反思與影響**：工具成為團隊幫手，同事實際使用後的回饋帶來更多靈感與盲點修正。

**v4：模組化、工程化重構（耗時 45 天）**
- **目標**：為 GUI 轉型打基礎，同時解決原架構難以解決的問題。
- **成果**：全面以 Playwright 取代 Selenium，徹底免去維護 msedgedriver 版本的痛點；拆分 UI 互動與自動化邏輯；建立外部工具箱與 SDK 機制避免主程式核心臃腫。
- **反思與影響**：Playwright 精簡的語法大幅提升與 AI 協作的開發效率；外部工具箱的設計有效激發同事的參與熱情，同時避免自己無法負擔大家的太多想法。

**v5：轉型 GUI 與 UI/UX 現代化（耗時 35 天）**
- **目標**：成為正式的 GUI 桌面程式，提供最低的學習門檻與最佳的使用體驗。
- **成果**：以 Tkinter / ttk 自訂極簡元件，建立非同步任務佇列與背景來電執行緒隔離，並以 SQLite 追蹤歷史操作與量化效益。
- **反思與影響**：GUI 化後專案複雜度大幅提升，AI 輔助讓個人開發模式仍能維持高完成度；簡單直覺的操作流程讓新人也能快速上手，成為多廠區日常工作的主力工具。

**v6：開源沙盒化（現階段）**
- **目標**：Clean room 重建可離線展示且符合業界工程標準的開源版本。
- **成果**：免連內網即可 100% 端對端驗證，並加入現代化品質與 CI 門檻。

</details>

<details>
<summary><strong>潛在擴展方向與技術展望</strong></summary>

- **單點重試與斷點續跑**：當企業系統出現異常時，針對失敗節點自動重試，減少人工介入。
- **視覺化時間排程分析**：延伸分析 SQLite 歷史紀錄中的工作量與時段分佈以協助排程。

</details>

---

## 快速開始與開發

**環境需求**：Windows 10/11 · Python 3.10+（以 uv 管理，鎖定 3.12）· Microsoft Edge（未安裝可改執行 `uv run playwright install chromium`）· Classic Outlook（選配，未安裝自動降級為內建預覽）。

```powershell
uv sync                      # 建立虛擬環境並同步依賴
uv run python main.py        # 啟動應用程式（自動掛載本機離線沙盒於 http://127.0.0.1:8000）
```

> 執行 [**start_demo_training.bat**](start_demo_training.bat) 會啟用慢動作模式，成為「可執行的標準 SOP」供新進人員學習。

- **極簡依賴**：除 Playwright、openpyxl、pywin32、pywinauto 外，全採 Python 標準庫。
- **品質驗證**：CI 自動化執行 Ruff、Mypy、pip-audit 與 **72 支測試**（unit / gui / e2e）。
- **一鍵打包**：雙擊 [**build_release.bat**](build_release.bat) 即可編譯打包並產出 `.sha256` 校驗檔。

<details>
<summary><strong>常用環境變數組態</strong>（完整清單見 <code>.env.example</code>）</summary>

| 環境變數 | 預設值 | 用途說明 |
|---|---|---|
| `IT_SUITE_SANDBOX_MODE` | `true` | `true` 允許沙盒範例帳密；`false` 進入正式模式（缺憑證或解密失敗立即報錯） |
| `IT_SUITE_SANDBOX_URL` | `http://127.0.0.1:8000` | 本機沙盒位址，埠號衝突時自動遞增避讓 |
| `IT_SUITE_SLOW_MO` | `0` | Playwright 慢動作延遲（毫秒，展示／教學建議設為 `400`～`600`） |
| `IT_SUITE_UPDATE_ZIP` | `released/ITRPASuite.zip` | 覆寫自動更新來源壓縮包路徑（可搭配 `IT_SUITE_UPDATE_SHA256`） |

</details>

<details>
<summary><strong>專案目錄樹</strong></summary>

```plaintext
it-rpa-suite/
├── main.py                  # 主程式進入點
├── pyproject.toml           # 套件依賴與工具設定
├── start_demo_training.bat  # 慢速展示／新人訓練啟動腳本
├── build_release.bat        # 一鍵打包發佈腳本
├── scripts/                 # PyInstaller 封裝與發佈腳本
├── assets/                  # 預設種子設定、範例報表與圖示
├── src/it_rpa_suite/        # 主程式套件（View / Service / Adapter 分層）
│   ├── app/                 # GUI 框架、深淺色主題與自繪元件
│   ├── features/            # 業務模組（各功能 View + Service）
│   ├── adapters/            # 底層配接器（Playwright、DPAPI、SQLite、Excel、Mailer 等）
│   └── mock_server/         # 內建離線企業沙盒伺服器
├── tools/                   # 外部工具箱（SDK、開發範本、範例腳本）與獨立更新器（updater/）
└── tests/                   # 單元、GUI 與端對端測試（unit / gui / e2e）
```

</details>

---

## License

本專案採 [MIT License](LICENSE) 授權。
