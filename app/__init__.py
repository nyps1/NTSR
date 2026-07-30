from __future__ import annotations

import mimetypes
import os
import sys
from pathlib import Path

from flask import Flask

from app.extensions import db, migrate, login_manager
from app.models.user import User


def get_application_base_dir() -> Path:
    """
    取得應用程式的外部根目錄。

    開發環境：
        專案根目錄，例如：
        C:\\Projects\\NTSR

    PyInstaller onedir：
        EXE 所在目錄，例如：
        C:\\Projects\\NTSR\\dist\\NTSR_System

    不使用 sys._MEIPASS，因為 _MEIPASS / _internal 是打包資源位置，
    不適合存放會持續修改的 SQLite 資料庫。
    """
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent

    # __file__ = 專案根目錄/app/__init__.py
    # parent = app
    # parent.parent = 專案根目錄
    return Path(__file__).resolve().parent.parent


def create_app(config_class=None):
    # =========================================================
    # Application paths
    # =========================================================
    base_dir = get_application_base_dir()
    instance_dir = base_dir / "instance"

    # 建立外部 instance 資料夾
    instance_dir.mkdir(parents=True, exist_ok=True)

    # 明確指定 instance_path，避免 Flask 自動指向：
    # _internal/var/app-instance
    app = Flask(
        __name__,
        instance_path=str(instance_dir),
        instance_relative_config=True,
    )

    # =========================================================
    # MIME types
    # =========================================================
    # 避免 Windows Registry 中 MIME 設定異常，
    # 造成瀏覽器拒絕載入 CSS 或 JavaScript。
    mimetypes.add_type("text/css", ".css")
    mimetypes.add_type("application/javascript", ".js")

    # =========================================================
    # Basic configuration
    # =========================================================
    app.config["SECRET_KEY"] = os.environ.get(
        "SECRET_KEY",
        "dev-secret-key-12345",
    )

    app.config["ADMIN_CREATE_USER_KEY"] = os.environ.get(
        "ADMIN_CREATE_USER_KEY",
        "admin123",
    )

    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    # =========================================================
    # SQLite database configuration
    # =========================================================
    db_path = instance_dir / "ntsr.db"

    # Path.as_posix() 可以避免 SQLite URI 在 Windows 中
    # 因反斜線造成路徑解析問題。
    default_database_uri = f"sqlite:///{db_path.as_posix()}"

    # 如果 Windows 環境變數有 DATABASE_URL，優先使用環境變數；
    # 否則使用 EXE 同層 instance/ntsr.db。
    app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get(
        "DATABASE_URL",
        default_database_uri,
    )

    from sqlalchemy.pool import QueuePool
    app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
        "poolclass": QueuePool,
        "pool_size": 50,
        "max_overflow": 100,
        "pool_timeout": 30,
        "pool_recycle": 1800,
        "connect_args": {
            "timeout": 15,          # SQLite level lock timeout
            "check_same_thread": False,
        },
    }

    # 如有外部 config class，讓外部設定可以覆寫預設設定。
    if config_class is not None:
        app.config.from_object(config_class)

    # =========================================================
    # Debug path information
    # =========================================================
    print()
    print("=" * 90)
    print("NTSR application path configuration")
    print("-" * 90)
    print(f"Frozen          : {getattr(sys, 'frozen', False)}")
    print(f"Executable      : {Path(sys.executable).resolve()}")
    print(f"Application dir : {base_dir}")
    print(f"Instance dir    : {app.instance_path}")
    print(f"SQLite DB       : {db_path}")
    print(f"Database URI    : {app.config['SQLALCHEMY_DATABASE_URI']}")
    print("=" * 90)
    print()

    # =========================================================
    # Initialize SQLite schema
    # =========================================================
    # 使用同一個 db_path 傳給初始化程式，
    # 避免 Flask 與 init_sqlite_db.py 各自計算不同路徑。
    #
    # reset_db=False：
    # 不會刪除現有資料，只建立不存在的 table / trigger / index。
    from sql.init_sqlite_db import init_sqlite_db

    init_sqlite_db(
        db_path=db_path,
        reset_db=False,
    )

    # =========================================================
    # Initialize Flask extensions
    # =========================================================
    db.init_app(app)
    migrate.init_app(app, db)

    # =========================================================
    # Login Manager
    # =========================================================
    login_manager.init_app(app)
    login_manager.login_view = "auth.login"
    login_manager.login_message_category = "info"

    @login_manager.user_loader
    def load_user(user_id):
        try:
            return db.session.get(User, int(user_id))
        except (TypeError, ValueError):
            return None

    # =========================================================
    # Register Blueprints
    # =========================================================
    from app.routes.auth import auth_bp
    from app.routes.user_routes import user_bp
    from app.routes.ehs_routes import ehs_bp
    from app.routes.tc_routes import tc_bp
    from app.routes.admin_routes import admin_bp
    from app.routes.api_requests import api_requests_bp
    from app.routes.internal_admin import internal_admin_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(user_bp, url_prefix="/user")
    app.register_blueprint(ehs_bp, url_prefix="/ehs")
    app.register_blueprint(tc_bp, url_prefix="/tc")
    app.register_blueprint(admin_bp, url_prefix="/admin")
    app.register_blueprint(api_requests_bp)
    app.register_blueprint(internal_admin_bp)

    return app