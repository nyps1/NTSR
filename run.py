import sys
import threading
import webbrowser
from app import create_app

app = create_app()

def open_browser():
    """延遲開啟瀏覽器，讓 Flask 有時間啟動"""
    webbrowser.open_new("http://127.0.0.1:5000/")

if __name__ == "__main__":
    # 判斷是否為 PyInstaller 打包後的環境
    is_frozen = getattr(sys, 'frozen', False)
    
    # 設定 1.5 秒後自動開網頁
    threading.Timer(1.5, open_browser).start()
    
    if is_frozen:
        # 打包環境下強制關閉 debug 與 reloader，避免開啟兩次網頁或造成終端機錯亂
        app.run(host="0.0.0.0", port=5000, debug=False, use_reloader=False)
    else:
        app.run(host="0.0.0.0", port=5000, debug=True)