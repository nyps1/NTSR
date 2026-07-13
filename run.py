import os
import sys
import threading
import webbrowser
import multiprocessing

from app import create_app


HOST = "0.0.0.0"
PORT = 5000
BROWSER_URL = f"http://127.0.0.1:{PORT}/"
BROWSER_DELAY_SECONDS = 1.5


app = create_app()


def open_browser():
    try:
        webbrowser.open_new(BROWSER_URL)
    except Exception as exc:
        app.logger.exception(
            "Failed to open browser automatically: %s",
            exc,
        )


def schedule_browser_open():
    timer = threading.Timer(
        BROWSER_DELAY_SECONDS,
        open_browser,
    )
    timer.daemon = True
    timer.start()


def main():
    is_frozen = getattr(sys, "frozen", False)

    if is_frozen:
        # PyInstaller 模式不使用 reloader
        schedule_browser_open()

        app.run(
            host=HOST,
            port=PORT,
            debug=False,
            use_reloader=False,
        )

    else:
        # Werkzeug reloader 實際啟動的子程序才開瀏覽器，
        # 避免父程序和子程序各開一次。
        if os.environ.get("WERKZEUG_RUN_MAIN") == "true":
            schedule_browser_open()

        app.run(
            host=HOST,
            port=PORT,
            debug=True,
            use_reloader=True,
        )


if __name__ == "__main__":
    multiprocessing.freeze_support()
    main()