# NTSR 系統架構與資料流文件 (Architecture Documentation)

本專案是一個基於 **Python Flask** 所建構的 MVC (Model-View-Controller) Web 應用程式。並透過 **SQLite** 作為關聯式資料庫，搭配 SQLAlchemy 進行 ORM 管理。

以下為系統核心架構、資料庫關聯以及程式碼檔案對應。

---

## 1. 資料庫結構 (Database Schema)

資料庫採用 SQLite (`instance/ntsr.db`)，並啟用 WAL 模式與 QueuePool 連線池來支撐並發存取。

主要核心資料表與對應的 Model (`app/models/*.py`) 如下：

### 1.1 核心表單與使用者
- **`requests` (Model: `app/models/request.py`)**
  - **用途**：系統最核心的表單資料表，存放所有工單 (NTSR No.) 的狀態。
  - **包含內容**：基本資訊、危險源屬性 (Electrical, Laser 等)、進件階段 (Planned Date)、各關卡審核結果 (Intake, CP0~CP3 等)。
  - **關聯**：使用 `applicant_id` 關聯 `users` 表；透過 Trigger 在寫入時自動配發流水號 (NTSR No.)。
- **`users` (Model: `app/models/user.py`)**
  - **用途**：儲存系統使用者與權限。
  - **角色**：分為 `user` (一般用戶), `ehs` (安環審核員), `tc` (技術委員), `admin` (系統管理員)。

### 1.2 外部匯入與動態欄位
- **`upload_buffer` (Model: `app/models/upload_buffer.py`)**
  - **用途**：存放由 EHS 從 Excel 匯入但存在欄位錯誤、尚未成功轉入 `requests` 的緩衝資料。
- **`custom_field_definitions` & `dynamic_form_fields` (Model: `app/models/custom_field_definition.py` 等)**
  - **用途**：支援管理員在後台動態新增表單欄位，而不必修改資料庫 Schema。填寫結果會以 JSON 格式存在 `requests.dynamic_data` 中。

### 1.3 輔助資料表
- **`ntsr_monthly_seq`**：用於維護每月份 NTSR No. 的流水號，與 `requests` 表的 INSERT Trigger 綁定。
- **`pgp_types`, `product_projects`, `modules`**：用於儲存選項的主資料表 (Master Data)。

---

## 2. Controller 與 路由架構 (Routes Mapping)

所有路由皆依照「權限角色」進行 Blueprint 拆分，集中於 `app/routes/` 目錄中：

### 2.1 身分驗證 (Authentication)
- **檔案**：`app/routes/auth.py`
- **職責**：處理 `/login`、`/logout`，並利用 Flask-Login 管理 session。

### 2.2 一般使用者模組 (User Module)
- **檔案**：`app/routes/user_routes.py`
- **對象**：`role='user'`
- **主要功能**：
  - `GET /user/dashboard`：查看個人相關的申請單 Dashboard (漏斗圖、長條圖)。
  - `GET/POST /user/requests/create`：填寫建立新的 Request (自動配發 NTSR No.)。
  - `GET /user/my-requests`：列表查看自己的歷史申請單。

### 2.3 EHS 審核與管理模組 (EHS Module)
- **檔案**：`app/routes/ehs_routes.py`
- **對象**：`role='ehs'`
- **主要功能**：
  - `GET /ehs/dashboard`：檢視全廠區的 Request 漏斗數據。
  - `POST /ehs/import`：透過呼叫 `app/utils/import_excel.py` 解析上傳的 Excel 檔案。
  - `GET/POST /ehs/upload_buffer/edit`：將 Excel 解析錯誤的資料進行人工修補，修補後寫入 `requests`，並強制呼叫 `sync_ntsr_sequence()` 矯正流水號。
  - 各項 CP 審查與歷史紀錄編修。

### 2.4 TC 技術委員模組 (TC Module)
- **檔案**：`app/routes/tc_routes.py`
- **對象**：`role='tc'`
- **主要功能**：
  - `GET /tc/dashboard`：專注於待 Intake 及待 CP3 審查的儀表板。
  - `POST /tc/review/<id>`：對特定工單進行 Case Intake 或 CP3 最終放行審查。

### 2.5 系統管理員模組 (Admin Module)
- **檔案**：`app/routes/admin_routes.py`
- **對象**：`role='admin'`
- **主要功能**：
  - 管理 Users 的新增、密碼重設。
  - 管理 Master Data 的開關。
  - 管理動態欄位 (Dynamic Form Fields)。

---

## 3. 核心輔助工具 (Utilities)

- **`app/utils/import_excel.py`**：
  - **職責**：處理所有 Excel 匯入邏輯，包含標題對應、欄位正規化 (`clean` 函式)、檢查必填欄位，並實作 `sync_ntsr_sequence()` 來避免手動匯入的 NTSR No. 造成跳號衝突。
- **`app/utils/helpers.py`**：
  - **職責**：集中共用函數，例如權限驗證裝飾器 (`@role_required`)、搜尋條件解析 (`parse_filter_date`) 以及通用表單回傳資料的組合。
- **`sql/init_sqlite_db.py`**：
  - **職責**：實體資料庫初始化腳本。其中包含 `trg_set_ntsr_no_after_insert` 這個 SQLite 級別的 Trigger，保證在 `NTSR No. IS NULL` 時，絕對安全的原子化(Atomic) 取號。

---

## 4. 初始化與配置 (App Initialization)

- **`app/__init__.py`**：
  - 定義 `create_app()` 工廠模式。
  - 設定 Flask-SQLAlchemy，套用 `QueuePool`、`pool_size=50`、`max_overflow=100` 等連線池最佳化參數。
- **`app/extensions.py`**：
  - 宣告 `db` 等擴展物件。
  - 利用 SQLAlchemy 的 `@event.listens_for(Engine, "connect")` 強制新建立的連線啟動 SQLite 的 `WAL` 模式。
