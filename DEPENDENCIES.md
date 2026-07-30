# 環境依賴 (Dependencies)

此專案使用以下外部套件，可透過 `pip install -r requirements.txt` 指令安裝：

| Package Name | Version | Purpose |
|--------------|---------|---------|
| Flask | 3.1.3 | Web 應用框架 |
| Flask-Login | 0.6.3 | 使用者身分驗證管理 |
| Flask-Migrate | 4.1.0 | 資料庫遷移管理 (Alembic) |
| Flask-SQLAlchemy | 3.1.1 | SQLAlchemy ORM 整合 |
| Flask-WTF | 1.3.0 | 網頁表單驗證與渲染 |
| openpyxl | 3.1.5 | Excel 檔案讀寫 |
| pandas | 2.3.3 | 資料處理與報表轉換 |
| SQLAlchemy | 2.0.28 | 資料庫 ORM 及連線池 |
| Werkzeug | 3.1.8 | WSGI 工具集及密碼加密 |
| WTForms | 3.2.2 | 表單模型建構 |

## 安裝指令

請於虛擬環境中執行：
```bash
pip install -r requirements.txt
```
