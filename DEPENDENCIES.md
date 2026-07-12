# 環境依賴說明

本專案為基於 Flask 框架開發的網頁應用程式。以下為執行本專案所需的環境與套件依賴說明。

## 系統層級依賴

| 系統服務 / 語言 | 推薦版本 | 用途說明 |
| :--- | :--- | :--- |
| Python | >= 3.10 | 程式執行環境 |
| PostgreSQL | >= 14 | 關聯式資料庫系統 |

## 外部套件依賴

| Package Name | Version | Purpose（用途簡述） |
| :--- | :--- | :--- |
| Flask | latest | Web 應用程式核心框架 |
| Flask-SQLAlchemy | latest | 關聯式資料庫 ORM 整合工具 |
| Flask-Migrate | latest | 資料庫版本遷移與管理工具 |
| Flask-Login | latest | 使用者登入狀態與會話管理 |
| Flask-WTF | latest | 表單驗證與 CSRF 防護整合 |
| WTForms | latest | 網頁表單欄位定義與驗證 |
| psycopg[binary] | latest | PostgreSQL 資料庫驅動程式 |
| python-dotenv | latest | 環境變數載入工具（自 `.env` 讀取） |
| Werkzeug | latest | WSGI 核心工具集與密碼雜湊加密 |
| pytest | latest | 完整的自動化測試框架（單元、整合與系統測試） |

## 安裝指令

請於終端機執行以下指令以安裝所有依賴套件：

```bash
pip install -r requirement.txt
```

## 測試執行說明

本專案配置有完整的測試套件，包含單元測試、整合測試、系統測試與壓力測試，皆存置於 `tests/` 目錄。

### 1. 單元、整合與系統測試套件
使用 `pytest` 框架執行測試（需安裝 `pytest`）：
```bash
$env:PYTHONPATH="."; pytest -v tests/
```

### 2. 壓力測試
在本地啟動 Flask 伺服器後，執行以下指令發起併發壓力測試。若未偵測到運作中的伺服器，將自動切換為 Flask 內部 Test Client 進行本機模擬壓測：
```bash
python tests/stress_test.py
```
