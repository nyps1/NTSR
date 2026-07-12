import os
from flask import Flask
from app.extensions import db, migrate, login_manager
from app.models.user import User

def create_app(config_class=None):
    app = Flask(__name__, instance_relative_config=True)
    
    # 強制設定 CSS 與 JS 的 MIME 類型，避免 Windows 系統登錄檔異常導致瀏覽器拒絕載入靜態資源
    import mimetypes
    mimetypes.add_type("text/css", ".css")
    mimetypes.add_type("application/javascript", ".js")
    
    # 預設配置
    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-secret-key-12345")
    
    # SQLite 預設路徑設定，確保它指引至 instance/ntsr.db
    db_path = os.path.join(app.instance_path, "ntsr.db")
    app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get(
        "DATABASE_URL", f"sqlite:///{db_path}"
    )
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    app.config["ADMIN_CREATE_USER_KEY"] = os.environ.get("ADMIN_CREATE_USER_KEY", "admin123")
    
    if config_class:
        app.config.from_object(config_class)
        
    # 初始化 extensions
    db.init_app(app)
    migrate.init_app(app, db)
    
    # 初始化 LoginManager
    login_manager.init_app(app)
    login_manager.login_view = "auth.login"
    login_manager.login_message_category = "info"
    
    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))
        
    # 註冊 Blueprints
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
