# NTSR (New Tool Safety Review) 系統架構與操作指南

本文件為 NTSR 專案的系統架構與操作說明，涵蓋環境依賴、儀表板渲染邏輯、申請流程與權限控制機制。

## 一、 環境依賴與建置 (Environment & Dependencies)

開發與部署此專案前，請確保已安裝下述套件。系統主要依賴 Flask 框架及其生態系，並搭配 SQLite 進行關聯式資料儲存。

| Package Name | Version | Purpose |
| :--- | :--- | :--- |
| Flask | >=2.0.0 | Web 應用程式核心框架，處理路由與 HTTP 請求 |
| Flask-SQLAlchemy | >=3.0.0 | ORM 層，負責與底層資料庫互動，隱藏 SQL 細節 |
| Flask-Migrate | >=4.0.0 | 基於 Alembic 的資料庫 Schema 遷移工具 |
| Flask-Login | >=0.6.0 | 管理使用者 Session 狀態與權限驗證 |
| Flask-WTF / WTForms | >=1.0.0 | 表單驗證與 CSRF 防護機制 |
| openpyxl | >=3.1.0 | 處理 Excel 匯出與匯入的資料清洗與解析 |
| pandas | >=2.0.0 | 處理大批量測試資料匯出與驗證分析 |
| Werkzeug | >=2.0.0 | WSGI 工具庫，提供密碼雜湊等安全性支援 |

**環境建置指令：**
```bash
pip install -r requirements.txt
```
*(註：若您需要產生歷史資料報表，請額外執行 `pip install openpyxl pandas`)*

## 二、 儀表板架構 (Dashboard Architecture)

Dashboard 模組是 EHS 審查人員進行案件追蹤的核心介面，其設計機制如下：

1. **資料聚合與狀態過濾 (Data Aggregation & Filtering)：**
   - 系統透過 SQLAlchemy Query，將不同狀態的 Request 依據 `CP-1` 到 `CP3` 的審核進度分流。
   - 資料結構上，透過 `Request` Model 與 `User` Model 的 Foreign Key 關聯，在後端完成 Applicant 與 Reviewer 的關聯映射，避免前端發動多次查詢 (N+1 Query 最佳化)。
2. **動態權限渲染 (Dynamic Permission UI)：**
   - 介面採用權限隔離設計。當 EHS 人員進入各階層（如 CP-1, CP1, CP2）的待辦清單時，系統會比對 `current_user.username` 與各節點的 `reviewer` 欄位。
   - 若該案件不屬於當前登入者，其「View (檢視)」按鈕會透過 CSS 屬性 `pointer-events: none` 與視覺灰階化，呈現**禁止點擊**狀態，確保資料與審核權限的垂直隔離。
3. **前端視覺化 (Frontend Visualization)：**
   - 提供案件總數、各階段待辦數量的統計卡片，依賴後端 API 提供精確的 count 數值，而非在記憶體中進行陣列計算，以確保擴展性與系統效能。

## 三、 申請單生命週期與流程 (Request Workflow)

NTSR 申請單採用狀態機 (State Machine) 概念推進，流程架構如下：

1. **建立階段 (Creation & Assignment)：**
   - 一般使用者 (User) 填寫必要之安全資訊與表單資料。
   - 送出時，系統觸發 SQLite 原生 Trigger (`trg_set_ntsr_no_after_insert`)。此機制利用 `ntsr_monthly_seq` 資料表生成唯一的流水號（如 `NTSR2607108`），以防止高併發 (High Concurrency) 情境下的單號衝突。
2. **審核推進 (Review Progression)：**
   - **CP-1：** 由指定 EHS 主管（如 Vivan）進行初步審查，並指派後續 CP1 的負責人。此階段為流程的核心閘口 (Gateway)。
   - **CP1 & CP2：** 被指派的 EHS 人員於 Dashboard 接收通知並進行檢驗。CP2 為非強制性流程，若為空白，系統邏輯亦允許直接推進。
   - **CP3：** 案件閉環 (Closure) 審查，負責最終狀態的確認。
3. **離線處理與批次寫入 (Offline Workflow Support)**：
   - 提供 EHS 批次匯出所有 Request 到 `.xlsx`，於本機編輯後，透過匯入功能批次更新。
   - 匯入時若遇到格式錯誤或必填欄位缺失，系統會攔截例外並導入 **Upload Buffer (暫存修正區)**。EHS 可以直接在系統網頁上逐筆修正錯誤的原始資料 (JSON 格式) 並重新嘗試匯入，實現防錯與資料修復的閉環。

4. **安全風險捷徑 (TC Fast-Track Workflow)**：
   - 當案件的 `Safety Risk` 被判定為 `N`，且通過 CP-1 初審後，案件將自動繞過 EHS 的 CP0/1/2 流程。
   - 案件會直接進入 TC 的「待決定收件 (Acceptance Pending)」列表。
   - 若 TC 決定收件 (Accept)，該案件將直接進入 TC 的 CP3 審核隊列，從而大幅加速低風險案件的審批效率。

## 四、 權限管理與系統後台 (Role & Access Control)

系統設計了三層式的權限拓樸 (RBAC - Role-Based Access Control)：

1. **Admin (系統管理員)：**
   - **基礎資料維護 (Master Data)：** 掌管系統下拉選單或共用配置的 CRUD 作業。
   - **EHS User 管理：** 專門介面用以新增、停用或編輯 EHS 身份的使用者，包含密碼重設與審核權限之分派。此介面隔離了系統設定與業務操作，確保資訊安全。
2. **EHS (環安衛審查員)：**
   - 擁有 Dashboard 的完整讀取權限，但僅能對**指派給自己**的案件節點進行狀態修改與核准 (Approve)。
   - 具備批次匯出 (Export) 與匯入 (Import) 的權限，以進行離線作業管理。
3. **User (一般使用者)：**
   - 僅具備「建立新申請」與「追蹤個人申請進度」之權限。無法存取任何 EHS 審查或 Admin 管理後台。

## 五、 部署與打包 (Deployment & Packaging)

若日後需要將此 Web 應用程式打包為獨立的 Windows 執行檔 (Executable) 以便在沒有 Python 環境的伺服器上執行，系統已為您配置好 PyInstaller 腳本。

1. **依賴安裝**：執行打包前需確認已安裝 `pyinstaller`。
   ```bash
   pip install pyinstaller
   ```
2. **執行打包**：直接點擊或於終端機執行專案根目錄下的腳本：
   ```cmd
   .\build.bat
   ```
3. **打包產出與自動啟動體驗 (One-Click Launch)**：
   - 打包完成後，會在專案目錄下生成 `dist\NTSR_System` 資料夾。
   - 資料夾內部會自動產生一個 `點擊我啟動系統.bat`。這是為最終使用者 (End-User) 設計的快捷入口。
   - 當使用者點擊該腳本時，系統會啟動背景服務，並在 1.5 秒後**自動呼叫系統預設瀏覽器**打開系統登入頁面，實現無腦「一鍵啟動」的體驗。
   - 資料夾內部也包含打包好的核心邏輯 (`NTSR_System.exe`) 以及系統執行所需的 `app/templates`、`app/static` 等靜態資源。
   - **架構設計提醒：** 打包版本採用 `--onedir`（資料夾模式）而非單一執行檔，這是架構上的 Best Practice。不僅能大幅減少啟動時的解壓縮耗時，也確保您日後可隨時抽換 SQLite 資料庫檔案 (`instance/ntsr.db`) 或是調整外部設定檔，而不需重新編譯。
