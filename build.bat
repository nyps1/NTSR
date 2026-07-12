@echo off
echo ===================================================
echo   NTSR 系統 PyInstaller 打包腳本 (Windows)
echo ===================================================

:: 確保已安裝 pyinstaller
python -m pip install pyinstaller

:: 執行打包
:: --name: 產生的執行檔與資料夾名稱
:: --noconfirm: 覆蓋之前打包的資料夾
:: --onedir: 產生一個資料夾 (建議 Web App 使用 onedir 以便除錯與讀取外部設定檔)
:: --add-data: 將前端模板、靜態資源與 SQL 腳本複製到產出的目錄中。注意 Windows 使用分號 (;) 分隔來源與目的
:: --hidden-import: 強制引入 Flask 生態系中可能利用動態載入而未被靜態分析抓到的套件

pyinstaller --name "NTSR_System" ^
  --noconfirm ^
  --onedir ^
  --add-data "app/templates;app/templates" ^
  --add-data "app/static;app/static" ^
  --add-data "sql;sql" ^
  --hidden-import="flask_sqlalchemy" ^
  --hidden-import="flask_migrate" ^
  --hidden-import="flask_login" ^
  --hidden-import="flask_wtf" ^
  --hidden-import="wtforms" ^
  --hidden-import="openpyxl" ^
  --hidden-import="pandas" ^
  run.py

:: 建立方便使用者的啟動捷徑
echo @echo off > dist\NTSR_System\點擊我啟動系統.bat
echo echo 正在啟動 NTSR 系統，請勿關閉此視窗... >> dist\NTSR_System\點擊我啟動系統.bat
echo start "" NTSR_System.exe >> dist\NTSR_System\點擊我啟動系統.bat
echo exit >> dist\NTSR_System\點擊我啟動系統.bat

echo ===================================================
echo   打包完成！請至 dist\NTSR_System 資料夾查看
echo   使用者只需點擊「點擊我啟動系統.bat」即可自動開啟網頁！
echo ===================================================
pause
