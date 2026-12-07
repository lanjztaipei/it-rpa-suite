# IT RPA Suite (企業 IT 維運自動化套件)

[![CI](https://github.com/lanjztaipei/it-rpa-suite/actions/workflows/ci.yml/badge.svg)](https://github.com/lanjztaipei/it-rpa-suite/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green)

**Code-First Attended RPA Suite (GUI)** : 在不改動企業原有系統的前提下，串聯公司多個網頁系統、windows 桌面通訊軟體、Excel 報表與 Outlook 郵件，將高重複、易出錯的人工作業轉化為高效率的自動化流程。

**實務落地與量化成效**

1. 個人從零開始迭代，演進 6 個大版本，導入 3 個廠區，共 8 位同事的日常實務使用。

2. 由 SQLite 效益儀表板追蹤執行紀錄，每人節省 20+ 小時工時／月

## 系統架構圖

嚴格採用 **View / Service / Adapter** 分層設計，搭配 **執行緒與子行程隔離架構**，兼顧 GUI 流暢度、Playwright 執行緒親和性與外掛擴充彈性。**內建離線沙盒，可 100% 完整體驗**。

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

**技術棧**：Python、Playwright (Sync / Async)、Tkinter / ttk、pywinauto、pywin32 (DPAPI / Outlook COM)、openpyxl、SQLite、PyInstaller、Pytest / Ruff / Mypy、uv + GitHub Actions CI

---

## 介面與實機展示

### A. 全介面導覽展示（淺色／深色雙主題）

https://github.com/user-attachments/assets/f0f72952-9f7d-412a-baa2-2933ff3c80fe

### B. 部分功能展示：跨系統網頁操作(慢動作) + 中途背景來電識別 + 自動郵件撰寫

https://github.com/user-attachments/assets/2f6cd1f1-86fb-43a7-84fc-5c939fea72d6

---

## A. 專案背景（企業 IT 現場痛點）

在大型多廠區企業中，IT 日常維運長期面臨三大結構性瓶頸：

1. **系統破碎、資訊孤島**：一項日常任務往往須在資產管理、人事異動、企業電話簿、電信分機、網路存取控制等3～5 套老舊系統間來回切換，中間若有未知來電則更顯混亂。
2. **容錯率低、時間浪費**：規則高度制式化，尤其新人到職（ex: 週二上午）與離職高峰（ex: 週五下午）要面臨排隊與情緒壓力，不但容易發生失誤，也浪費所有人的時間。
3. **績效失真、隱形成本**：開立服務台工單步驟繁瑣導致同仁無意願逐筆記錄，團隊真實工作負載無法量化，主管難以從數據看見人力投入的效果與缺口，多次開會宣導仍無效果。

---

## B. 功能模組介紹(未核對)

<details>
<summary>1. [專案起源] 設備借用、歸還與保管人查詢（輸入意圖即時判定 & UI變化）</summary>

- **定位**：每次大改版最先落地的核心模組。
- **業務痛點**：
  - 借用設備需逐筆輸入工號與資產編號，且桌機／筆電需額外維護電腦名稱、網路模式與端點資安防護狀態。
  - 維修需聯絡保管人時，得先查資產系統拿到工號，再到企業電話簿反查分機。
  - 歸還最繁瑣：同仁櫃檯還機常未提供原保管人工號，工程師需先以資產編號查詢、點進新分頁明細抄出工號，再回歸還頁輸入工號勾選入庫。
- **解決方案（`features/asset_loan/`）**：
  1. **單表單即時輸入意圖判定**：無需手動切換分頁或模式，系統於鍵入當下即時監聽資產筆數與第二欄內容，動態更新作業意圖預覽與狀態色標——僅 1 筆資產且第二欄留白即判為**歸還與保管人聯查**（多筆留白則即時提示僅限單筆）、6 位數字或 `REQ-xxxxxx` 即判為**專案長借**、其餘英數工號即判為**短期借用**。
  2. **資產首碼即時判斷**：依正規化後 6 碼首碼（1 桌機、2 螢幕、3 筆電）自動判定設備類型與需帶入的資安欄位設定（電腦名稱、企業內網區、端點防護啟用）。
  3. **事前防呆與人工覆核**：送交瀏覽器前即驗證長度、格式與重複項目；填寫完畢後刻意停留在送出前確認畫面供人工最後把關，若途中異常則保留頁面供人工接手。
- **UX 與工程細節**：
  - **極簡輸入與前綴自動補齊（全域單手鍵盤流實作）**：單筆作業只需數字鍵與 Enter，免打 `IT-` 或 `EMP` 前綴（`300001` 自動補為 `IT-300001`、`101` 自動補為 `EMP101`），且免按 Tab 切換欄位。
  - **多筆膠囊清單**：連續輸入資產編號按 Enter 即生成可個別點擊移除的標籤膠囊，並於區塊標題旁提供 ! 懸浮提示。
  - **自動清理過渡分頁**：完成新分頁明細擷取後自動關閉暫存分頁，僅保留最終工作頁面，降低瀏覽器雜亂度。

</details>

<details>
<summary>2. [鉤子功能] 員工入職出庫與離職全套辦理（離職 15 分鐘 → 5 分鐘｜動態表單 + Outlook 降級）</summary>

- **定位**：最容易吸引團隊開始使用工具的「鉤子功能（Hook Feature）」，將離職全套辦理時間由 **15 分鐘縮短至 5 分鐘**。
- **業務痛點**：
  - **新人到職**集中於週二上午，出庫時除了主機還須手動加配滑鼠、耳機、網路線、鍵盤、IP 話機，並逐一移除系統預設產生的冗餘項目（如背包、電腦鎖）。
  - **員工離職**集中於週五下午且情緒通常較急迫，工程師須在排隊壓力下依序操作人事系統查核表、資產系統確認繳回設備與配件、電信系統查詢與回收分機，最後手動排版 HTML 表格信件通報權限單位停權。
- **解決方案（`features/onboarding/`）**：
  1. **四系統一鍵串聯**：自動串接資產出庫、人事離職系統、資產歸還與電信分機管理系統，同樣落實事前驗證、人工最終確認與失敗保留分頁。
  2. **動態表單與配件自動帶入**：入職輸入電腦資產編號時即時偵測——桌機（1 開頭）自動展開螢幕編號欄位並加配螢幕與鍵盤；筆電（3 開頭）自動隱藏螢幕欄位，將輸入步驟由 4 步精簡為 3 步，並自動清除預設冗餘項目與帶入標準配件（滑鼠、耳機、網路線及選配 IP 話機）。
  3. **跨系統 HTML 彙整與郵件草稿降級**：自動擷取人事離職查核表 HTML，組裝標準權限停用通知信並於背景執行緒透過 Outlook COM 建立草稿；若環境無 Classic Outlook 則自動降級開啟內建預覽視窗，支援純文字檢視與經白名單消毒後的瀏覽器完整 HTML 預覽。
- **UX 權衡與細節**：
  - **全程免滑鼠操作**：單手以數字鍵、**左右方向鍵**（切換 PC/NB 或 Y/N 單選）與 Enter 即可完成輸入。
  - **刻意保留雙分頁設計**：雖然邏輯上可將入職與離職壓縮進同一張表單（例如申請單號留白即切換離職），但考量本模組是團隊上手的 Hook Feature，清楚直覺的雙分頁比極端壓縮介面更能降低初期推廣阻力。

</details>

<details>
<summary>3. [老式系統穿透] 網路權限開通 NAC（雙層 iframe + Popup 攔截）</summary>

- **業務痛點**：企業內部 NAC 網路存取控制系統常為老式多層 `<iframe>` / frameset 架構（早期版本一度只能引入 OpenCV 圖像識別處理），且桌機（單一有線網卡）與筆電（有線 + 無線雙網卡）處理步驟不同，人工需先至資產系統查詢 MAC Address 再複製貼上逐一放行。
- **解決方案（`features/nac_access/`）**：
  1. **跨系統自動反查 MAC**：輸入資產編號即預覽解鎖模式（1 開頭單網卡 Wired MAC、3 開頭雙網卡 Wired + Wi-Fi MAC）；執行時自動赴資產系統擷取所有對應 MAC 並關閉暫存明細分頁。
  2. **雙層 Frame 穿透定位**：在 NAC 主控台自動切換至左側導覽頁框搜尋 MAC，再定位右側主內容頁框檢查既有存取政策。
  3. **彈出視窗攔截與批次授權**：透過 Playwright 攔截「變更存取權限」彈出視窗，自動選取「IT 維修放行（Repair Access）」並送出套用，一次完成單／雙網卡授權。

</details>

<details>
<summary>4. [合規與報表] 批量信件通知（下載攔截 + 純 openpyxl 輕量解析 + BCC 防紀錄外洩）</summary>

- **定位**：實務上**單次節省最多時間**的功能，並透過強制密件副本（BCC）保護同仁隱私。
- **業務痛點**：定期追蹤短期借用逾期設備（> 3 天）時，須手動登入報表中心匯出 Excel、逐欄篩選所在廠區、筆電類別與借用用途並去重，最後貼入 Outlook 寄送催還信；不僅耗時，也容易漏寄或**誤將名單填入收件人（To）／副本（CC）而洩漏同仁借用紀錄**。
- **解決方案（`features/batch_notify/` + `adapters/excel.py`）**：
  1. **廠區持久化記憶**：透過下拉選單選擇廠區（6 個廠區選項）後自動寫入 `data/settings.json`，下次開啟免重複選取。
  2. **自動化報表下載與檔案鎖定防護**：透過 Playwright 攔截報表中心匯出的 .xlsx 並存至 `data/downloads/`；覆蓋舊檔前若偵測到檔案正被 Excel 開啟（權限鎖定錯誤），立即給出明確指引。
  3. **純 openpyxl 輕量解析引擎**：刻意不引入龐大的 pandas，以唯讀串流模式讀取並於結束時強制關閉檔案 handle 防 Windows 鎖檔；檢核必要工作表與欄位完整性後，篩選符合條件之 Email 並大小寫無關去重。
  4. **強制 BCC 密件副本草稿與擴充版面**：自動建立安全 HTML 轉義的 **BCC** 催還草稿（支援 Outlook COM 與內建預覽降級），並記入 SQLite KPI。UI 採 1×3 宣告式卡片規格，已預留「端點防毒合規提醒」與「設備保固即將到期」擴充位。

</details>

<details>
<summary>5. [累積省時最多] IT 服務台批量開單（模板管理 + <code>OO</code> 佔位符游標精準聚焦）</summary>

- **定位**：實務上**累積節省最多時間**的功能，大幅改善團隊工時統計失真問題並提升部門帳面績效，讓主管從客觀數據看見團隊真實負載。
- **業務痛點**：每件日常維運理論上皆須於服務台開立工單，但每張單都需填寫請求人信箱、類型（故障需求／例行作業）、分類、子分類、細項、廠區、指派技術員、主旨與 `<iframe>` 富文本解決方案，繁瑣到同仁不願逐筆紀錄。
- **解決方案（`features/ticket_helper/`）**：
  1. **模板庫管理**：資料持久化於 `data/ticket_templates.json`（首次啟動自預設模板植入，原子寫入並具舊分類別名相容），支援三大分組（例行事項、設備相關、申請相關）以及新增、編輯、複製、刪除與上下排序。
  2. **多選批次佇列與 `OO` 佔位符機制**：可一次勾選多張模板送入佇列。請求人信箱或主旨支援 `OO` 動態標記（如 empOO@enterprise.local、IT-OO電腦硬體檢測）；批次送出前逐張彈出確認對話框，自動移除第一個 `OO` 並將輸入游標精準定位於該索引，工程師只需直接鍵入工號或資產編號按 Enter 即可放行，隨後由 Playwright 自動填入所有下拉選單與 `<iframe>` 富文本解決方案。

</details>

<details>
<summary>6. [桌面 UIA 監聽] 背景來電即時身分識別（pywinauto + 無焦點懸浮通知）</summary>

- **業務痛點**：內部通訊軟體來電彈窗僅顯示分機或簡短代號，工程師在未知來電者身分下容易猶豫漏接；若臨時開網頁查電話簿，往往還沒查到電話就掛斷了。
- **解決方案（`features/caller_id/monitor.py`）**：
  1. **Windows 桌面 UIA 監看與防連發去重**：背景 daemon 執行緒透過 pywinauto（UIA backend）每 0.75 秒掃描桌面頂層視窗，偵測標題含 Incoming Call、來電通知、來電自 之視窗（排除自身程式視窗避免遞迴觸發），並以視窗句柄與來電代號組合去重，避免同一通來電重複連發通知。
  2. **多規則文字清洗與目錄 API 反查**：從視窗標題與控制項樹擷取候選文字，依序匹配括號內分機／工號、已知前綴剝除或 5 碼分機規則，即時查詢 `/api/directory` 取得員工完整資料。
  3. **不搶焦點懸浮卡片**：安全切回 UI 主執行緒後，於螢幕右上角顯示無邊框置頂卡片（姓名、工號、部門、職稱、分機／座位與直屬主管），8 秒自動關閉且不中斷當前鍵盤輸入，同時記入來電識別 KPI。
  4. **隨時啟閉與離線同框模擬測試**：側邊欄底部提供開關與「**📞 觸發模擬來電**」按鈕；模擬來電視窗刻意定位於螢幕**右下角**，與右上角懸浮通知卡片完美同框不遮擋。

</details>

<details>
<summary>7. [團隊賦能與 AI 協作] 個人自訂工具箱、標準 SDK 與高併發 Async 實戰案例</summary>

- **業務痛點**：部分自動化需求處於 POC 階段、屬一次性專案（如大規模廠區搬遷）或僅少數人使用，直接寫進主程式會讓核心介面臃腫且拉長發佈週期。
- **解決方案（`features/toolbox/` + `tools/`）**：
  1. **動態掃描與隔離執行**：遞迴掃描 `tools/` 目錄下的 .py 與 .exe（自動排除更新器、SDK、範本與快取目錄），點擊即於獨立終端視窗啟動，並自動注入沙盒網址與專案根目錄環境變數。
  2. **共用標準 SDK（`tools/tool_sdk.py`）**：內建根目錄與下載目錄定位、DPAPI 憑證解密、沙盒自動探測與內嵌啟動，以及同步與非同步雙瀏覽器 Context Manager（自動回收資源並支援慢動作延遲與 TLS 設定）。
  3. **AI-Friendly 開發範本（`tools/_tool_template.py`）**：將「SDK 匯入區」與「業務邏輯實作區」清楚切分，讓非程式背景同事也能複製範本並借助 AI 撰寫業務區程式碼快速擴充獨立腳本；主程式透過三階段更新器升級時，自動同步新版 SDK 與範本而不覆蓋使用者自訂腳本。
- **兩個實戰內建範例**：
  - **30 分鐘救火案例 — 電信分機自動選號與開通（`tools/ext_provision_demo.py`）**：因應大量同仁轉廠需求，依託既有 SDK 僅花 **30 分鐘**即完成自動化腳本——依廠區前綴（502）篩選可用分機、自動跳過末兩碼重複的號碼（如 50200、50222，選取 50234）並完成員工綁定與 Softphone / 實體話機 MAC 設定，將原估 **1 週**工作量壓縮至 **1 天**完成。
  - **高併發案例 — 非同步電子表單批次稽核（`tools/async_form_audit_demo.py`）**：單次登入共享 BrowserContext、驅動 1–10 個可調式併發分頁池、跨 `<iframe>` 擷取 `<select>` 與 `<textarea>` 欄位，搭配非同步鎖保護單行終端進度條並以 openpyxl 不覆蓋原檔輸出至 `data/downloads/`，將大量表單爬取耗時縮短至同步版本的 **約 30%**。

</details>

<details>
<summary>8. [數據驅動管理] 量化效益儀表板（SQLite 持久化統計 + 外部權重係數）</summary>

- **業務痛點**：IT 日常維運常成為「隱形成本」，團隊「有做事卻難以量化」，主管難以從客觀數據掌握產出與自動化投資報酬率。
- **解決方案（`features/dashboard/` + `adapters/storage.py`）**：
  - 每次自動化流程完成（含背景來電辨識與批量報表催還）皆寫入 `data/app.db` 的使用統計資料表（具備月份查詢索引）。
  - 透過外部化設定檔 `data/settings.json` 的權重係數矩陣（涵蓋 12 種作業係數，且升級時自動深度合併），動態加權計算「上月 vs. 本月節省分鐘數」與「上月 vs. 本月自動化開單數」並排呈現在首頁 2 張對比 KPI 卡片上，帶給團隊直觀的正向激勵。
  - **延伸應用**：只需將係數由「每次節省時間」調整為「標準工時權重」，同一套統計引擎即可無縫從「自動化效益追蹤」切換為「團隊實際工作負載統計」。

</details>

---

## C. 關鍵工程設計(未核對)

<details>
<summary>[併發與自癒] Playwright 雙執行架構：Sync FIFO 佇列、Session 自癒與 Async 多分頁池</summary>

- **為何需要專屬執行緒（`adapters/browser_worker.py`）**：
  - Playwright Sync API 底層依賴 greenlet 並與建立它的作業系統執行緒強制綁定，跨執行緒操作會直接報錯；若跑在 Tkinter 主執行緒又會凍結 GUI。同時每次作業重開瀏覽器並重新登入會嚴重拖慢效率。
- **主程式設計（Sync FIFO + Lazy Init + Self-Healing）**：
  1. **延遲啟動（Lazy Initialization）**：應用程式啟動時僅開啟 AutomationWorker 背景執行緒，GUI 可瞬間開啟；直到送出第一筆任務才啟動 Microsoft Edge 並共用同一份 BrowserSession 與登入 Cookie。
  2. **序列化佇列與親和性防線**：所有任務經 FIFO 佇列依序執行，並強制檢查執行緒 ID 親和性，杜絕多任務同時競爭瀏覽器狀態。
  3. **斷線自癒（Self-Healing）與防干擾調校**：每次開分頁前檢查瀏覽器連線狀態——即使使用者不小心手動關閉 Edge，下一次任務也會自動重建 BrowserSession 而無需重開主程式；啟動參數刻意關閉 Edge 原生翻譯提示與下載泡泡避免元素被遮擋，並透過防重複綁定的對話框監聽器統一自動處理原生 JS 彈窗（alert / confirm / prompt）。
  4. **非同步回傳、失敗保留與優雅關閉**：任務透過 Future 非同步追蹤並由 GUI 輪詢進度；業務執行失敗時刻意保留當前瀏覽器分頁供人工接手，免從頭重跑；程式關閉時於背景執行緒排空佇列、取消未執行任務並依序釋放瀏覽器資源。
- **獨立工具箱設計（Async Multi-Tab Worker Pool）**：
  - 針對高 I/O 延遲的批次表單爬取（`tools/async_form_audit_demo.py`），透過非同步瀏覽器引擎執行單次登入共享驗證 Cookie 後，以非同步佇列驅動 1–10 個分頁併發抓取，在不干擾主程式 Sync Session 的前提下最大化吞吐量。

</details>

<details>
<summary>[維運與更新] 三階段自我更新狀態機：背景檢查、SHA-256、Staging 備份與自動回滾</summary>

- **核心難題**：Windows 會鎖定執行中的 .exe 與載入中的 DLL，應用程式無法原地覆蓋自身；且更新過程若遇網路中斷、ZIP 損毀或遭竄改，極易造成用戶端程式損毀。
- **非破壞性前景檢查（`adapters/update_checker.py`）**：
  - 點擊側邊欄「**檢查更新**」時，先於背景執行緒比對本機 `data/version.txt`、`data/updating_version.txt` 與更新包修改時間，回傳 6 種結構化狀態（最新版、有可用更新、缺版本紀錄、待完成更新、找不到來源或錯誤）。唯有確認需要升級且經使用者同意後，才啟動獨立更新器並關閉主程式。
- **三階段自我更新狀態機（`tools/updater/updater.py`）**：
  1. **Stage 1（準備交棒）**：`_internal/updater.exe` 複製自身至應用程式根目錄安全區（Safe Zone），以重試策略啟動安全區副本交棒後立即退出，解除 `_internal/` 目錄鎖定。
  2. **Stage 2（驗證與安全切換）**：安全區副本將更新來源 ZIP 複製至本機後依序執行：
     - **SHA-256 完整性校驗**：自動讀取同目錄 `.sha256` 校驗檔（或 `--sha256` / `IT_SUITE_UPDATE_SHA256`），以常數時間比對雜湊值。
     - **Staging 隔離解壓與驗證**：於暫存區 `.update_staging` 執行 Zip Slip 安全解壓，並驗證 `ITRPASuite.exe` 與 `_internal/` 結構完整。
     - **舊核心備份與自動回滾**：將舊版 `_internal/` 與 `ITRPASuite.exe` 重命名備份為 `.bak`（附帶 10 次重試等待 Windows 釋放檔案鎖，若主檔仍被鎖定會還原備份），再將 Staging 切換上位；**切換過程若發生任何例外，立即觸發自動回滾還原舊版**。
     - 以原子寫入（寫入暫存檔＋`fsync()`＋替換）記錄 `data/updating_version.txt` 後交棒給新版 `_internal/updater.exe`。
  3. **Stage 3（收尾與重啟）**：新版更新器原子寫入 `data/version.txt`、清理更新中標記、安全區副本與 `.bak` 備份；強制同步最新 `tools/tool_sdk.py` 與 `tools/_tool_template.py`（並僅於不存在時植入示範工具，不覆蓋同事自訂腳本）；最後清除 PyInstaller bootloader 環境變數避免子行程環境污染，以獨立背景程序自動重啟新版 `ITRPASuite.exe` 並自動關閉終端視窗。
- **更新來源覆寫優先順序**：CLI `--source-zip` / `IT_SUITE_UPDATE_ZIP` > `data/settings.json` 中的 `update_source_zip`（免重新打包即可指向共用網路磁碟）> 預設 `released/ITRPASuite.zip`。

</details>

<details>
<summary>[企業資安] 縱深防禦設計：Windows DPAPI、Fail-Fast、HTML 白名單防 XSS 與 Zip Slip</summary>

1. **Windows DPAPI 本機帳號綁定憑證庫（`adapters/credentials_dpapi.py`）**：
   - 呼叫微軟原生 DPAPI 依當前 Windows 登入者密鑰加密帳密，並以暫存檔原子替換存於 `data/credentials.dat`（更新器版本狀態檔更進一步搭配 `fsync()` 確保落盤）。即使憑證檔遭複製到他機或其他帳號，皆無法解密。
2. **正式模式 Fail-Fast 安全隔離**：
   - 當 `IT_SUITE_SANDBOX_MODE=false` 時，若憑證檔遺失、欄位缺漏或 DPAPI 解密失敗，主程式與外部 SDK 皆立即拋出錯誤並中止流程，絕不靜默退回內建測試帳密。
3. **郵件 HTML 白名單消毒與暫存檔清理（`adapters/mailer.py`）**：
   - 內建基於標準庫 HTMLParser 的安全消毒器，在生成本地瀏覽器預覽頁前嚴格套用標籤與屬性白名單，完整剝除 `<script>`、`<style>`、`<iframe>`、`<object>`、`<embed>`、所有 `on*` 事件屬性與非 http(s)/mailto/# 協議之連結，防範跨系統爬取內容引發本地 XSS；所有暫存 HTML 預覽檔皆於程式結束時自動刪除。
4. **Outlook COM 執行緒安全與 BCC 合規防洩漏**：
   - 背景執行緒呼叫 Outlook COM 時以成對的初始化與釋放機制確保 STA 執行緒安全；批量催還郵件強制將同仁名單填入 BCC 密件副本，杜絕誤填 To/CC 造成內部借用紀錄外洩。
5. **更新套件雙重防護與 TLS 預設嚴格校驗**：
   - 更新器結合 **SHA-256 校驗**與 **Zip Slip 路徑穿越防線**（逐一檢查壓縮成員，阻擋 `..`、絕對路徑與磁碟機代號）；外部工具 SDK 預設嚴格校驗 TLS 憑證，僅於內網自簽憑證環境由使用者顯式開啟 `IT_SUITE_IGNORE_HTTPS_ERRORS=true`。

</details>

<details>
<summary>[離線測試基礎設施] 內建離線企業沙盒（MockEnterpriseServer 10+ 模擬端點與獨占埠號避讓）</summary>

- **架構（`src/it_rpa_suite/mock_server/`）**：
  - 採用獨占埠號的多執行緒 HTTP 伺服器，在 Windows 上刻意停用埠號重用並啟用獨占綁定，同時跨 IPv4 與 IPv6 探測可用埠號；預設綁定 http://127.0.0.1:8000，若被佔用則自動依序避讓至 8000–8020（最終退回系統隨機埠）並自動寫入 `IT_SUITE_SANDBOX_URL`。
- **完整模擬的企業系統端點**：
  - **資產管理系統**：`/portal/assets/issue`（出庫）、`/portal/assets/return`（歸還）、`/portal/assets/search`（查詢）、`/portal/assets/detail`（新分頁明細）
  - **企業員工電話簿**：`/portal/directory`（網頁查詢）、`/api/directory`（來電識別 JSON API）
  - **人事與電信系統**：`/portal/hr/offboarding`（離職查核表）、`/portal/telecom/extensions`（分機查詢與配發）
  - **網路存取控制 (NAC)**：`/network/console`、`/network/nav_frame`、`/network/main_frame`、`/network/edit_popup`（完整雙層 `<iframe>` + 彈窗授權流程）
  - **IT 服務台**：`/servicedesk/new`（支援事故與例行模式與 `<iframe>` 富文本編輯器）
  - **報表中心**：`/portal/reports/borrow-overdue`、`/portal/reports/borrow-overdue/download`（提供 .xlsx 檔案下載）
  - **電子表單稽核系統**：`/portal/forms/login`、`/portal/forms/view`、`/portal/forms/frame`（支援 `IT_SUITE_MOCK_FORM_DELAY_MS` 模擬伺服器延遲，預設 40 ms，用於實測非同步併發效能）

</details>

<details>
<summary>[桌面 UI 與向後相容] Per-Monitor DPI 防抖縮放、深淺色主題、設定深度合併與封裝治理</summary>

- **Per-Monitor DPI 與 180ms 防抖縮放（`app/theme.py` + `app/main_window.py`）**：
  - 啟動前即啟用 Windows Per-Monitor DPI Awareness V2（並依 OS 版本向下相容），避免高 DPI 螢幕模糊。
  - 以 1180×760 為基準解析度監聽視窗縮放事件，透過 **180ms 防抖（Debounce）** 與 **5% 量化級距**動態計算縮放倍率（支援 0.75×～2.00×），確保不同螢幕比例皆不裁切。
- **語意化深淺色主題與自繪元件（`app/widgets.py`）**：
  - 內建完整的淺色與深色語意色票，點擊側邊欄頂部太陽／月亮圖示即可即時重繪全視窗與自繪 Canvas 元件（開關按鈕、現代化捲軸、下拉選單、膠囊標籤清單、無焦點來電懸浮卡、郵件預覽與確認對話框）。
- **多人長期升級的向後相容設計**：
  - **設定檔深度合併（`adapters/storage.py`）**：載入設定時會將預設值與使用者既有 `data/settings.json` 深度合併（包含 12 項效益時間係數），版本升級新增設定時絕不覆蓋個人偏好。
  - **工單模板分類別名遷移（`features/ticket_helper/service.py`）**：內建分類別名對照表，無痛相容舊版工單分類與群組名稱。
  - **雙環境路徑隔離與冷啟動封裝最佳化（`adapters/paths.py` + `scripts/app.spec`）**：清楚切分唯讀封裝資源與可寫執行期目錄（`data/`、`tools/`）；主程式採用 `onedir` + `noarchive=True` + `upx=False` 免去啟動解壓開銷以提升冷啟動速度，並兼顧避免 UPX 破壞 DLL 簽章或觸發防毒誤報。

</details>

<details>
<summary>[全域 UX 與互動設計] 單手鍵盤流、即時意圖偵測與人機安全邊界</summary>

- **全域單手鍵盤流（免滑鼠純鍵盤工作流）**：
  - **設計動機**：IT 現場工程師常需一邊接聽電話、拿取設備或操作條碼槍，因此全系統高頻模組皆貫徹「右手純鍵盤即可完成全流程」的互動準則。
  - **跨模組一致規範**：
    - **極簡鍵入與前綴自動補齊**：僅需輸入純數字與 Enter，系統自動補齊 `IT-`、`EMP` 等前綴並免按 Tab 切換欄位。
    - **鏈式 Enter 推進與方向鍵切換**：以 Enter 連續加入膠囊清單或推進／放行確認框，並以左右方向鍵快速切換 PC/NB 或 Y/N 單選。
    - **`OO` 佔位符游標精準聚焦**：批量開單確認框自動移除第一個 `OO` 並將輸入游標精準定位於該索引，直接鍵入編號按 Enter 即可放行。
- **即時輸入意圖偵測與事前防呆**：
  - 透過輸入欄即時監聽，於鍵入當下立即判定作業意圖（如歸還聯查／專案長借／短期借用）或展開對應動態欄位（如桌機自動展開螢幕欄），並以狀態色標即時回饋，免去手動切換模式與送出後才報錯的成本。
- **人機協作安全邊界（Human-in-the-Loop）**：
  - 採「事前格式驗證 → 自動填表後刻意停留在送出前確認畫面供人工最終把關 → 途中異常保留瀏覽器分頁供人工接手」的三段式設計，兼顧高效率與零誤操作風險。

</details>

---

## D. 專案演進過程

本專案並非單純的展示品，而是源於真實企業 IT 現場需求，自己利用空閒時間打造，從個人自動化腳本一路演進為跨廠區團隊生產力工具，並完成去敏化與工程化升級的真實世界專案：

| 版本 | 耗時 | 階段目標 | 關鍵技術轉折與落地成果 |
|---|---|---|---|
| **v1** | 3 天 | 概念驗證 | CLI 選單 + Selenium + PyAutoGUI；3 天取得同事初步認可 |
| **v2** | 15 天 | 提升可用性 | 融入個人日常工作，但也面臨同事偏好請我代跑的推廣困境 |
| **v3** | 40 天 | 多人實用 | 鉤子功能生效，建立自動更新機制，正式轉型團隊工具 |
| **v4** | 45 天 | 工程化重構 | 以 Playwright 取代 Selenium，大幅降低維護成本|
| **v5** | 35 天 | 轉型 GUI | 以 Tkinter/ttk 打造現代化極簡介面，進一步降低學習門檻 |
| **v6** | 迭代中 | 開源沙盒化 | clean room 重製，做為自己的技術儲備與展示 |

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
- **成果**：新增自動發佈與更新機制、新增更多常用功能。
- **反思與影響**：工具成為團隊幫手，同事實際使用後的回饋帶來更多靈感與盲點修正。

**v4：模組化、工程化重構（耗時 45 天）**
- **目標**：為 GUI 轉型打基礎，同時解決原架構難以解決的問題。
- **成果**：全面以 Playwright 取代 Selenium，徹底免去維護 msedgedriver 版本的痛點；拆分 UI 互動與自動化邏輯；建立外部工具箱與 SDK 機制避免主程式核心臃腫。
- **反思與影響**：Playwright 精簡的語法大幅提升與 AI 協作的開發效率；外部工具箱的設計有效激發同事的參與熱情，同時避免自己無法負擔大家的太多想法。

**v5：轉型 GUI 與 UI/UX 現代化（耗時 35 天）**
- **目標**：成為正式的 GUI 桌面程式，提供最低的學習門檻與最佳的使用體驗。
- **成果**：以 Tkinter/ttk 自訂極簡元件，建立非同步任務佇列與背景來電執行緒隔離，並以 SQLite 追蹤歷史操作與量化效益。
- **反思與影響**：GUI 化後專案複雜度大幅提升，AI 輔助讓個人開發模式仍能維持高完成度；簡單直覺的操作流程讓新人也能快速上手，成為多廠區日常工作的主力工具。

**v0.6.0：開源沙盒化（現階段）**
- **目標**：Clean room 重建可離線展示且符合業界工程標準的開源版本。
- **成果**：免連內網即可 100% 端對端驗證，並加入現代化品質與 CI 門檻。

</details>
&nbsp;

**潛在擴展方向與技術展望**

- **單點重試與斷點續跑**：當企業系統出現異常時，針對失敗節點自動重試，減少人工介入。
- **可視化時間排程分析**：延伸分析 SQLite 歷史紀錄中的工作量與時段分佈以協助排程。

---

## 快速開始與開發

**環境需求**：Windows 10/11 · Python 3.10+（以 uv 管理，鎖定 3.12）· Microsoft Edge（未安裝可改執行 `uv run playwright install chromium`）· Classic Outlook（選配，未安裝自動降級為內建預覽）。

```powershell
uv sync                      # 建立虛擬環境並同步依賴
uv run python main.py        # 啟動應用程式（自動掛載本機離線沙盒於 http://127.0.0.1:8000）
```

> 執行 [**start_demo_training.bat**](start_demo_training.bat) 會啟用慢動作模式，成為「可執行的標準 SOP」供新進人員學習。

- **極簡依賴**：除 playwright, openpyxl, pywin32, pywinauto外，全採 Python 標準庫。
- **品質驗證**：CI 自動化執行 Ruff、Mypy、pip-audit 與 **70 支測試**（unit / gui / e2e）。
- **一鍵打包**：雙擊 [**build_release.bat**](build_release.bat) 即可編譯打包並產出 `.sha256` 校驗檔。

<details>
<summary><strong>進階體驗與組態（啟動後 4 步驟驗證指南／11 項環境變數）</strong></summary>

**啟動後 4 步驟功能驗證指南**

1. **首次啟動與憑證加密驗證**
   - 首次啟動且尚未建立 `data/credentials.dat` 時，主程式會自動導向「**系統憑證設定**」。
   - 沙盒環境可直接點擊「**🎲 填入範例資料**」並按下「**儲存憑證資料**」（或自行輸入符合 Email 格式之測試帳密，例如 test@enterprise.local）。
   - 憑證透過 Windows DPAPI 與當前 Windows 登入帳號強制綁定，更換使用者帳號時需重新設定。
2. **基礎跨分頁自動化驗證（設備借用歸還）**
   - 確認視窗底部狀態列右側顯示沙盒網址（如 Sandbox: http://127.0.0.1:8000 | v0.6.0）。
   - 切換至「**設備借用歸還**」，在資產編號輸入 300001（系統自動正規化為 IT-300001）按 Enter 加入膠囊清單，工號／單號欄位留白並執行。
   - 觀察 Edge 自動開啟（延遲初始化）、登入沙盒、跨分頁反查保管人並自動關閉過渡分頁，最後停在歸還確認畫面。
3. **報表解析、來電識別與高併發工具箱驗證**
   - **批量信件通知**：選擇廠區（如台中總部）並點擊「**短期借用逾期催還**」，驗證 Playwright 下載 Excel → openpyxl 篩選去重 → 產生 BCC 草稿或 HTML 預覽視窗。
   - **背景來電識別**：確認側邊欄底部來電識別開關開啟，點擊「**📞 觸發模擬來電**」，驗證右下角模擬來電視窗彈出後，系統立即於螢幕右上角顯示無焦點懸浮通知卡片（同框不重疊）。
   - **個人自訂工具箱**：點擊 `tools/async_form_audit_demo.py`（高併發多工作分頁爬取並回填 Excel）或 `tools/ext_provision_demo.py`（電信分機自動選號）。
4. **一鍵打包與三階段自動更新驗證**
   - 雙擊 [`build_release.bat`](build_release.bat)（或執行 `powershell -ExecutionPolicy Bypass -File scripts/build_release.ps1`），確認產出 `released/ITRPASuite.zip` 與 `released/ITRPASuite.zip.sha256`。
   - 回到主程式側邊欄點擊「**檢查更新**」，確認背景檢查對話框與三階段更新／自動重啟流程運作正常。

**環境變數完整對照表（涵蓋 `.env.example` 與進階測試參數）**

| 環境變數 | 預設值 | 用途說明 |
|---|---|---|
| `IT_SUITE_SANDBOX_URL` | http://127.0.0.1:8000 | 本機離線沙盒伺服器位址（啟動時若被佔用會自動遞增偵測至 8020） |
| `IT_SUITE_SANDBOX_MODE` | true | true 允許沙盒展示退回範例帳密；設為 false 進入正式模式，缺憑證或解密失敗立即報錯 |
| `IT_SUITE_BASE_DIR` | （自動偵測） | 覆寫外部工具箱腳本定位的專案／應用程式根目錄 |
| `IT_SUITE_UPDATE_ZIP` | `released/ITRPASuite.zip` | 覆寫背景檢查器與三階段更新器讀取的更新壓縮包路徑 |
| `IT_SUITE_UPDATE_SHA256` | （留空） | 選填：指定預期 SHA-256 雜湊值（留空時若同目錄存在 `.sha256` 校驗檔亦會自動比對） |
| `IT_SUITE_SLOW_MO` | 0 | Playwright 慢動作延遲毫秒數（Demo 錄影或新人教育訓練建議設為 400～600） |
| `IT_SUITE_FORCE_EMAIL_FALLBACK` | false | 設為 true 時強制跳過 Classic Outlook COM，一律以內建 HTML 預覽視窗呈現郵件草稿 |
| `IT_SUITE_IGNORE_HTTPS_ERRORS` | false | 外部工具 SDK 是否忽略自簽憑證錯誤（預設嚴格校驗 TLS，僅內網自簽環境視需求開啟） |
| `IT_SUITE_AUTO_CLOSE_MS` | （留空） | 啟動後自動關閉主視窗的毫秒數（專供自動化冒煙測試使用） |
| `IT_SUITE_MOCK_FORM_DELAY_MS` | 40 | 沙盒 `/portal/forms/frame` 模擬伺服器回應延遲毫秒數（上限 5000，用於實測 Async 併發效益） |
| `IT_SUITE_UPDATER_NO_RELAUNCH` | false | 設為 true／1（或 CLI `--no-relaunch`）時，更新器完成 Stage 3 後不自動重啟主程式（供自動化測試使用） |

</details>

<details>
<summary><strong>專案結構、開發檢查與打包發佈</strong></summary>

**本機品質檢查指令**

```powershell
uv run pre-commit install    # 選用：安裝本機 Git pre-commit Hook
uv run ruff check .          # Lint 靜態檢查
uv run ruff format --check . # 程式碼排版格式檢查
uv run mypy src tools        # 靜態型別檢查（主程式與外部工具）
uv run pytest                # 執行 70 支測試與覆蓋率報告
uv run pip-audit             # 第三方相依套件已知漏洞掃描
```

**專案目錄樹**

```plaintext
it-rpa-suite/
├── main.py                        # 主程式進入點
├── pyproject.toml                 # 專案版本、4 個依賴與工具設定
├── start_demo_training.bat        # 慢速展示／新人訓練啟動腳本
├── build_release.bat              # 一鍵打包發佈批次檔
├── .github/                       # 4-Job CI 與 Dependabot 設定
├── scripts/                       # PyInstaller 封裝與發佈腳本
├── assets/                        # 預設種子設定、範例報表與圖示
│
├── src/it_rpa_suite/              # 主應用程式套件原始碼
│   ├── app/                       # GUI 框架與自繪元件
│   │   ├── bootstrap.py           # 啟動引導與背景服務生命週期
│   │   ├── main_window.py         # 主視窗、側邊欄與縮放控制
│   │   ├── theme.py               # 深淺色主題與 DPI 縮放計算
│   │   └── widgets.py             # 自繪元件與預覽／確認對話框
│   │
│   ├── features/                  # 業務模組（View + Service）
│   │   ├── dashboard/             # 首頁 KPI 儀表板
│   │   ├── asset_loan/            # 設備借還與保管人反查
│   │   ├── onboarding/            # 員工入職出庫與離職辦理
│   │   ├── nac_access/            # NAC 雙層 iframe 網路開通
│   │   ├── batch_notify/          # 報表下載解析與 BCC 催還
│   │   ├── ticket_helper/         # 服務台模板管理與批次開單
│   │   ├── caller_id/             # 背景 UIA 來電監看與模擬
│   │   ├── toolbox/               # 個人自訂工具箱啟動介面
│   │   └── credentials/           # 系統憑證設定介面
│   │
│   ├── adapters/                  # 底層配接器與基礎建設
│   │   ├── browser_worker.py      # Playwright FIFO 佇列與自癒
│   │   ├── credentials_dpapi.py   # Windows DPAPI 憑證加解密
│   │   ├── excel.py               # 純 openpyxl 報表解析
│   │   ├── logger.py              # 輪替日誌（RotatingFileHandler）
│   │   ├── mailer.py              # Outlook COM 與 HTML 安全降級
│   │   ├── paths.py               # 原始碼／封裝雙環境路徑定位
│   │   ├── result.py              # 統一結果契約與輸入正規化
│   │   ├── storage.py             # SQLite 統計與設定檔管理
│   │   └── update_checker.py      # 背景非破壞性更新檢查
│   │
│   └── mock_server/               # 內建離線企業沙盒伺服器
│       ├── server.py              # 多執行緒 HTTP 與埠號避讓
│       └── pages.py               # 10+ 模擬企業系統互動頁
│
├── tools/                         # 外部工具箱與獨立更新器
│   ├── tool_sdk.py                # 外掛共用 SDK（Sync / Async）
│   ├── _tool_template.py          # 開發者與 AI 快速開發範本
│   ├── ext_provision_demo.py      # 範例：電信分機自動選號開通
│   ├── async_form_audit_demo.py   # 範例：非同步多分頁表單爬取
│   └── updater/updater.py         # 三階段自我更新狀態機
│
├── tests/                         # 9 個測試檔、70 支測試（unit/gui/e2e）
└── data/                          # 執行期本機資料（.gitignore）
```

**一鍵打包與自動發佈流程（`build_release.bat`）**

雙擊根目錄 [build_release.bat](build_release.bat)，腳本會自動完成以下 7 個步驟：

1. **必要檔案檢核**：檢查 `scripts/app.spec` 與 `tools/updater/updater.py` 存在性（且封裝配置內會再次檢核所有 13 項靜態資產與工具檔是否齊全）。
2. **清理舊產物**：移除前次殘留的 `build/` 與 `dist/` 目錄。
3. **編譯獨立更新器**：以 `--onefile --console` 模式編譯為 `tools/updater/updater.exe`。
4. **編譯主程式（Onedir + 關閉 UPX）**：依 `scripts/app.spec` 採用 `onedir` + `noarchive=True` + `upx=False` 封裝 `ITRPASuite.exe` 與 `_internal/`（以空間換取最快冷啟動速度，同時避免 UPX 破壞 DLL 數位簽章或觸發防毒誤報），自動收錄所有資產、隱藏匯入、`updater.exe`，以及 `tools/` 的 SDK、範本與示範腳本。
5. **驗證輸出結構**：確認 `dist/ITRPASuite/` 目錄完整產出。
6. **封裝發佈包與雜湊檔**：壓縮產出 `released/ITRPASuite.zip`（頂層包含 `ITRPASuite.exe` 與 `_internal/`），並自動計算寫入 **`released/ITRPASuite.zip.sha256`** 校驗檔供更新器驗證。
7. **自動清理暫存**：成功後移除 `build/` 與 `dist/`（若中途失敗則刻意保留供排錯）。

</details>

---

## License

本專案採 [MIT License](LICENSE) 授權。
